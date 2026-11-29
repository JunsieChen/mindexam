"""Local MindExam application. Run with python3 app/server.py."""
from vendor.qrencoder import QRCode
import imports
from zipfile import BadZipFile
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
DB = os.environ.get('MINDEXAM_DB', str(ROOT / 'mindexam.sqlite3'))
PASSWORD = os.environ.get('MINDEXAM_PASSWORD') or '12345678'
KINDS = ('机构', '大纲', '题目', '试卷', '考试', '学生', '字典', '角色', '账号')
def require(ok, msg, status=400):
    if not ok:
        raise Failure(status, msg)

class Failure(Exception):
    pass

def connect():
    if os.getenv('DATABASE_URL'):
        import postgres
        return postgres.connect(os.environ['DATABASE_URL'])
    db = sqlite3.connect(DB, timeout=10)
    db.row_factory = sqlite3.Row
    return db

def initialize():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS images(key TEXT PRIMARY KEY,mime TEXT,body BLOB);
        CREATE TABLE IF NOT EXISTS records(id INTEGER PRIMARY KEY,kind TEXT,body TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,who TEXT,expires INTEGER);
        CREATE TABLE IF NOT EXISTS codes(phone TEXT PRIMARY KEY,digest TEXT,issued INTEGER,tries INTEGER);
        CREATE TABLE IF NOT EXISTS profiles(phone TEXT PRIMARY KEY,name TEXT,org TEXT);
        CREATE TABLE IF NOT EXISTS requests(exam INTEGER,phone TEXT,status TEXT,PRIMARY KEY(exam,phone));
        CREATE TABLE IF NOT EXISTS entry_checks(exam INTEGER,phone TEXT,scanned INTEGER,reason TEXT,PRIMARY KEY(exam,phone));
        CREATE TABLE IF NOT EXISTS submit_modes(exam INTEGER,phone TEXT,mode TEXT,PRIMARY KEY(exam,phone));
        CREATE TABLE IF NOT EXISTS flags(exam INTEGER,phone TEXT,qid INTEGER,PRIMARY KEY(exam,phone,qid));
        CREATE TABLE IF NOT EXISTS switches(exam INTEGER,phone TEXT,count INTEGER,PRIMARY KEY(exam,phone));
        CREATE TABLE IF NOT EXISTS attempts(exam INTEGER,phone TEXT,started INTEGER,deadline INTEGER,paper TEXT,answers TEXT,finished INTEGER,score REAL,PRIMARY KEY(exam,phone));
        """)

def insert(db,kind,data):
    return db.execute('insert into records(kind,body) values(?,?) returning id',(kind,json.dumps(data,ensure_ascii=False))).fetchone()[0]

def records(db,kind):
    return [dict(json.loads(r['body']),id=r['id']) for r in db.execute('select * from records where kind=? order by id desc',(kind,))]

def record(db,kind,i):
    r=db.execute('select body from records where kind=? and id=?',(kind,i)).fetchone()
    require(r,'记录不存在',404)
    return dict(json.loads(r[0]),id=i)

def complete_identity(*sources):
    for source in sources:
        if source and all(k in source.keys() and isinstance(source[k],str) and source[k].strip() for k in ('name','org')):
            return {'name':source['name'].strip(),'org':source['org'].strip()}
    return {}

def exam_orgs(exam):
    scope=exam.get('scope','全部机构')
    return exam.get('scopeOrgs',[] if scope=='全部机构' else [scope])

def rename_org_references(db, old, new):
    db.execute('update profiles set org=? where org=?',(new,old))
    for kind in ('学生','考试','角色'):
        for row in records(db,kind):
            original=dict(row)
            if kind=='学生' and row['org']==old:row['org']=new
            if kind=='考试' and old in exam_orgs(row):
                names=[new if name==old else name for name in exam_orgs(row)]
                row['scope']='、'.join(names)
                if 'scopeOrgs' in row:row['scopeOrgs']=names
            if kind=='角色' and old in row.get('orgs',[]):
                row['orgs']=[new if name==old else name for name in row['orgs']]
            if original!=row:save_record(db,row)

def save_record(db,row):
    body={k:v for k,v in row.items() if k!='id'}
    db.execute('update records set body=? where id=?',(json.dumps(body),row['id']))

def stamp(s):
    return int(datetime.fromisoformat(s).replace(tzinfo=ZoneInfo('Asia/Shanghai')).timestamp())

def password_hash(password,salt):
    return hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),210000).hex()

def question_links(q):
    return q.get('links',[{'outline':q['outline'],'category':q.get('category','')}] if q.get('outline') else [])

def validate(db,k,d,editing=None,*,question_names=None,outline_index=None):
    name=d.get('name','').strip()
    require(0<len(name)<=500,'名称不能为空或过长')
    if k in ('机构','试卷','考试'):
        require(len(name)<=30,k+'名称不能超过30个字符')
    out={'updated':int(time.time()),'name':name,'enabled':bool(d.get('enabled',True)),'draft':d.get('draft') is True}
    if k=='机构' and name=='全部机构':
        require(editing and record(db,k,editing)['name']==name,'全部机构为系统范围名称')
    others=[r for r in records(db,k) if r['id']!=editing] if question_names is None else []
    if question_names is not None:
        require(name not in question_names,'题干已存在')
    elif k!='学生':
        require(not any(r['name']==name for r in others),'名称已存在')
    if k=='角色':
        menus=d['menus']
        require(menus and set(menus)<=set(KINDS+('申请','成绩')),'请选择有效菜单')
        orgs=d.get('orgs',[])
        require(all(any(o['name']==n for o in records(db,'机构')) for n in orgs),'机构无效')
        out.update(menus=menus,orgs=orgs)
    if k=='账号':
        require(re.fullmatch(r'[a-zA-Z0-9]{2,30}',name) and name!='admin','账号无效')
        role=record(db,'角色',int(d['roleId']))
        display=d.get('displayName',name).strip()
        require(0<len(display)<=20,'请输入姓名（最多20字）')
        out.update(roleId=role['id'],displayName=display)
        if not editing and not d.get('password'):d['password']='12345678'
        if d.get('password'):
            require(5<=len(d['password'])<=30,'密码长度 5–30 位')
            salt=secrets.token_hex(16)
            out.update(salt=salt,digest=password_hash(d['password'],salt))
        else:
            require(editing,'请输入密码')
            old=record(db,k,editing)
            out.update(salt=old['salt'],digest=old['digest'])
    if k in ('大纲','字典'):
        out.update(items=[x.strip() for x in d.get('items',[]) if x.strip()])
    if k=='字典' and 'entries' in d:
        code=d.get('code','');entries=d['entries']
        require(re.fullmatch(r'[A-Za-z0-9_]{1,50}',code) and d.get('cat') in ('biz','sys'),'类型编码或分类无效')
        require(all(t.get('code','dict_'+str(t['id']))!=code for t in others),'类型编码已存在')
        if editing:require(record(db,k,editing).get('code','dict_'+str(editing))==code,'类型编码不可修改')
        require(isinstance(entries,list) and len(name)<=30,'字典类型无效')
        values=set();labels=set()
        for i,item in enumerate(entries,1):
            label=item['label'];value=item['value']
            require(0<len(label)<=30 and re.fullmatch(r'[A-Za-z0-9_]{1,50}',value),'标签或键值无效')
            require(value not in values and label not in labels,'标签或键值已存在')
            require(item['sort']==i and item['status'] in ('on','off'),'排序或状态无效')
            values.add(value);labels.add(label)
        out.update(code=code,cat=d['cat'],entries=entries,items=[i['label'] for i in entries])
    if k=='大纲' and 'tree' in d:
        level=d.get('level')
        require(type(level) is int and 1<=level<=5 and len(name)<=30,'大纲名称或层级无效')
        old=record(db,k,editing) if editing else {}
        require(old.get('level',level)==level,'创建后不可更改层级')
        paths=[]
        used=set()
        def check(nodes,path):
            require(isinstance(nodes,list),'分类结构无效')
            names=set()
            for node in nodes:
                require(isinstance(node,dict),'分类无效')
                title=node.get('name')
                uid=node.get('id')
                require(isinstance(title,str) and 0<len(title.strip())<=30 and title not in names,'同级名称重复或无效')
                require(type(uid) is int and uid>0 and uid not in used,'分类编号无效')
                names.add(title)
                used.add(uid)
                branch=path+[title]
                require(len(branch)<=level,'超出大纲层级')
                if len(branch)==level:paths.append('/'.join(branch))
                check(node.get('children'),branch)
        check(d['tree'],[])
        out.update(level=level,tree=d['tree'])
        if d.get('publish'):
            require(d['tree'],'请先添加分类')
            require(all(link['category'] in paths for q in records(db,'题目') for link in question_links(q) if link['outline']==name),'分类已被题目引用')
            out.update(items=paths,draft=False)
        else:
            out.update(items=old.get('items',[]),draft=old.get('draft',True),enabled=old.get('enabled',True))
    if k=='学生':
        require(re.fullmatch(r'1[3-9]\d{9}',d['phone']),'手机号格式错误')
        require(any(s['name']==d['org'] and s.get('enabled',True) for s in records(db,'机构')),'机构不存在')
        require(all(s['phone']!=d['phone'] for s in others),'手机号已存在')
        out.update(phone=d['phone'],org=d['org'])
    elif k=='题目':
        opts=d['options']; right=sorted(set(d['right']))
        require(d['type'] in ('单选','多选','判断') and 2<=len(opts)<=10 and all(isinstance(o,str) and o.strip() for o in opts),'选项无效')
        if d['type']=='判断':
            require(opts==['正确','错误'],'判断题选项必须为正确和错误')
        require(right and all(type(i)==int and 0<=i<len(opts) for i in right),'正确答案无效')
        require(d['type']=='多选' or len(right)==1,'答案数量与题型不符')
        require(len(set(o.strip() for o in opts))==len(opts) and all(len(o)<=100 for o in opts),'选项内容重复或过长')
        require(len(d.get('analysis',''))<=500,'解析不能超过500字')
        images=d.get('images',[])
        require(isinstance(images,list) and len(images)<=5,'最多上传5张图片')
        keys=[]
        for image in images:
            if re.fullmatch('[0-9a-f]{64}',image):
                require(db.execute('select 1 from images where key=?',(image,)).fetchone(),'配图无效')
                keys.append(image)
                continue
            mime,sep,encoded=image.partition(';base64,')
            require(sep and mime in ('data:image/png','data:image/jpeg'),'仅支持 PNG 或 JPG')
            raw=base64.b64decode(encoded,validate=True)
            require(len(raw)<=5*1024*1024 and raw.startswith(bytes.fromhex('89504e470d0a1a0a') if mime.endswith('png') else bytes.fromhex('ffd8ff')),'图片格式或大小无效')
            key=hashlib.sha256(raw).hexdigest()
            db.execute('insert into images values(?,?,?) on conflict do nothing',(key,mime[5:],raw))
            keys.append(key)
        out['images']=keys
        links=question_links(d)
        if 'links' in d:require(isinstance(links,list) and links,'请选择关联大纲及对应分类')
        outlines=outline_index if outline_index is not None else {o['name']:o for o in records(db,'大纲')}
        seen=set()
        for link in links:
            name=link['outline'];outline=outlines.get(name)
            require(name not in seen,'同一大纲不可重复关联')
            require(outline and not outline.get('draft') and outline.get('enabled',True) and link['category'] in outline.get('items',[]),'大纲或分类无效')
            seen.add(name)
        first=links[0] if links else {}
        out.update(links=links,outline=first.get('outline',''),category=first.get('category',''),type=d['type'],options=opts,right=right,analysis=d.get('analysis',''))
    elif k=='试卷':
        ids=d.get('ids',[]); points=int(d['points'])
        groups=d.get('draw',{})
        if groups:
            ids=[]
            for typ in ('单选','多选','判断'):
                qty=int(groups.get(typ,0))
                pool=[q['id'] for q in records(db,'题目') if q['type']==typ and q.get('enabled',True) and (not d.get('outline') or any(link['outline']==d['outline'] for link in question_links(q)))]
                require(0<=qty<=len(pool),typ+'可用题量不足')
                ids.extend(secrets.SystemRandom().sample(pool,qty))
        require(ids and len(ids)==len(set(ids)) and 0<points<=100,'题目或分值无效')
        qs=[]
        for i in ids:
            q=record(db,'题目',i)
            require(q.get('enabled',True),'不能选取停用题目')
            value=int(d.get('scores',{}).get(q['type']) or points)
            require(0<value<=100,'题型分值无效')
            qs.append(dict(q,points=value))
        out.update(outline=d.get('outline',''),checked=d.get('checked',{}),buildMode=d.get('buildMode','manual'),qs=qs,total=sum(q['points'] for q in qs),scores=d.get('scores',{}))
    elif k=='考试':
        p=record(db,'试卷',int(d['paper']))
        existing=record(db,k,editing) if editing else {}
        require(not p.get('draft') and (p.get('enabled',True) or p['name']==existing.get('paper')),'请选择已发布的启用试卷')
        start,end=stamp(d['start']),stamp(d['end'])
        require(60<=end-start<=36000 and end>time.time(),'考试时间无效（时长须为 1–600 分钟）')
        require(len(d.get('desc',''))<=200,'考试说明不能超过200个字符')
        require(d['entry'] in ('名单内扫码','扫码入场') and d['publish'] in ('立即公布','结束后公布'),'配置无效')
        late=int(d.get('late',15))
        require(late*60<end-start and 0<=late<=120,'允许迟到为 0–120 分钟')
        limit=int(d.get('switchLimit',0))
        require(0<=limit<=99,'切屏阈值无效')
        out.update(early=d.get('early',True),shuffleQ=d.get('shuffleQ',False),shuffleO=d.get('shuffleO',False),switchLimit=limit,switchRule=d.get('switchRule','自动交卷'))
        names=exam_orgs(d)
        require(isinstance(names,list) and all(isinstance(n,str) for n in names),'考生范围无效')
        names=list(dict.fromkeys(names))
        allowed_orgs={o['name'] for o in records(db,'机构') if o.get('enabled',True)}
        if editing:allowed_orgs.update(exam_orgs(record(db,k,editing)))
        require(set(names)<=allowed_orgs,'考生范围无效')
        scope='、'.join(names) or '全部机构'
        if len(names)>1:out['scopeOrgs']=names
        out['autoSubmit']=d.get('autoSubmit',True)
        roster={s['phone']:{'name':s['name'],'org':s['org']} for s in records(db,'学生') if s.get('enabled',True) and (not names or s['org'] in names)}
        require(all(complete_identity(person) for person in roster.values()),'考试范围内有学生缺少姓名或所属机构，请先完善学生档案')
        out['rosterPeople']=roster
        out.update(scope=scope,late=late,paper=p['name'],qs=p['qs'],total=p['total'],start=start,end=end,entry=d['entry'],publish=d['publish'],code=secrets.token_urlsafe(14),roster=list(roster),desc=d.get('desc',''))
    return out

def finish(db,a,now,mode="正常交卷",manual=False):
    mode="超时自动交卷" if now>=a["deadline"] and not manual else mode
    db.execute("insert into submit_modes values(?,?,?) on conflict do nothing",(a["exam"],a["phone"],mode))
    qs=json.loads(a['paper']); answers=json.loads(a['answers'])
    score=sum(q['points'] for q in qs if answers.get(str(q['id']),[])==q['right'])
    db.execute('update attempts set finished=?,score=? where exam=? and phone=? and finished is null',(min(now,a['deadline']),score,a['exam'],a['phone']))

def service(db,path,d,token,now):
    if path=='otp':
        require(d.get('role','h5')=='h5','平台账号请使用密码登录')
        phone=d['phone']
        require(re.fullmatch(r'1[3-9]\d{9}',phone),'请输入正确的 11 位手机号')
        last=db.execute('select issued from codes where phone=?',(phone,)).fetchone()
        require(not last or now-last[0]>=60,'请在 60 秒后重试',429)
        code='123456'
        db.execute('insert into codes values(?,?,?,0) on conflict(phone) do update set digest=excluded.digest,issued=excluded.issued,tries=0',(phone,hashlib.sha256(code.encode()).hexdigest(),now))
        print(f'本地验证码 {phone} {code}',flush=True)
        return {}
    if path=='login':
        if d.get('role')=='pc':
            account=d.get('account')
            if account=='admin':
                require(hmac.compare_digest(d['password'].encode(),PASSWORD.encode()),'账号或密码错误',401)
                who='admin'
            else:
                acc=next((a for a in records(db,'账号') if a['name']==account),None)
                require(acc and acc['enabled'] and hmac.compare_digest(password_hash(d['password'],acc['salt']),acc['digest']),'账号或密码错误或已停用',401)
                require(record(db,'角色',acc['roleId'])['enabled'],'角色已停用',403)
                who='pc/'+str(acc['id'])
        else:
            who=d['phone']
            c=db.execute('select * from codes where phone=?',(who,)).fetchone()
            require(c and now-c['issued']<300 and c['tries']<5,'请重新获取验证码',401)
            if not hmac.compare_digest(hashlib.sha256(d['code'].encode()).hexdigest(),c['digest']):
                db.execute('update codes set tries=tries+1 where phone=?',(who,))
                db.commit()
                raise Failure(401,'验证码错误')
            db.execute('delete from codes where phone=?',(who,))
        t=secrets.token_urlsafe(32)
        db.execute('insert into sessions values(?,?,?)',(t,who,now+604800))
        return {'cookie':t,'who':who}
    session=db.execute('select who from sessions where token=? and expires>?',(token,now)).fetchone()
    require(session,'请先登录',401)
    who=session[0]
    if path=='logout':
        db.execute('delete from sessions where token=?',(token,))
        return {}
    if who=='admin' or who.startswith('pc/'):
        allowed=set(KINDS+('申请','成绩'))
        scopes=set()
        if who!='admin':
            acc=record(db,'账号',int(who[3:]))
            role=record(db,'角色',acc['roleId'])
            require(acc['enabled'] and role['enabled'],'账号或角色已停用',403)
            allowed=set(role['menus'])-{'角色','账号'}
            scopes=set(role.get('orgs',[]))
        def visible(kind,row):
            if not scopes:return True
            if kind=='机构':return row['name'] in scopes
            if kind=='学生':return row['org'] in scopes
            if kind=='考试':return bool(exam_orgs(row)) and set(exam_orgs(row))<=scopes
            return True
        target={'qr':'考试','review':'申请','submission':'成绩','examResults':'成绩','endExam':'考试','entries':'申请','archiveEntry':'申请'}.get(path,d.get('kind'))
        require(path=='list' or target in allowed,'没有此操作权限',403)
        if path in ('template','import','previewImport'):
            k=d['kind'];require(k in imports.HEADERS,'不支持此模块')
            if path=='template':
                return {'file':imports.template(k,[o['name'] for o in records(db,'机构') if o.get('enabled',True) and visible('机构',o)],records(db,'大纲'))}
            if k in ('学生','机构') and ('filename' in d or path=='previewImport'):
                results=[]
                db.execute('savepoint directory_import')
                try:
                    for line,item,error in imports.directory_rows(k,d['file'],d.get('filename','模板.xlsx')):
                        if not error:
                            try:
                                obj=validate(db,k,item)
                                require(visible(k,obj),'超出机构权限',403)
                                insert(db,k,obj)
                            except Failure as err:error=err.args[-1]
                        results.append(dict(line=line,error=error))
                except (ValueError,BadZipFile,KeyError) as err:
                    raise Failure(400,'无法读取工作簿：'+str(err)) from err
                finally:
                    if path=='previewImport':db.execute('rollback to directory_import')
                    db.execute('release directory_import')
                return {'count':sum(not r['error'] for r in results),'rows':results}
            if k=='题目':
                results=[]
                preview=path=='previewImport'
                names={q['name'] for q in records(db,k)}
                outlines={o['name']:o for o in records(db,'大纲')}
                try:
                    for line,item,error in imports.question_rows(d['file'],d.get('filename','题库.xlsx')):
                        if not error:
                            try:
                                obj=validate(db,k,item,question_names=names,outline_index=outlines)
                                names.add(obj['name'])
                                if not preview:insert(db,k,obj)
                            except Failure as err:error=err.args[-1]
                        results.append(dict(line=line,error=error))
                except (ValueError,BadZipFile,KeyError) as err:
                    raise Failure(400,'无法读取题库工作簿：'+str(err))
                return {'count':sum(not r['error'] for r in results),'rows':results}
            if k=='大纲':
                try:item,count=imports.outline_file(d.get('filename',''),d['file'])
                except (ValueError,BadZipFile) as err:raise Failure(400,str(err))
                obj=validate(db,k,item)
                if path=='import':insert(db,k,obj)
                return {'count':count,'name':obj['name']}
            require(path=='import','此模块不支持预览')
            count=0;line=1
            try:
                for line,item in imports.rows(k,d['file']):
                    obj=validate(db,k,item)
                    require(visible(k,obj),'超出机构权限',403)
                    insert(db,k,obj)
                    count+=1
            except (ValueError,BadZipFile,Failure) as err:
                raise Failure(400,f'导入第 {line} 行附近失败：{err.args[-1]}')
            return {'count':count}
        if path=='resetPassword':
            require(who=='admin' and d['kind']=='账号','没有此操作权限',403)
            acc=record(db,'账号',int(d['id']))
            salt=secrets.token_hex(16)
            acc.update(salt=salt,digest=password_hash('12345678',salt))
            db.execute('update records set body=? where id=?',(json.dumps(acc),acc['id']))
            db.execute('delete from sessions where who=?',('pc/'+str(acc['id']),))
            return {}
        if path in ('entries','archiveEntry'):
            exam=record(db,'考试',int(d['exam']))
            require(visible('考试',exam) and not exam.get('draft'),'无权查看入场记录',403)
            students={s['phone']:s for s in records(db,'学生')}
            if path=='archiveEntry':
                phone=d['phone']
                require('学生' in allowed,'没有建立档案权限',403)
                require(db.execute('select 1 from requests where exam=? and phone=?',(exam['id'],phone)).fetchone(),'入场记录不存在')
                if phone in students:return {}
                student=validate(db,'学生',dict(name=d['name'],org=d['org'],phone=phone))
                require(visible('学生',student),'超出机构权限',403)
                insert(db,'学生',student)
                db.execute('update profiles set name=?,org=? where phone=?',(student['name'],student['org'],phone))
                return {}
            if now>=exam['end']:
                db.execute("update requests set status='已失效' where exam=? and status='待核实'",(exam['id'],))
            rows=[]
            for entry in db.execute('''select r.phone,r.status,p.name,p.org,c.scanned,c.reason
                    from requests r left join profiles p using(phone) left join entry_checks c using(exam,phone)
                    where r.exam=? order by c.scanned desc,r.phone''',(exam['id'],)):
                row=dict(entry)
                student=students.get(row['phone'],{})
                row.update(name=row['name'] or student.get('name','—'),org=row['org'] or student.get('org','—'),
                           archived=bool(student))
                rows.append(row)
            return {'rows':rows,'canArchive':'学生' in allowed}
        if path=='endExam':
            exam=record(db,'考试',int(d['exam']))
            require(visible('考试',exam),'超出机构权限',403)
            require(not exam.get('draft') and exam['start']<=now<exam['end'],'考试未在进行中')
            exam.update(end=now,updated=now)
            db.execute('update records set body=? where id=?',(json.dumps(exam),exam['id']))
            db.execute('update attempts set deadline=? where exam=? and finished is null',(now,exam['id']))
            for a in db.execute('select * from attempts where exam=? and finished is null',(exam['id'],)).fetchall():
                finish(db,a,now)
            db.execute("update requests set status='已失效' where exam=? and status='待核实'",(exam['id'],))
            return {}
        if path=='examResults':
            exam=record(db,'考试',int(d['exam']))
            require(visible('考试',exam),'超出机构权限',403)
            require(not exam.get('draft') and (now>=exam['end'] or
                    (now>=exam['start'] and exam['publish']=='立即公布')),'成绩尚未公布')
            for a in db.execute('select * from attempts where exam=? and finished is null and deadline<=?',(exam['id'],now)).fetchall():
                if exam.get('autoSubmit',True):finish(db,a,now)
            people=dict(exam.get('rosterPeople',{}))
            for person in [*db.execute('select * from profiles'),*records(db,'学生')]:
                if complete_identity(person):people[person['phone']]=person
            rows=[]
            submitted=set()
            for a in db.execute('''select a.phone,a.started,a.finished,a.score,a.deadline,m.mode,
                       coalesce(s.count,0) as switches from attempts a left join submit_modes m using(exam,phone)
                       left join switches s using(exam,phone) where a.exam=? and a.finished is not null
                       order by a.score desc,a.finished''',(exam['id'],)):
                row=dict(a)
                phone=row['phone']
                submitted.add(phone)
                row['mode']=row['mode'] or ('超时自动交卷' if row['finished']==row['deadline'] else '已交卷')
                rows.append(row)
            pending={a['phone']:a['started'] for a in db.execute('select phone,started from attempts where exam=? and finished is null',(exam['id'],))}
            for phone in dict.fromkeys([*exam['roster'],*pending]):
                if phone in submitted:continue
                started=pending.get(phone)
                mode=('未交卷' if now>=exam['end'] else '答题中') if started else ('缺考' if now>=exam['end'] else '未入场')
                rows.append(dict(phone=phone,mode=mode,score=None,started=started))
            scope=exam_orgs(exam)
            for row in rows:
                person=people.get(row['phone'])
                row.update(name=person['name'] if person else '历史姓名未留存',
                           org=person['org'] if person else (scope[0] if len(scope)==1 and row['phone'] in exam['roster'] else '—'))
            return {'rows':rows,'exam':{k:exam[k] for k in ('id','name','start','end','total','roster')}}
        if path=='submission':
            exam=record(db,'考试',int(d['exam']))
            require(visible('考试',exam),'超出机构权限',403)
            row=db.execute('select * from attempts where exam=? and phone=? and finished is not null',(exam['id'],d['phone'])).fetchone()
            require(row,'未找到已提交的答卷',404)
            return {'name':exam['name'],'score':row['score'],'used':row['finished']-row['started'],'qs':json.loads(row['paper']),'answers':json.loads(row['answers'])}
        if path=='qr':
            e=record(db,'考试',int(d['exam']))
            require(visible('考试',e) and not e.get('draft') and now<e['end'],'考场码不可用')
            origin=os.environ.get('MINDEXAM_H5_ORIGIN') or d.get('origin','http://127.0.0.1:8765')
            parts=urlsplit(origin)
            require(parts.scheme in ('http','https') and parts.hostname and not parts.username and parts.path in ('','/') and not parts.query and not parts.fragment,'入场地址无效')
            url=f"{parts.scheme}://{parts.netloc}/h5?code={e['code']}"
            qr=QRCode(None,1);qr.addData(url);qr.make()
            return {'matrix':qr.modules,'url':url}
        if path=='list':
            kinds=set(KINDS)&allowed | {'考试'}
            if '大纲' in kinds:kinds.add('题目')
            grouped={k:[] for k in kinds}
            placeholders=','.join('?' for _ in kinds)
            for row in db.execute(f'select id,kind,body from records where kind in ({placeholders}) order by id desc',tuple(kinds)):
                grouped[row['kind']].append(dict(json.loads(row['body']),id=row['id']))
            exams={e['id']:e for e in grouped['考试']}
            for e in exams.values():
                if now>=e['end']:db.execute("update requests set status='已失效' where exam=? and status='待核实'",(e['id'],))
            for a in db.execute('select * from attempts where finished is null and deadline<=?',(now,)).fetchall():
                if exams[a['exam']].get('autoSubmit',True):finish(db,a,now)
            result={k:[{key:v for key,v in row.items() if key not in ('salt','digest')} for row in grouped[k] if visible(k,row)] for k in KINDS if k in allowed}
            if '大纲' in result:
                questions=grouped['题目']
                for outline in result['大纲']:
                    linked=[link for q in questions for link in question_links(q) if link['outline']==outline['name']]
                    paths=set(outline.get('items',[]))
                    outline['questions']=len(linked)
                    outline['coverage']=round(100*len(paths & {q.get('category') for q in linked})/len(paths)) if paths else 0
            if '申请' in allowed:
                result['申请']=[dict(r) for r in db.execute('select r.*,p.name,p.org from requests r left join profiles p using(phone)')]
            if '申请' in result:
                for r in result['申请']:r['examName']=exams[r['exam']]['name']
            if '成绩' in allowed:
                result['成绩']=[dict(r) for r in db.execute('select exam,phone,finished,score from attempts where finished is not null')]
            if '成绩' in result:
                for r in result['成绩']:r['examName']=exams[r['exam']]['name']
            for key in ('申请','成绩'):
                if key in result and scopes:
                    result[key]=[r for r in result[key] if visible('考试',exams[r['exam']])]
            return result
        if path in ('update','delete'):
            k=d['kind'];old=record(db,k,int(d['id']))
            require(visible(k,old),'无权修改',403)
            require(k!='考试' or old.get('draft') or now<old['start'],'已开考，不能修改')
            if path=='update':
                obj=validate(db,k,d,old['id'])
                # The existing organization is already in scope. Its role bindings follow the rename.
                if k!='机构':require(visible(k,obj),'超出机构权限',403)
                if k=='考试':
                    require(old.get('draft') or not obj['draft'],'已发布的考试不能转为草稿')
                    obj['code']=old['code']
                if k=='机构' and old['name']!=obj['name']:
                    rename_org_references(db,old['name'],obj['name'])
                if k=='大纲' and old['name']!=obj['name']:
                    require(not any(any(link['outline']==old['name'] for link in question_links(q)) for q in records(db,'题目')),'大纲已被题目引用')
                if k=='学生':
                    require(old['phone']==obj['phone'],'手机号不可更改')
                    db.execute('update profiles set name=?,org=? where phone=?',(obj['name'],obj['org'],obj['phone']))
                db.execute('update records set body=? where id=?',(json.dumps(obj),old['id']))
            else:
                if k=='学生':
                    for exam in records(db,'考试'):
                        if old['phone'] in exam['roster'] and old['phone'] not in exam.get('rosterPeople',{}):
                            snapshot=exam.get('rosterPeople',{})
                            snapshot[old['phone']]={'name':old['name'],'org':old['org']}
                            save_record(db,dict(exam,rosterPeople=snapshot))
                if k=='大纲':require(not any(any(link['outline']==old['name'] for link in question_links(q)) for q in records(db,'题目')),'大纲已被题目引用')
                if k=='题目':require(not any(any(q['id']==old['id'] for q in p['qs']) for p in records(db,'试卷')),'题目已被试卷引用')
                if k=='试卷':require(not any(e['paper']==old['name'] for e in records(db,'考试')),'试卷已被考试引用')
                if k=='角色':
                    require(all(a['roleId']!=old['id'] for a in records(db,'账号')),'角色已被账号使用')
                if k=='机构':
                    require(not any(a['org']==old['name'] for a in records(db,'学生')),'机构已被学生使用')
                if k=='考试':
                    db.execute('delete from requests where exam=?',(old['id'],))
                    db.execute('delete from entry_checks where exam=?',(old['id'],))
                db.execute('delete from records where id=?',(old['id'],))
            return {}
        if path=='create':
            k=d['kind'];require(k in KINDS,'类型无效')
            obj=validate(db,k,d)
            require(visible(k,obj),'超出机构权限',403)
            return {'id':insert(db,k,obj)}
        if path=='review':
            require(d['status'] in ('已准入','已拒绝'),'审核结果无效')
            exam=record(db,'考试',d['exam'])
            require(visible('考试',exam),'超出机构权限',403)
            require(now<exam['end'],'申请已失效')
            require(exam['entry']=='名单内扫码' and d['phone'] not in exam['roster'],'无需审核该考生')
            require(db.execute("update requests set status=? where exam=? and phone=?",(d['status'],d['exam'],d['phone'])).rowcount,'入场记录不存在')
            return {}
        raise Failure(404,'未知操作')
    profile=db.execute('select * from profiles where phone=?',(who,)).fetchone()
    student=next((s for s in records(db,'学生') if s['phone']==who),{})
    identity=complete_identity(student,profile)
    if path=='profile':
        require(0<len(d['name'].strip())<=30 and any(o['name']==d['org'] and o.get('enabled',True) for o in records(db,'机构')),'请填写姓名并选择机构')
        if student:
            student.update(name=d['name'].strip(),org=d['org'])
            db.execute('update records set body=? where id=?',(json.dumps(student),student['id']))
        db.execute('insert into profiles values(?,?,?) on conflict(phone) do update set name=excluded.name,org=excluded.org',(who,d['name'].strip(),d['org']))
        return {}
    if path=='home':
        exams=[]
        for e in records(db,'考试'):
            if e.get('draft'):continue
            req=db.execute('select status from requests where exam=? and phone=?',(e['id'],who)).fetchone()
            a=db.execute('select * from attempts where exam=? and phone=?',(e['id'],who)).fetchone()
            if a and not a['finished'] and now>=a['deadline'] and e.get('autoSubmit',True):
                finish(db,a,now)
            if who in e['roster'] or req or a:
                exams.append({k:e[k] for k in ('id','name','start','end','desc','total','paper','entry','publish','scope')}|{k:e.get(k) for k in ('late','switchLimit','switchRule')}|{'count':len(e['qs']),'duration':(e['end']-e['start'])//60,'status':('已失效' if req[0]=='待核实' and now>=e['end'] else req[0]) if req else '', 'attempt':bool(a),'autoSubmit':e.get('autoSubmit',True),'finished':bool(a and (a['finished'] or (now>=a['deadline'] and e.get('autoSubmit',True))))})
        return {'phone':who,'name':identity.get('name',''),'org':identity.get('org',''),'orgs':[s['name'] for s in records(db,'机构') if s.get('enabled',True)],'exams':exams}
    if path=='enter':
        e=next((e for e in records(db,'考试') if e['code']==d['code'] and not e.get('draft')),None)
        require(e,'考场码无效')
        require(now<e['end'],'考试已结束')
        require(now<=e['start']+60*e.get('late',15),'已超过允许入场时间')
        approved=e['entry']=='扫码入场' or who in e['roster']
        if now<e['start'] and approved:
            raise Failure(400,'考试未开始，请在开考后扫码入场')
        if not complete_identity(identity,e.get('rosterPeople',{}).get(who)):
            return {'profileRequired':True}
        inserted=db.execute('insert into requests values(?,?,?) on conflict do nothing',(e['id'],who,'已准入' if approved else '待核实'))
        if inserted.rowcount:
            reason=''
            if not approved:
                if not student:reason='平台无该考生档案，不在本场考试名单内'
                elif exam_orgs(e) and student['org'] not in exam_orgs(e):reason='所属机构不在本场考试考生范围内'
                else:reason='不在本场考试名单内'
            db.execute('insert into entry_checks values(?,?,?,?)',(e['id'],who,now,reason))
        return {'id':e['id']}
    require(path in ('attempt','submit','answer','flag','switch'),'无权访问',403)
    e=record(db,'考试',int(d['exam']))
    args=(e['id'],who)
    a=db.execute('select * from attempts where exam=? and phone=?',args).fetchone()
    if not a and path=='attempt':
        person=complete_identity(identity,e.get('rosterPeople',{}).get(who))
        require(person,'请先完善姓名和所属机构，再开始答题')
        req=db.execute('select status from requests where exam=? and phone=?',args).fetchone()
        require(req and req[0]=='已准入','请扫码并完成入场核验',403)
        require(e['start']<=now<e['end'],'当前不在考试时段')
        require(now<=e['start']+60*e.get('late',15),'已超过允许入场时间')
        if not complete_identity(e.get('rosterPeople',{}).get(who)):
            snapshot=e.get('rosterPeople',{}) | {who:person}
            save_record(db,dict(e,rosterPeople=snapshot))
        qs=e['qs']
        rng=secrets.SystemRandom()
        if e.get('shuffleQ'):rng.shuffle(qs)
        if e.get('shuffleO'):
            for q in qs:
                if q['type']=='判断':continue
                order=list(range(len(q['options'])));rng.shuffle(order)
                q['options']=[q['options'][i] for i in order]
                q['right']=[j for j,i in enumerate(order) if i in q['right']]
        db.execute("insert into attempts values(?,?,?,?,?,'{}',null,null)",(*args,now,e['end'],json.dumps(qs)))
    a=db.execute('select * from attempts where exam=? and phone=?',args).fetchone()
    require(a,'尚未开始答题')
    qs=json.loads(a['paper'])
    if not a['finished'] and now>=a['deadline']:
        if e.get('autoSubmit',True):finish(db,a,now)
        elif path=='submit':finish(db,a,now,manual=True)
        else:require(path=='attempt','答题时间已到，请手动交卷')
    elif path=='flag' and not a['finished']:
        require(any(q['id']==d['qid'] for q in qs),'无效题号')
        if d['marked']:
            db.execute('insert into flags values(?,?,?) on conflict do nothing',(*args,d['qid']))
        else:
            db.execute('delete from flags where exam=? and phone=? and qid=?',(*args,d['qid']))
    elif path=='switch' and not a['finished'] and e.get('switchLimit'):
        db.execute('insert into switches values(?,?,1) on conflict(exam,phone) do update set count=switches.count+1',args)
        count=db.execute('select count from switches where exam=? and phone=?',args).fetchone()[0]
        if count>=e['switchLimit'] and e.get('switchRule')=='自动交卷':finish(db,a,now,'违纪强制交卷')
    elif path in ('answer','submit') and not a['finished']:
        if path=='answer':
            q=next((q for q in qs if q['id']==d['qid']),None)
            picks=sorted(set(d['picks']))
            require(q and all(type(i)==int and 0<=i<len(q['options']) for i in picks) and (q['type']=='多选' or len(picks)<=1),'无效答案')
            answers=json.loads(a['answers']);answers[str(q['id'])]=picks
            db.execute('update attempts set answers=? where exam=? and phone=?',(json.dumps(answers),*args))
        else:
            require(e.get('early',True),'本场考试不允许提前交卷')
            finish(db,a,now)
    require(path in ('answer','submit','attempt','flag','switch'),'未知操作',404)
    a=db.execute('select * from attempts where exam=? and phone=?',args).fetchone()
    visible=a['finished'] and (e['publish']=='立即公布' or now>=e['end'])
    return {'awaitSubmit':not a['finished'] and now>=a['deadline'],'flags':[r[0] for r in db.execute('select qid from flags where exam=? and phone=?',args)],'switchLimit':e.get('switchLimit',0),'early':e.get('early',True),'used':(a['finished'] or now)-a['started'],'finished':bool(a['finished']),'deadline':a['deadline'],'answers':json.loads(a['answers']),'score':a['score'] if visible else None,'qs':[q if visible else {k:q[k] for k in ('id','name','type','options','points','images') if k in q} for q in qs]}

class Handler(BaseHTTPRequestHandler):
    def reply(self,status,body,mime,cookie=None):
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        if cookie:self.send_header('Set-Cookie',cookie)
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        p=unquote(urlsplit(self.path).path)
        match=re.fullmatch(r'/api/(pc|h5)/images/([0-9a-f]{64})',p)
        if match:
            role,key=match.groups()
            token=SimpleCookie(self.headers.get('Cookie','')).get('mx_'+role)
            db=connect()
            try:
                session=db.execute('select who from sessions where token=? and expires>?',(token.value if token else '',int(time.time()))).fetchone()
                if not session:return self.send_error(401)
                who=session[0]
                if role=='pc' and who!='admin':
                    if not who.startswith('pc/'):return self.send_error(403)
                    acc=next((a for a in records(db,'账号') if a['id']==int(who[3:])),{})
                    role_record=next((r for r in records(db,'角色') if r['id']==acc.get('roleId')),{})
                    if not (acc.get('enabled') and role_record.get('enabled') and set(role_record['menus']) & {'题目','试卷','成绩','考试'}):return self.send_error(403)
                if role=='h5' and not db.execute('select 1 from attempts where phone=? and paper like ?',(who,'%'+key+'%')).fetchone():return self.send_error(403)
                row=db.execute('select mime,body from images where key=?',(key,)).fetchone()
                if not row:return self.send_error(404)
                return self.reply(200,row['body'],row['mime'])
            finally:db.close()
        if p in ('/replica/pc','/replica/h5'):
            query=urlsplit(self.path).query
            target=p.removeprefix('/replica')+('?' + query if query else '')
            self.send_response(302)
            self.send_header('Location',target)
            self.send_header('Content-Length','0')
            self.end_headers()
            return
        files={'/':'index.html','/pc':'index.html','/h5':'index.html','/ui.js':'ui.js','/ui.css':'ui.css','/lists.js':'lists.js','/dictionary.js':'dictionary.js','/papers.js':'papers.js','/exam-views.js':'exam-views.js','/exam-views.css':'exam-views.css','/lists.css':'lists.css','/list-empty.png':'list-empty.png','/outline.js':'outline.js','/outline.css':'outline.css'}
        if p in files:
            f=ROOT/'web'/files[p]
        elif re.fullmatch(r'/assets/[^/]+\.png',p):
            f=ROOT.parent/'设计稿/MindExam考试平台_slices'/p[8:]
        else:return self.send_error(404)
        if not f.is_file():return self.send_error(404)
        self.reply(200,f.read_bytes(),{'.html':'text/html; charset=utf-8','.css':'text/css','.js':'text/javascript','.png':'image/png'}[f.suffix])
    def do_POST(self):
        cookie=None
        try:
            require(self.headers.get('Content-Type','').split(';')[0]=='application/json','请求格式错误',415)
            n=int(self.headers.get('Content-Length',0));require(0<n<=(7_000_000 if self.path in ('/api/pc/import','/api/pc/previewImport') else 35_100_000 if self.path in ('/api/pc/create','/api/pc/update') else 500000),'请求大小无效')
            _,api,role,path=self.path.split('/')
            require(api=='api' and role in ('pc','h5'),'无效路径')
            d=json.loads(self.rfile.read(n));require(isinstance(d,dict),'请求格式错误')
            d['role']=role
            key='mx_'+role
            jar=SimpleCookie(self.headers.get('Cookie',''))
            db=connect()
            try:
                with db:
                    db.execute('begin immediate')
                    result=service(db,path,d,jar[key].value if key in jar else '',int(time.time()))
            finally:db.close()
            if 'cookie' in result:
                cookie=f"{key}={result.pop('cookie')}; Path=/api/{role}/; HttpOnly; SameSite=Strict; Max-Age=604800"
            status=200
        except Failure as ex:status,msg=ex.args;result={'error':msg}
        except ImportError:status=503;result={'error':'Excel 模块需要安装 requirements.txt 中的依赖'}
        except (ValueError,TypeError,KeyError,AttributeError):status=400;result={'error':'参数错误'}
        self.reply(status,json.dumps(result,ensure_ascii=False).encode(),'application/json; charset=utf-8',cookie)

if __name__=='__main__':
    initialize()
    port=int(os.getenv('PORT','8765'))
    print(f'http://127.0.0.1:{port}/pc  /h5',flush=True)
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()
