'use strict';
const pc=location.pathname!='/h5', root=document.querySelector('#root'), modal=document.querySelector('#modal');
const $=s=>document.querySelector(s), esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const logo='<img class="logo" src="/assets/logo@2x(2).png" alt="">';
const fmt=t=>new Date(t*1000).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false});
const listQueries=new Map();
let plainPhone=false;
const phoneText=v=>plainPhone?v:v?.replace(/^(\d{3})\d{4}(\d{4})$/,'$1****$2');
let data,menu='数据看板',tab='进行中',test,idx=0,activeExam,screen='home',busy=false,otpUntil=0;
let code=new URLSearchParams(location.search).get('code')||'';
const labels={机构:'机构管理',大纲:'考核大纲',题目:'题库管理',试卷:'试卷管理',考试:'考试管理',学生:'学生管理',字典:'字典管理',申请:'入场申请',成绩:'考试成绩',角色:'角色管理',账号:'账号管理'};
function btn(t,act,id='',cls=''){return '<button type="button" class="'+cls+'" data-act="'+act+'" data-id="'+esc(id)+'">'+esc(t)+'</button>'}
function field(t,n,body){return '<label for="'+n+'">'+t+'</label>'+body}
function input(t,n,type='text',v=''){return field(t,n,'<input required id="'+n+'" name="'+n+'" type="'+type+'" value="'+esc(v)+'">')}
function select(t,n,opts){return field(t,n,'<select '+(['outline','category','outlinePool'].includes(n)?'':'required')+' id="'+n+'" name="'+n+'">'+opts.map(x=>'<option value="'+esc(x[0])+'">'+esc(x[1])+'</option>').join('')+'</select>')}
function choices(arr){return arr.map(x=>[x,x])}
function area(t,n){return field(t,n,'<textarea id="'+n+'" name="'+n+'"></textarea>')}
function form(action,body,label){return '<form data-form="'+action+'">'+body+'<p class="err" role="alert"></p><button class="primary">'+label+'</button></form>'}
function pop(title,body){
 modal.className='';
 modal.setAttribute('aria-labelledby','dialog-heading');
 modal.innerHTML='<header class="dialog-head"><h2 id="dialog-heading">'+esc(title)+'</h2><button type="button" data-act="close" aria-label="关闭">×</button></header><div class="dialog-body">'+body+'</div>';
 const content=modal.querySelector('.dialog-body'),f=content.querySelector('form');
 const footer=document.createElement('div');footer.className='dialog-foot';
 if(f){
   f.id='dialog-form';
   const save=f.querySelector('button.primary');save.setAttribute('form',f.id);
   footer.innerHTML=btn('取消','close');footer.append(save);
 }else{
   while(content.lastElementChild?.matches('button')){
     footer.prepend(content.lastElementChild);
   }
   if(!footer.children.length)footer.innerHTML=btn('关闭','close');
 }
 modal.append(footer);
 if(!modal.open)modal.showModal();
}
function notify(msg){const n=$('#notice');n.textContent=msg;setTimeout(()=>{if(n.textContent===msg)n.textContent=''},3000)}
async function api(path,d={}){const r=await fetch('/api/'+(pc?'pc':'h5')+'/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});const obj=await r.json();if(!r.ok)throw Error(obj.error);return obj}
async function continueCandidateSession(){
 const key='guide-'+data.phone;
 if(!localStorage.getItem(key)){
   const dialog=$('#welcome-template').content.firstElementChild.cloneNode(true);
   document.body.append(dialog);
   dialog.oncancel=event=>event.preventDefault();
   dialog.querySelector('button').onclick=()=>{
     localStorage.setItem(key,'1');
     dialog.close();
   };
   const acknowledged=new Promise(resolve=>dialog.addEventListener('close',resolve,{once:true}));
   dialog.showModal();
   await acknowledged;
   dialog.remove();
 }
 if(code)await enter();
}
function login(){
 if(!pc){
   const phone=field('手机号码','phone','<div class="phone-box"><img alt="" src="/assets/mobile@2x.png"><input id="phone" name="phone" type="tel" inputmode="numeric" autocomplete="tel-national" maxlength="11" pattern="1[3-9][0-9]{9}" placeholder="请输入手机号码" required></div>');
   const otp=field('短信验证码','code','<div class="phone-box"><img alt="" src="/assets/shield@2x.png"><input id="code" name="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" pattern="[0-9]{6}" placeholder="请输入验证码" required>'+btn('发送验证码','otp')+'</div>');
   root.innerHTML='<section class="phone-login"><div class="login-mast">MindExam考试平台</div><div class="login-hero"><img alt="" src="/assets/MIMO · Zippy闪答精灵备份@2x.png"><h1>欢迎登录</h1><p>使用报名时登记的手机号登录</p></div><section class="login">'+form('login',phone+otp,'登录')+'<small class="privacy"><img alt="" src="/assets/shield@2x.png">我们将严格保护您的信息安全</small></section></section>';
   return;
 }
 const account=field('用户名','account','<input id="account" name="account" value="admin" autocomplete="username" required>');
 const password=field('密码','password','<div class="password-field"><input id="password" name="password" placeholder="请输入密码" type="password" autocomplete="current-password" required><button type="button" data-act="passwordToggle" aria-label="显示密码" aria-pressed="false"><img alt="" src="/assets/eye-slash@2x.png"></button></div>');
 root.innerHTML='<div class="login-page desktop-login"><header>'+logo+'MindExam考试平台</header><img class="login-art" alt="" src="/assets/主图@2x.png"><section class="login"><h2>欢迎登录</h2>'+form('login',account+password,'登录')+'</section></div>';
}

async function refresh(){data=await api(pc?'list':'home');if(pc)admin();else mobile()}
  function navIcon(paths) {
    return '<svg class="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">' + paths + '</svg>';
  }
  const NAV_ICONS = {
    // 数据看板：四宫格指标面板
    dashboard: navIcon(
      '<rect x="3" y="3" width="7.5" height="9" rx="1.6"/><rect x="13.5" y="3" width="7.5" height="5.5" rx="1.6"/>' +
      '<rect x="13.5" y="11.5" width="7.5" height="9.5" rx="1.6"/><rect x="3" y="15" width="7.5" height="6" rx="1.6"/>'
    ),
    // 考核大纲：层级缩进列表
    syllabus: navIcon(
      '<path d="M21 6H8"/><path d="M21 12h-8"/><path d="M21 18h-8"/>' +
      '<path d="M3 6v4c0 1.1.9 2 2 2h3"/><path d="M3 10v6c0 1.1.9 2 2 2h3"/>'
    ),
    // 题库管理：题卡堆叠
    question: navIcon(
      '<path d="M12 3 21 7.5 12 12 3 7.5 12 3Z"/><path d="M3 12.4 12 16.9l9-4.5"/><path d="M3 16.9 12 21.4l9-4.5"/>'
    ),
    // 试卷管理：试卷文档
    paper: navIcon(
      '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8l-5-5z"/>' +
      '<path d="M14 3v5h5"/><path d="M9 13h6"/><path d="M9 17h4"/>'
    ),
    // 考试管理：日历 + 对勾
    exam: navIcon(
      '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M8 3v4"/><path d="M16 3v4"/>' +
      '<path d="M3 10h18"/><path d="m9 15.5 2 2 4-4"/>'
    ),
    // 学生管理：两位用户
    student: navIcon(
      '<path d="M15 20v-1.5a4 4 0 0 0-4-4H6.5a4 4 0 0 0-4 4V20"/>' +
      '<circle cx="8.75" cy="7.5" r="3.75"/>' +
      '<path d="M21.5 20v-1.5a4 4 0 0 0-3-3.87"/><path d="M16 3.9a4 4 0 0 1 0 7.2"/>'
    ),
    // 机构管理：楼宇
    org: navIcon(
      '<rect x="4" y="3" width="16" height="18" rx="1.8"/><path d="M10 21v-4.5h4V21"/>' +
      '<path d="M8.5 7h1.5"/><path d="M14 7h1.5"/><path d="M8.5 11h1.5"/><path d="M14 11h1.5"/>'
    ),
    // 账号管理：身份卡
    account: navIcon(
      '<rect x="2.5" y="5" width="19" height="14" rx="2"/><circle cx="8.6" cy="10.8" r="2.1"/>' +
      '<path d="M5.6 16c.6-1.5 1.7-2.2 3-2.2s2.4.7 3 2.2"/><path d="M15 10h4"/><path d="M15 14h4"/>'
    ),
    // 角色管理：权限盾牌
    role: navIcon(
      '<path d="M12 3 5 5.8v5.4c0 4.3 2.9 7.8 7 9.8 4.1-2 7-5.5 7-9.8V5.8L12 3z"/><path d="m9 11.8 2.2 2.2 4-4"/>'
    ),
    // 字典管理：翻开书本
    dict: navIcon(
      '<path d="M4 4.5h5.5a2.5 2.5 0 0 1 2.5 2.5v13a2.5 2.5 0 0 0-2.5-2.5H4z"/>' +
      '<path d="M20 4.5h-5.5A2.5 2.5 0 0 0 12 7v13a2.5 2.5 0 0 1 2.5-2.5H20z"/>'
    )
  };

const navGroups=[
 ['工作台',['数据看板']],
 ['考务建设',['大纲','题目','试卷','考试']],
 ['基础数据',['学生','机构','账号','角色']],
 ['系统配置',['字典']]
];
const iconKeys={数据看板:'dashboard',大纲:'syllabus',题目:'question',试卷:'paper',考试:'exam',申请:'role',成绩:'dashboard',学生:'student',机构:'org',账号:'account',角色:'role',字典:'dict'};
let collapsed=false;
const openTabs=['数据看板'];
function admin(){
 const nav=navGroups.map(([group,keys])=>{
   const visible=keys.filter(k=>k==='数据看板'||k in data);
   if(!visible.length)return '';
   return '<section><h2>'+group+'</h2>'+visible.map(k=>{
     const name=labels[k]||k;
     return '<button data-act="menu" data-id="'+k+'" title="'+name+'" aria-label="'+name+'" class="'+(menu===k?'active':'')+'">'+NAV_ICONS[iconKeys[k]]+'<span>'+name+'</span></button>';
   }).join('')+'</section>';
 }).join('');
 const tabs=openTabs.map(k=>'<div class="work-tab '+(menu===k?'current':'')+'">'+
   '<button role="tab" aria-selected="'+(menu===k)+'" data-act="menu" data-id="'+k+'">'+(labels[k]||k)+'</button>'+
   (k==='数据看板'?'':'<button data-act="closeTab" data-id="'+k+'" aria-label="关闭'+labels[k]+'">×</button>')+'</div>').join('');
 root.innerHTML='<div class="pc '+(collapsed?'compact':'')+'"><aside><b>'+logo+'<span>MindExam考试平台</span></b><nav aria-label="主导航">'+nav+'</nav></aside><div class="workspace"><header class="work-head"><button data-act="collapse" aria-label="折叠或展开侧边栏" aria-expanded="'+!collapsed+'">☰</button><h1>'+esc(labels[menu]||menu)+'</h1><details><summary>账号</summary>'+btn('退出登录','logout')+'</details></header><div class="work-tabs" role="tablist">'+tabs+'</div><div id="content"></div></div></div>';
 if(menu==='数据看板'){$('#content').innerHTML=dashboard();return}
 if(menu==='字典'){dictionary.render();return}
 renderManagementList();
}
const tableColumns={
  机构:[['机构名称','name'],['状态','state'],['更新时间','updated']],
  学生:[['学生姓名','name'],['手机号','mobile'],['所属机构','org'],['更新时间','updated']],
  账号:[['账号','name'],['状态','state'],['角色','roleName'],['姓名','displayName'],['更新时间','updated']],
  角色:[['角色名称','name'],['状态','state'],['关联账号','accounts'],['更新时间','updated']],
  字典:[['字典类型','name'],['条目数','itemCount'],['状态','state']],
  大纲:[['大纲名称','name'],['状态','state'],['层级','level'],['题量','questions'],['题目覆盖率','coverage'],['更新时间','updated']],
  题目:[['题干','name'],['状态','state'],['题型','type'],['关联大纲','outline'],['分类','category'],['更新时间','updated']],
  试卷:[['试卷名称','name'],['状态','state'],['关联大纲','outlines'],['题数','count'],['总分','total'],['更新时间','updated']],
  考试:[['考试名称','name'],['关联试卷','paper'],['考试时间','period'],['时长','duration'],['总分','total'],['状态','state'],['入场方式','entry']],
  成绩:[['考试名称','examName'],['考生手机号','mobile'],['成绩','score'],['交卷时间','submitted']],
  申请:[['考试名称','examName'],['考生姓名','name'],['手机号','mobile'],['所属机构','org'],['申请状态','status']]
};
function pendingApplications(exam, requests=data.申请||[]){
 if(exam.draft||phase(exam)==='已结束'||exam.entry!=='名单内扫码')return 0;
 return requests.filter(r=>r.exam===exam.id&&r.status==='待核实'&&!exam.roster.includes(r.phone)).length;
}
function cells(row,columns){
 const values={...row,outline:questionLinks(row).map(l=>l.outline).join('、'),category:questionLinks(row).map(l=>l.category).join('、'),accounts:(data.账号||[]).filter(a=>a.roleId===row.id).length,level:row.level||Math.max(1,...(row.items||[]).map(p=>p.split('/').length)),coverage:(row.coverage||0)+'%',
   outlines:[...new Set((row.qs||[]).flatMap(q=>questionLinks(q).map(l=>l.outline)))].join('、')||'—',
   updated:row.updated&&fmt(row.updated),period:row.start&&fmt(row.start)+' 至 '+fmt(row.end),duration:row.end&&Math.round((row.end-row.start)/60)+'分钟',starts:row.start&&fmt(row.start),ends:row.end&&fmt(row.end),submitted:row.finished&&fmt(row.finished),
   mobile:phoneText(row.phone),count:row.qs?.length,itemCount:row.items?.length,
   roleName:data.角色?.find(role=>role.id===row.roleId)?.name,permissions:row.menus?.map(k=>labels[k]||k).join('、'),
   state:row.draft?'草稿':menu==='考试'?phase(row):row.enabled===false?'停用':'启用'};
 const pending=menu==='考试'?pendingApplications(row):0;
 return columns.map(([,key])=>'<td>'+(['state','status'].includes(key)?'<span class="tag '+({启用:'green',停用:'orange',草稿:'gray'}[values[key]]||'blue')+'">'+esc(values[key])+'</span>'+(key==='state'&&pending?'<small class="pending-hint">'+pending+' 条入场申请待处理</small>':''):esc(values[key]??'—'))+'</td>').join('');
}
function questionLinks(q){
 return q.links||(q.outline?[{outline:q.outline,category:q.category}]:[]);
}
function linkRow(link={}){
 const available=(data.大纲||[]).filter(r=>r.enabled&&!r.draft);
 const outline=available.find(r=>r.name===link.outline);
 const options=(values,selected)=>values.map(v=>'<option '+(v===selected?'selected':'')+'>'+esc(v)+'</option>').join('');
 return '<div class="outline-pair"><select required aria-label="关联大纲" name="linkOutline"><option value="">请选择关联大纲</option>'+options(available.map(r=>r.name),link.outline)+'</select><select required name="linkCategory" aria-label="末级分类" '+(outline?'':'disabled')+'><option value="">请选择分类</option>'+options(outline?.items||[],link.category)+'</select>'+btn('删除','dropLink')+'</div>';
}
function optionRow(value='',checked=false,type='单选'){
 return '<div class="option-line"><input aria-label="正确答案" type="'+(type==='多选'?'checkbox':'radio')+'" name="rightChoice" '+(checked?'checked':'')+'><input required aria-label="选项内容" maxlength="100" name="optionText" value="'+esc(value)+'" placeholder="选项内容" '+(type==='判断'?'readonly':'')+'>'+ (type==='判断'?'':btn('移除','removeOption'))+'</div>';
}
function setOptions(type,values,answers){
 const box=$('.option-rows');if(!box)return;
 box.innerHTML=values.map((v,i)=>optionRow(v,answers.includes(i),type)).join('');
 $('[data-act=addOption]').hidden=type==='判断';
}
function confirmChange(title,message,ok){
 const prompt=document.createElement('dialog');
 prompt.className='decision';
 prompt.innerHTML='<form method="dialog"><h2>'+esc(title)+'</h2><p>'+esc(message)+'</p><div><button value="cancel" autofocus>取消</button><button class="primary" value="ok">'+esc(ok)+'</button></div></form>';
 document.body.append(prompt);
 return new Promise(resolve=>{
   prompt.addEventListener('close',()=>{const approved=prompt.returnValue==='ok';prompt.remove();resolve(approved)},{once:true});
   prompt.showModal();
 });
}
function pictureSource(key){return '/api/'+(pc?'pc':'h5')+'/images/'+key}
function pictures(q){
 return (q.images||[]).map(key=>'<button type="button" class="question-image" data-act="previewPicture" data-id="'+esc(key)+'"><img src="'+pictureSource(key)+'" alt="题目配图"></button>').join('');
}
function questionEditor(old){
 const el=$('#content');el.className='outline-ui';
 const row=(label,body)=>'<div class="qe-row"><div class="qe-label">'+label+'：</div><div class="qe-field">'+body+'</div></div>';
 const textArea=(name,label,value)=>'<div class="qe-textarea"><textarea '+(name==='name'?'required':'')+' id="'+name+'" name="'+name+'" maxlength="500" placeholder="请输入'+label+'">'+esc(value)+'</textarea><span class="qe-counter">'+(value||'').length+'/500</span></div>';
 const type=old?.type||'单选';
 const body=row('题目题型','<input type="hidden" id="type" name="type" value="'+type+'"><div class="qe-types">'+['单选','多选','判断'].map(v=>btn(v,'questionType',v,'qe-type '+(v===type?'active':''))).join('')+'</div>')+
 row('关联大纲','<div id="question-links">'+(old&&questionLinks(old).length?questionLinks(old):[{}]).map(linkRow).join('')+'</div>'+btn('+ 添加关联','addLink'))+
 row('题干内容',textArea('name','题干内容',old?.name))+
 row('题目配图','<div class="qe-uploads"></div><input id="question-files" type="file" accept="image/jpeg,image/png" multiple>')+
 row('题目选项','<div class="option-rows"></div>'+btn('+ 添加选项','addOption'))+
 row('题目解析',textArea('analysis','题目解析',old?.analysis))+
 row('状态','<div class="qe-status-labels">'+['启用','停用'].map((v,i)=>'<label><input type="radio" name="enabled" value="'+(1-i)+'" '+(i===Number(old?.enabled===false)?'checked':'')+'>'+v+'</label>').join('')+'</div>');
 el.innerHTML='<section class="panel editor-panel edit-page question-editor"><div class="editor-header">'+btn('返回','backList')+'<span class="editor-title">'+(old?'编辑':'新增')+'题目</span><span class="spacer"></span><button form="question-form" class="btn-publish">确认</button></div><form id="question-form" class="qe-body" data-form="create">'+body+'<p class="err"></p></form></section>';
 const f=$('#question-form');if(old)f.dataset.edit=old.id;
 f.pictures=(old?.images||[]).map(key=>({key,src:pictureSource(key)}));
 function draw(){
   f.querySelector('.qe-uploads').innerHTML=f.pictures.map((img,i)=>'<div class="qe-thumb"><img alt="题目配图" data-index="'+i+'" src="'+img.src+'"><button type="button" class="del" data-remove="'+i+'" aria-label="移除配图">×</button></div>').join('');
 }
 draw();
 f.querySelector('.qe-uploads').onclick=e=>{
   const remove=e.target.closest('[data-remove]');
   if(remove){f.pictures.splice(Number(remove.dataset.remove),1);f.dataset.dirty='true';draw();return}
   if(e.target.matches('img'))previewPicture(f.pictures[Number(e.target.dataset.index)].src);
 };
 f.oninput=e=>{if(e.target.matches('textarea'))e.target.nextElementSibling.textContent=e.target.value.length+'/500'};
 $('#question-files').onchange=async e=>{
   const files=[...e.target.files];e.target.value='';
   if(f.pictures.length+files.length>5||files.some(v=>v.size>5*1024*1024||!['image/jpeg','image/png'].includes(v.type))){notify('最多5张 JPG 或 PNG 图片，每张不超过5MB');return}
   f.inert=true;el.querySelector('.btn-publish').disabled=true;
   try{
     const loaded=await Promise.all(files.map(file=>new Promise((resolve,reject)=>{
       const r=new FileReader();r.readAsDataURL(file);r.onload=()=>resolve({key:r.result,src:r.result});r.onerror=reject;
     })));
     f.pictures.push(...loaded);draw();f.dataset.dirty='true';
   }catch{notify('读取配图失败')}finally{f.inert=false;el.querySelector('.btn-publish').disabled=false}
 };
 setOptions(type,old?.options||(type==='判断'?['正确','错误']:['','']),old?.right||[]);
}
function previewPicture(src){
 const viewer=document.createElement('dialog');
 viewer.className='picture-viewer';const img=new Image();img.alt='题目配图';img.src=src;
 viewer.append(img);document.body.append(viewer);viewer.onclick=()=>viewer.close();
 viewer.onclose=()=>viewer.remove();viewer.showModal();
}
function create(old){
 if(menu==='考试')return openExamEditor(old);
 if(menu==='试卷')return papers.open(old);
 if(menu==='题目')return questionEditor(old);
 if(menu==="大纲")return outline.open(old);
 let b=input(menu==='账号'?'账号':menu+'名称','name');
 if(menu==='学生')b+=input('手机号','phone','tel')+select('所属机构','org',choices((data.机构||[]).map(x=>x.name)));
 if(menu==='试卷')b+=field('选择题目','ids','<div id="paper-selection"></div>'+btn('从题库选题','pickQuestions'))+input('每题分值','points','number',10);
 if(menu==='试卷')b+=select('组卷方式','mode',choices(['手动选题','按题型随机抽题']))+'<details><summary>随机抽题与题型分值</summary>'+select('抽题大纲','outlinePool',[['','全部'],...(data.大纲||[]).filter(o=>!o.draft&&o.enabled!==false).map(o=>[o.name,o.name])])+['单选','多选','判断'].map(t=>input(t+'抽取题数','qty'+t,'number',0)+field(t+'每题分值','val'+t,'<input type="number" name="val'+t+'" placeholder="默认使用每题分值">')).join('')+'</details>';
 if(menu==='账号')b+=input('姓名','displayName','text',old?.displayName)+select('角色','roleId',(data.角色||[]).filter(r=>r.enabled||r.id===old?.roleId).map(r=>[r.id,r.name]));
 if(menu==='角色')b+=Object.keys(labels).filter(k=>!['角色','账号'].includes(k)).map(k=>'<label><input style="width:auto" type="checkbox" name="menus" value="'+k+'">'+labels[k]+'</label>').join('');
 if(menu==='角色')b+=field('数据权限（留空表示全部机构）','orgs',(data.机构||[]).map(o=>'<label><input style="width:auto" type="checkbox" name="orgs" value="'+esc(o.name)+'">'+esc(o.name)+'</label>').join(''));
 if(['试卷','考试','大纲'].includes(menu))b+=select('保存状态','draft',[[0,'已发布'],[1,'草稿']]);
 if(['角色','账号','大纲','试卷','机构','题目','字典'].includes(menu))b+=select('状态','enabled',[[1,'启用'],[0,'停用']]);
 const title=(old?'编辑':'新增')+menu;
 const editor=menu==='试卷';
 if(editor){
   $('#content').className='';
   $('#content').innerHTML='<section class="edit-page"><header>'+btn('返回列表','backList')+'<h2>'+title+'</h2></header>'+form('create',b,'保存')+'</section>';
 }else{
   pop(title,form('create',b,menu==='考试'?'发布考试':'保存'));
 }
 const f=(editor?$('#content'):modal).querySelector('form');
 const groups={考试:{name:'基本信息',entry:'考试规则',switchLimit:'防作弊策略'},题目:{name:'题目信息',options:'选项与答案',outline:'关联大纲与分类'},试卷:{name:'试卷信息',ids:'选择题目',mode:'组卷配置'},大纲:{name:'基本信息',items:'分类结构'},角色:{name:'角色信息',orgs:'数据权限'}};
 for(const [field,title] of Object.entries(groups[menu]||{})){
   const label=f.querySelector('label[for="'+field+'"]');
   if(label)label.insertAdjacentHTML('beforebegin','<h3 class="field-section">'+title+'</h3>');
 }
 if(editor){
   const actions=document.createElement('div');actions.className='edit-actions';
   actions.innerHTML=btn('取消','backList');actions.append(f.querySelector('button.primary'));f.append(actions);
 }
 if(menu==='试卷')showSelection(old?.qs||[]);
 if(old){f.dataset.edit=old.id;for(const el of f.elements){let k=el.name;if(!k)continue;
 if(k==='ids')continue;
 if(k==='menus'||k==='orgs'){el.checked=(old[k]||[]).includes(el.value);continue}if(k==='phone'&&menu==='学生')el.readOnly=true;
 let v=old[k];
 if(k==='right')v=v.map(n=>n+1).join(',');
 if(k==='items'||k==='options')v=(v||[]).join('\n');
 if(k==='points')v=old.qs[0].points;if(k.startsWith('val'))v=old.scores?.[k.slice(3)]||'';
 if(k==='paper')v=data.试卷?.find(p=>p.name===old.paper)?.id;
 if(['enabled','early','shuffleQ','shuffleO','draft'].includes(k))v=Number(Boolean(v));
 if(k==='start'||k==='end')v=new Date((v+28800)*1000).toISOString().slice(0,16);
 if(v!=null)el.value=v;
 }}

 if(['机构','考试','试卷'].includes(menu))f.elements.name.maxLength=30;
 if(menu==='角色'){
   modal.classList.add('role-config');
   const columns=document.createElement('div');columns.className='role-columns';
   for(const [key,title] of [['menus','权限配置'],['orgs','数据权限']]){
     const group=document.createElement('fieldset'),legend=document.createElement('legend');
     legend.textContent=title;group.append(legend);
     const inputs=[...f.querySelectorAll('input[name="'+key+'"]')];
     const all=document.createElement('label');all.innerHTML='<input type="checkbox">全选';
     const toggle=all.firstElementChild;
     function sync(){toggle.checked=inputs.length>0&&inputs.every(i=>i.checked);toggle.indeterminate=!toggle.checked&&inputs.some(i=>i.checked)}
     toggle.disabled=!inputs.length;toggle.onchange=()=>{for(const item of inputs)item.checked=toggle.checked;sync()};
     group.append(all);
     for(const item of inputs){group.append(item.closest('label'));item.onchange=sync}
     sync();columns.append(group);
   }
   f.querySelector('label[for=orgs]')?.remove();
   f.querySelector('label[for=enabled]').before(columns);
 }


}
function phase(e){let n=Date.now()/1000;return n<e.start?'未开始':n>=e.end?'已结束':'进行中'}
function mobile(){
 const foot=`<nav class="tabbar">
          <button class="${screen==='home'?'on':''}" data-act="home">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5.5 9.5V20h13V9.5"/></svg>
            首页
          </button>
          <button class="${screen==='me'?'on':''}" data-act="me">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="3.6"/><path d="M4.5 20c1.2-3.6 4-5.4 7.5-5.4s6.3 1.8 7.5 5.4"/></svg>
            我的
          </button>
        </nav>`;
 let html='';
 if(screen==='home'){

 const empty={'进行中':['暂无进行中的考试','进行中的考试可在这里进入'],'未开始':['暂未安排考试','有新的考试安排时会第一时间通知您'],'已结束':['暂无已结束的考试','完成考试后可在这里查看成绩']};
 const requests=data.exams.filter(e=>phase(e)!=='已结束'&&['待核实','已拒绝'].includes(e.status)).map(e=>btn(e.name+' · '+e.status,'detail',e.id,'oreq-row')).join('');
 const cards=data.exams.filter(e=>phase(e)===tab).map(e=>{
   const label=e.finished?(phase(e)==='已结束'||e.publish==='立即公布'?'查看成绩':'已交卷'):e.attempt?'继续答题':e.status==='待核实'?'等待核实':phase(e)==='进行中'?(e.status==='已准入'?'进入考试':'扫码入场'):'查看详情';
   return `<button class="ecard" data-act="detail" data-id="${e.id}" aria-label="考试详情"><span class="ec-top"><span class="pill">${phase(e)}</span><span class="ec-q">${e.count} 题 · ${e.total} 分</span></span><strong class="ec-name">${esc(e.name)}</strong><span class="ec-meta">${fmt(e.start)} 至 ${fmt(e.end)} · 时长 ${e.duration} 分钟</span><span class="ec-foot"><span class="ec-pass">${esc(e.scope)}</span><span class="ec-link">${label} ›</span></span></button>`;
 }).join('')||`<div class="empty"><img src="/list-empty.png" alt=""><p>${empty[tab][0]}</p><small>${empty[tab][1]}</small></div>`;
 html=`<div class="home-head">
          <div>
            <h2 class="hh-name" id="hh-name">${esc(data.name||"未完善")}</h2>
            <p class="hh-org" id="hh-org">${esc(data.org)}</p>
          </div>
          <div class="hh-tools">
            <button class="scan-btn" data-act="scan" aria-label="扫码入场">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 8V5.5A2.5 2.5 0 0 1 5.5 3H8"/><path d="M16 3h2.5A2.5 2.5 0 0 1 21 5.5V8"/><path d="M21 16v2.5a2.5 2.5 0 0 1-2.5 2.5H16"/><path d="M8 21H5.5A2.5 2.5 0 0 1 3 18.5V16"/><path d="M3 12h18"/></svg>
            </button>
          </div>
        </div>
        <div class="stats">
          <div class="stat"><b id="st-ready">${data.exams.filter(e=>phase(e)==="未开始").length}</b><span>未开始</span></div>
          <div class="stat"><b id="st-doing">${data.exams.filter(e=>phase(e)==="进行中").length}</b><span>进行中</span></div>
          <div class="stat"><b id="st-done">${data.exams.filter(e=>phase(e)==="已结束").length}</b><span>已结束</span></div>
        </div>
        <div class="oreq-strip ${requests?'show':''}">${requests}</div>
        <div class="seg" id="home-seg">
          <button class="${tab==="进行中"?"on":""}" data-act="tab" data-id="进行中">进行中</button>
          <button class="${tab==="未开始"?"on":""}" data-act="tab" data-id="未开始">未开始</button>
          <button class="${tab==="已结束"?"on":""}" data-act="tab" data-id="已结束">已结束</button>
        </div>
        <div class="scroll list" id="exam-list">${cards}</div>
        `+foot;
 }else if(screen==="me"){html=`<div class="me-head">
          <div class="me-avatar" id="me-avatar">${esc(data.name?.[0]||"?")}</div>
          <div>
            <h2 id="me-name">${esc(data.name||"未完善")}</h2>
            <p id="me-org">${esc(data.org)}</p>
          </div>
        </div>
        <div class="scroll me-body">
          <div class="me-list">
            <button class="me-row" data-act="profile" aria-label="编辑个人信息">
              <svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="3.6"/><path d="M4.5 20c1.2-3.6 4-5.4 7.5-5.4s6.3 1.8 7.5 5.4"/></svg>
              <span class="t">基本信息</span>
              <em id="me-profile-brief">${esc([data.name,data.org].filter(Boolean).join(" · ")||"未完善")}</em>
              <svg class="arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M9 5l7 7-7 7"/></svg>
            </button>
            <div class="me-row">
              <svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="6.5" y="2.5" width="11" height="19" rx="2.6"/><path d="M11 18.5h2"/></svg>
              <span class="t">手机号</span>
              <em id="me-phone">${esc(data.phone.replace(/^(...)(....)(.*)$/,'$1****$3'))}</em>
            </div>
          </div>
          <button class="logout" data-act="logout">退出登录</button>
          <p class="ver">MindExam 考生端 v1.0.0</p>
        </div>
        `+foot}
 else if(screen==='detail'){const e=activeExam;
 html=`        <header class="sub-head" style="background:transparent;border-bottom:0;position:absolute;top:0;left:0;right:0;z-index:6">
          <button class="icon-btn" data-act="home" aria-label="返回首页" style="color:#fff">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>
          </button>
          <span class="spacer"></span>
        </header>
        <div class="detail-hero">
          <span class="tag" id="d-tag">${phase(e)}</span>
          <h2 id="d-name">${esc(e.name)}</h2>
          <p id="d-paper">试卷：${esc(e.paper)}</p>
        </div>
        <div class="scroll detail-body" id="detail-body">
        <div class="info-grid"><div><b>${e.count}</b><span>题量</span></div><div><b>${e.total}</b><span>总分</span></div><div><b>${e.duration}</b><span>时长(分)</span></div></div>
        <div class="blk"><div class="blk-title">考试时间</div>${[['考试时间',fmt(e.start)+' 至 '+fmt(e.end)],['答题时长',e.duration+' 分钟'],['考生范围',e.scope],['考试说明',e.desc]].filter(v=>v[1]).map(([k,v])=>'<div class="kv"><span>'+k+'</span><b>'+esc(v)+'</b></div>').join('')}</div>
        <div class="blk"><div class="blk-title">考生须知</div><ul class="notice"><li>${e.status==='已准入'?'本场考试已通过入场核实，开考后可直接进入答题。':'入场方式为「'+esc(e.entry)+'」，请扫描考场码进入考试。'}</li><li>允许迟到 ${e.late??15} 分钟，考试结束时${e.autoSubmit===false?'请手动交卷':'系统自动收卷'}。</li><li>${e.switchLimit?'切屏达到 '+e.switchLimit+' 次将'+esc(e.switchRule)+'。':'退出答题后计时仍会继续。'}</li><li>多选题需全部选对才得分。</li><li>成绩公布方式为${esc(e.publish)}。</li></ul></div></div>
        <div class="cta-bar" id="detail-cta">${detailAction(e)}</div>
`}
 else if(screen==='supply'){html=btn('返回首页','cancelEntry')+'<h1>补充个人信息</h1><article><h2>个人信息</h2><p>姓名与所属机构用于入场核验。</p>'+profileForm()+'</article>'}
 else if(screen==='scanResult'){
 const invalid=scanMessage==='考场码无效';
 html='<article class="scan-result"><h1>'+esc(invalid?'无法识别':scanMessage)+'</h1>'+(invalid?'<p>二维码无效或已过期。请对准考场张贴的考场码重新扫码，或联系监考老师。</p>'+btn('重新扫码','scan','','primary'):'')+(activeExam?'<h2>'+esc(activeExam.name)+'</h2><p>'+esc(activeExam.entry)+'</p>'+btn('进入考试详情','detail',activeExam.id,'primary'):'')+'</article>'+btn('返回首页','home');
 }
 else html=paper();
 root.innerHTML='<section class="mobile '+screen+'"><div class="mast">MindExam考试平台</div>'+html+'</section>'
}
function detailAction(exam){
 if(exam.finished){
   if(exam.publish==='结束后公布'&&phase(exam)!=='已结束')return '<button disabled>考试结束后可查看成绩</button>';
   return btn('查看成绩','attempt','','primary');
 }
 if(exam.attempt)return btn('继续答题','attempt','','primary');
 if(phase(exam)==='已结束')return '<button disabled>考试已结束</button>';
 if(['待核实','已拒绝','已失效'].includes(exam.status))return '<button disabled>'+esc(exam.status==='待核实'?'入场申请待核实':exam.status)+'</button>';
 if(exam.status==='已准入'){
   if(phase(exam)==='未开始')return '<button disabled>考试尚未开始</button>';
   return btn('开始答题','attempt','','primary');
 }
 return btn('扫码入场','scan');
}
function paper(){
 if(test.awaitSubmit)return '<article><h1>答题时间已到</h1><p>请提交已保存的答案。</p></article>'+btn('确认交卷','submit','','primary');
 if(test.finished){
   if(screen==='analysis')return answerReview();
   if(test.score==null)return '<article><h1>已交卷</h1><p>成绩将于考试结束后公布</p></article>'+btn('返回首页','home');
   return `        <div class="res-hero">
          <div class="res-ring">
            <svg viewBox="0 0 120 120">
              <circle class="ring-bg" cx="60" cy="60" r="54"/>
              <circle class="ring-fg" id="ring-fg" style="stroke-dashoffset:${339.3*(1-test.score/Math.max(1,activeExam.total))}" cx="60" cy="60" r="54"/>
            </svg>
            <div class="res-num"><b id="res-score">${test.score} </b><i>分</i></div>
          </div>
          <h2 id="res-title">${esc(activeExam.name)}</h2>
        </div>
        <div class="scroll res-body" id="res-body">${scoreSummary()}</div>
        <div class="cta-bar" id="res-cta">${btn("查看答题详情","analysis","","primary")}${btn("返回首页","home")}</div>
`;
 }
 const q=test.qs[idx],picks=test.answers[q.id]||[],last=idx===test.qs.length-1;
 const answered=test.qs.filter(x=>test.answers[x.id]?.length).length;
 const marked=test.flags.includes(q.id);
 const options=q.options.map((o,i)=>`<button class="opt ${q.type==='多选'?'multi':''} ${picks.includes(i)?'sel':''}" aria-pressed="${picks.includes(i)}" data-act="pick" data-id="${i}"><span class="opt-key">${String.fromCharCode(65+i)}</span><span class="opt-text">${esc(o)}</span></button>`).join('');
 const body=`<div class="q-head"><span class="q-type">${esc(q.type)}</span><span class="q-idx">第 ${idx+1} / ${test.qs.length} 题</span></div><h3 class="q-stem">${esc(q.name)}</h3>${pictures(q)}<div class="opts">${options}</div><div class="q-tools">${btn(marked?'已标记':'标记本题','flag','',marked?'mark-btn on':'mark-btn')}<span class="q-score">本题 ${q.points} 分</span></div>`;
 return `        <header class="exam-head">
          <button class="icon-btn" data-act="quit" aria-label="退出">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>
          </button>
          <div class="timer-pill" id="exam-timer">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 1.5M9 2h6"/></svg>
            <b id="timer">${remainingTime()}</b>
          </div>
          <button class="text-btn" data-act="confirm">交卷</button>
        </header>
        <div class="progress-track"><i style="width:${answered/test.qs.length*100}%"></i></div>
        <div class="scroll q-scroll" id="q-area">${body}</div>
        <footer class="exam-foot">
          <button class="foot-btn" data-act="jump" data-id="${idx-1}" ${idx===0?"disabled":""}>上一题</button>
          <button class="foot-btn mid" data-act="sheet" aria-label="答题卡">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="3.5" y="3.5" width="17" height="17" rx="4"/><path d="M8 9h8M8 13h8M8 17h4"/></svg>
            答题卡 <b id="sheet-count">${answered}/${test.qs.length}</b>
          </button>
          <button class="foot-btn primary" data-act="${last?"confirm":"jump"}" data-id="${idx+1}">${last?"交卷":"下一题"}</button>
        </footer>
`;

}
function answerReview(){
 return btn('返回成绩','result')+'<h1>答题详情</h1>'+reviewQuestions(test);
}
function reviewQuestions(attempt){
 const questions=attempt.qs.map((q,i)=>{
   const mine=attempt.answers[q.id]||[],correct=JSON.stringify(mine)===JSON.stringify(q.right);
   return '<article><span class="pill">'+(correct?'答对':'答错')+'</span><h2>'+(i+1)+'. '+esc(q.name)+'</h2>'+pictures(q)+q.options.map((option,n)=>
     '<p class="review-option '+(q.right.includes(n)?'correct':mine.includes(n)?'incorrect':'')+'">'+String.fromCharCode(65+n)+'. '+esc(option)+(q.right.includes(n)?' · 正确答案':'')+(mine.includes(n)?' · 我的选择':'')+'</p>').join('')+
     (q.analysis?'<h3>答案解析</h3><p>'+esc(q.analysis)+'</p>':'')+'</article>';
 });
 return questions.join('');
}
function profileForm(){
 if(!data.orgs.length)return '<p class="muted">暂无可选机构，请联系管理员添加机构后再完善信息。</p>'+btn('返回首页','cancelEntry');
 return form('profile',input('姓名','name','text',data.name)+select('所属机构','org',choices(data.orgs))+field('登录手机号','profile-phone','<input id="profile-phone" readonly value="'+esc(data.phone)+'">'),'保存');
}
function profile(){pop('个人信息',profileForm());if(data.org)$('#org').value=data.org}
let scanMessage='';
function entryToken(value){
 const text=value.trim();
 return text.includes('?')?new URL(text,location.origin).searchParams.get('code'):text;
}
async function enter(){
 try{
   const r=await api('enter',{code});
   if(r.profileRequired){modal.close();screen='supply';mobile();return}
   data=await api('home');activeExam=data.exams.find(e=>e.id===r.id);
   scanMessage=activeExam.status==='已准入'?'核验通过':activeExam.status;
 }catch(error){activeExam=null;scanMessage=error.message}
 code='';history.replaceState(null,'','/h5');modal.close();screen='scanResult';mobile();
}
function properties(entries){
 return '<dl class="properties">'+entries.filter(([,v])=>v!==undefined&&v!==null&&v!=='').map(([k,v])=>'<div><dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd></div>').join('')+'</dl>';
}
function showSelection(qs){
 $('#paper-selection').innerHTML=qs.length?qs.map((q,i)=>'<div class="selected-question"><input type="hidden" name="ids" value="'+q.id+'"><span>'+(i+1)+'. '+esc(q.name)+'</span><small>'+esc(q.type)+'</small></div>').join(''):'<p class="muted">尚未选择题目</p>';
}
function questionPreview(q,i){
 return '<section><h3>'+(i+1)+'. '+esc(q.name)+'</h3><small>'+esc(q.type)+(q.points?' · '+q.points+' 分':'')+'</small>'+
 pictures(q)+(q.options||[]).map((o,n)=>'<p>'+String.fromCharCode(65+n)+'. '+esc(o)+(q.right?.includes(n)?'<b class="answer-key"> ✓ 正确答案</b>':'')+'</p>').join('')+
 (q.analysis?'<p class="answer-key">解析：'+esc(q.analysis)+'</p>':'')+'</section>';
}
function canShowResults(exam){
 return !exam.draft&&(phase(exam)==='已结束'||(phase(exam)==='进行中'&&exam.publish==='立即公布'));
}
function recordDetail(r){
 let html='';
 if(menu==='考试'){
   return examDetail(r);
 }else if(menu==='试卷'||menu==='题目'){
   html='<h3>'+esc(r.name)+'</h3><div class="paper-preview">'+(r.qs||[r]).map(questionPreview).join('')+'</div>'+btn('隐藏答案','previewAnswers');
 }else{
   const role=data.角色?.find(x=>x.id===r.roleId);
   html=properties([['名称',r.name],['状态',r.draft?'草稿':r.enabled===false?'停用':'启用'],['手机号',phoneText(r.phone)],['所属机构',r.org],['分配角色',role?.name],['数据权限',r.orgs?.join('、')],['菜单权限',r.menus?.map(k=>labels[k]||k).join('、')]])+
    (r.items?.length?'<h3>'+ (menu==='大纲'?'分类结构':'字典项')+'</h3><ul>'+r.items.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':'');
 }
 pop(menu==='试卷'?'试卷预览':menu+'详情',html);modal.classList.add('wide-dialog');
}
const templateFields={题目:['题型','题干','选项一','选项二','选项三','正确答案','关联大纲','分类路径','答案解析'],大纲:['大纲名称','一级分类','二级分类','三级分类','四级分类','五级分类'],学生:['姓名','手机号','所属机构'],机构:['机构名称','状态']};
async function action(a,id){
 if(['menu','closeTab','logout'].includes(a)&&$('.edit-page [data-dirty]')&&!await confirmChange('离开编辑页','当前修改尚未保存。','放弃修改'))return;
 switch(a){
 case 'close':modal.close();break;
 case 'previewPicture':previewPicture(pictureSource(id));break;
 case 'questionType':{
   if($('#type').value===id||!await confirmChange('切换题型','切换题型将清空已设置的选项答案，请确认是否切换','确认'))break;
   $('#type').value=id;document.querySelectorAll('.qe-type').forEach(b=>b.classList.toggle('active',b.dataset.id===id));
   setOptions(id,id==='判断'?['正确','错误']:['',''],[]);$('#question-form').dataset.dirty='true';break;
 }
 case 'addLink':$('#question-links').insertAdjacentHTML('beforeend',linkRow());break;
 case 'addOption':{const rows=$('.option-rows');if(rows.childElementCount>=10){notify('最多 10 个选项');break}rows.insertAdjacentHTML('beforeend',optionRow('',false,$('#type').value));rows.lastElementChild.querySelector('[name=optionText]').focus();break}

 case 'otp': await api('otp',{phone:$('#phone').value});otpUntil=Date.now()+60000;notify('本地验证请使用 123456');break;
 case 'logout':pop('退出登录','<p>确认退出当前账号？</p>'+btn('取消','close')+btn('确认退出','logoutNow','','primary'));break;
 case 'logoutNow':await api('logout');location.assign(pc?'/pc':'/h5');break;
 case 'phoneToggle':plainPhone=!plainPhone;admin();break;
 case 'outlineTemplate':outline.template();break;
 case 'outlineImport':outline.importFile();break;
 case 'template':if(['学生','机构','题目'].includes(menu)){questionTemplate(menu);break}pop('下载模板','<h3>'+menu+'导入模板.xlsx</h3><div class="template-fields">'+templateFields[menu].map(h=>'<span>'+h+'</span>').join('')+'</div>'+btn('下载 Excel 模板','downloadTemplate','','primary'));break;
 case 'downloadTemplate':{const r=await api('template',{kind:menu});let link=document.createElement('a');link.download=menu+'导入模板.xlsx';link.href='data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,'+r.file;link.click();break}
 case 'import':if(['学生','机构','题目'].includes(menu)){questionImport(menu);break}pop('批量导入'+menu,form('import',field('选择已填写的模板','file','<input id="file" name="file" type="file" accept=".xlsx" required>'),'确认导入'));break;
 case 'passwordToggle':{const input=$('#password'),show=input.type==='password';input.type=show?'text':'password';const toggle=$('[data-act=passwordToggle]');toggle.setAttribute('aria-label',show?'隐藏密码':'显示密码');toggle.setAttribute('aria-pressed',show);break}
 case 'resetQuery':listQueries.delete(menu);managementPager().page=1;admin();break;

 case 'collapse':collapsed=!collapsed;$('.pc').classList.toggle('compact',collapsed);$('[data-act=collapse]').setAttribute('aria-expanded',!collapsed);break;
 case 'closeTab':{const pos=openTabs.indexOf(id);if(pos<1)break;openTabs.splice(pos,1);if(menu===id){menu=openTabs[pos-1];await refresh()}else admin();break}
 case 'menu':{
   const previous=menu;menu=id;if(!openTabs.includes(id))openTabs.push(id);
   $('#content').replaceChildren();
   try{await refresh()}catch(error){menu=previous;admin();throw error}
   break;
 }
 case 'backList':if($('#content [data-dirty]'))pop('离开编辑页','<p>当前修改尚未保存。</p>'+btn('继续编辑','close')+btn('放弃修改','discard','','primary'));else admin();break;
 case 'discard':modal.close();admin();break;
 case 'create':create();break;
 case 'edit':create(data[menu].find(r=>r.id==id));break;
 case 'resetAccount':if(await confirmChange('重置密码','确认将该账号密码恢复为 12345678 并结束其登录会话？','确认')){await api('resetPassword',{kind:'账号',id:+id});notify('密码已重置')}break;
 case 'remove':if(menu==='大纲'){pop('删除大纲','<p>请确认是否删除当前大纲，删除后不可恢复</p>'+btn('取消','close')+btn('确认','delete',id,'primary'));break}pop('删除'+menu,'<p>确认删除「'+esc(data[menu].find(r=>r.id==id).name)+'」？</p>'+btn('确认删除','delete',id,'primary'));break;
 case 'delete':try{await api('delete',{kind:menu,id:+id})}finally{modal.close()}await refresh();notify('删除成功');break;
 case 'pickQuestions':{
 const ids=new Set(new FormData($('.edit-page form')).getAll('ids'));
 const rows=(data.题目||[]).filter(q=>q.enabled!==false).map(q=>'<label class="bank-item"><input type="checkbox" value="'+q.id+'" '+(ids.has(String(q.id))?'checked':'')+'>'+esc(q.name)+' <small>'+esc(q.type)+'</small></label>');
 pop('从题库选题','<input id="bank-search" placeholder="搜索题干" aria-label="搜索题干"><div class="bank-list">'+(rows.join('')||'暂无启用题目')+'</div>'+btn('取消','close')+btn('确认选择','applyQuestions','','primary'));modal.classList.add('bank-drawer');break
 }
 case 'applyQuestions':{
 const ids=new Set(Array.from(modal.querySelectorAll(':checked'),el=>Number(el.value)));
 showSelection((data.题目||[]).filter(q=>ids.has(q.id)));$('.edit-page form').dataset.dirty='true';modal.close();break
 }
 case 'endExam':
   if(await confirmChange('结束考试','结束后考生将无法继续作答，已交卷成绩保留。','确认结束')){
     await api('endExam',{exam:Number(id)});modal.close();await refresh();notify('考试已结束');
   }
   break;
 case 'examScores':await showScores(Number(id));break;
 case 'examEntries':await showEntries(Number(id));break;
 case 'submission':await showSubmission(id);break;
 case 'view':recordDetail(data[menu].find(x=>x.id==id));break;
 case 'previewAnswers':{const preview=$('.paper-preview');preview.classList.toggle('hide-answers');modal.querySelector('[data-act=previewAnswers]').textContent=preview.classList.contains('hide-answers')?'显示答案':'隐藏答案';break}
 case 'qr':{
 await examQr(Number(id));break}
 case 'camera':await camera();break;
 case 'reject':pop('拒绝入场','<p>拒绝后考生将看到本场考试的审核结果。</p>'+btn('取消','close')+btn('确认拒绝','rejectNow',id,'primary'));break;
 case 'approve':case 'rejectNow':{let [exam,phone]=id.split('-');await api('review',{exam:+exam,phone,status:a==='approve'?'已准入':'已拒绝'});await showEntries(Number(exam));break}
 case 'tab':tab=id;await refresh();break;
 case 'me':case 'home':screen=a;await refresh();break;
 case 'profile':profile();break;
 case 'cancelEntry':modal.close();code='';history.replaceState(null,'','/h5');screen='home';await refresh();break;
 case 'analysis':screen='analysis';mobile();break;
 case 'result':screen='exam';mobile();break;
 case 'scan':pop('扫一扫','<div class="scan-frame"><video muted playsinline hidden></video><span>将考场码放入框内</span></div><p class="err" role="status"></p>'+btn('打开摄像头','camera'));modal.classList.add('scan-screen');break;
 case 'detail':activeExam=data.exams.find(e=>e.id==id);screen='detail';mobile();break;
 case 'attempt': test=await api('attempt',{exam:activeExam.id});idx=0;modal.close();screen='exam';mobile();break;
 case 'quit':pop('退出答题','<p>退出后本次答题进度将保留，计时仍会继续。</p>'+btn('确认退出','leave'));break;
 case 'leave':modal.close();screen='detail';data=await api('home');activeExam=data.exams.find(e=>e.id===activeExam.id);mobile();break;
 case 'flag':{const q=test.qs[idx];test=await api('flag',{exam:activeExam.id,qid:q.id,marked:!test.flags.includes(q.id)});mobile();break}
 case 'sheet':{
 const cells=test.qs.map((q,i)=>{
   const answered=Boolean(test.answers[q.id]?.length),marked=test.flags.includes(q.id);
   return btn((i+1)+(marked?' ⚑':''),'jump',i,'sheet-cell '+(answered?'answered ':'')+(idx===i?'current':''));
 });
 pop('答题卡','<p class="sheet-key">蓝底 已答 · 白底 未答 · 描边 当前 · ⚑ 已标记</p><div class="sheet-grid">'+cells.join('')+'</div>');
 modal.classList.add('answer-sheet');break
 }
 case 'jump':idx=+id;modal.close();mobile();break;
 case 'pick':{let q=test.qs[idx],i=+id,p=test.answers[q.id]||[];test=await api('answer',{exam:activeExam.id,qid:q.id,picks:q.type==='多选'?(p.includes(i)?p.filter(x=>x!==i):[...p,i]):[i]});mobile();break}
 case 'confirm':if(!test.early){notify('本场考试不允许提前交卷');break}const left=test.qs.filter(q=>!test.answers[q.id]?.length).length;pop('确认交卷','<p>'+(left?'还有 '+left+' 题未作答。':'已全部作答。')+'提交后无法修改答案。</p>'+btn('继续答题','close')+btn('确认交卷','submit','','primary'));break;
 case 'submit':test=await api('submit',{exam:activeExam.id});modal.close();mobile();break
 }}
async function submit(f){
 const fd=new FormData(f),d=Object.fromEntries(fd);
 switch(f.dataset.form){
 case 'dictType':case 'dictItem':await dictionary.save(f,d);break;
 case 'filter':listQueries.set(menu,{...d,keyword:d.keyword.trim()});managementPager().page=1;renderManagementList();break;
 case 'import':{const file=fd.get('file');if(file.size>350000)throw Error('请选择小于 350 KB 的模板');const encoded=await new Promise((resolve,reject)=>{let r=new FileReader();r.onload=()=>resolve(r.result.split(',')[1]);r.onerror=reject;r.readAsDataURL(file)});let result=await api('import',{kind:menu,file:encoded});modal.close();await refresh();notify('已导入 '+result.count+' 行');break}
 case 'login':await api('login',d);await refresh();if(!pc)await continueCandidateSession();break;
 case 'profile':await api('profile',d);modal.close();await refresh();if(code)await enter();else notify('个人信息已保存');break;
 case 'create':
 if(menu==='考试'&&d.draft==='0'&&!await confirmChange('发布考试','发布后考生将按当前安排参加考试。','确认发布'))break;
 if(menu==='试卷'){
 d.ids=fd.getAll('ids').map(Number);d.scores={};d.outline=d.outlinePool;
 for(const t of ['单选','多选','判断']){d.scores[t]=d['val'+t];if(d.mode==='按题型随机抽题'){d.draw??={};d.draw[t]=Number(d['qty'+t])}}
 }
 if(menu==='题目'){
 d.images=f.pictures.map(img=>img.key);
 d.links=Array.from(f.querySelectorAll('.outline-pair'),pair=>({outline:pair.querySelector('[name=linkOutline]').value,category:pair.querySelector('[name=linkCategory]').value}));
 d.options=fd.getAll('optionText').map(v=>v.trim());
 d.right=Array.from(f.querySelectorAll('[name=rightChoice]')).flatMap((el,i)=>el.checked?[i]:[]);
 }
 if(menu==='角色'){d.menus=fd.getAll('menus');d.orgs=fd.getAll('orgs')}
 for(const k of ['enabled','early','shuffleQ','shuffleO','draft'])if(k in d)d[k]=d[k]==='1';
 if('items' in d)d.items=d.items.split('\n');
 await api(f.dataset.edit?'update':'create',{...d,kind:menu,id:Number(f.dataset.edit)||null});
 if(menu==='机构'&&f.dataset.edit){
   const previous=data.机构.find(org=>org.id===Number(f.dataset.edit));
   const filter=listQueries.get('学生');
   if(filter?.org===previous?.name)filter.org=d.name.trim();
 }
 modal.close();await refresh();break
 }}
async function run(fn,f){if(busy)return;busy=true;try{await fn()}catch(e){if(f&&f.isConnected)f.querySelector('.err').textContent=e.message;else if(modal.open){let err=modal.querySelector('.err');if(err)err.textContent=e.message;else notify(e.message)}else notify(e.message)}finally{busy=false}}
document.addEventListener('click',e=>{const b=e.target.closest('[data-act]');if(b?.dataset.act==='dropLink'){b.closest('.outline-pair').remove();return}if(b?.dataset.act==='removeOption'){
  if($('.option-rows').childElementCount<=2){notify('至少保留两个选项');return}
  b.closest('form').dataset.dirty='true';b.closest('.option-line').remove();return
 }if(b?.dataset.act==='close')modal.close();else if(b)run(()=>action(b.dataset.act,b.dataset.id))});
document.addEventListener('submit',e=>{if(e.target.method==='dialog')return;e.preventDefault();run(()=>submit(e.target),e.target)});

function remainingTime(){
 const seconds=Math.max(0,test.deadline-Math.floor(Date.now()/1000));
 return String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0');
}
setInterval(()=>{let b=$('[data-act=otp]');if(b){let s=Math.ceil((otpUntil-Date.now())/1000);b.disabled=s>0;b.textContent=s>0?s+'s 后重发':'发送验证码'}let t=$('#timer');if(t){let s=Math.max(0,test.deadline-Math.floor(Date.now()/1000));t.classList.toggle('urgent',s<=300);t.textContent=remainingTime();if(!s)run(()=>action('attempt'))}},500);
(async()=>{
 if(!pc){
   document.body.classList.add('candidate');
   root.innerHTML='<section class="splash">'+logo+'<h1>MindExam</h1><p>考试平台 · 考生端</p><progress aria-label="正在加载"></progress></section>';
   const [session]=await Promise.allSettled([api('home'),new Promise(resolve=>setTimeout(resolve,1500))]);
   if(session.status==='rejected'){login();return}
   data=session.value;mobile();await run(continueCandidateSession);return
 }
 try{await refresh()}catch{login()}
})();

async function camera(){
 if(!('BarcodeDetector' in window))throw Error('当前浏览器不支持扫码识别，请使用手机系统相机扫描考场二维码');
 const detector=new BarcodeDetector({formats:['qr_code']}),v=modal.querySelector('video');
 if(!navigator.mediaDevices?.getUserMedia)throw Error('当前页面无法使用摄像头，请使用手机系统相机扫描考场二维码');
 let stream;
 try{stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'}})}
 catch{throw Error('摄像头未开启，请允许相机权限后重试，或使用手机系统相机扫描考场二维码')}
 if(!modal.open||!v.isConnected){stream.getTracks().forEach(track=>track.stop());return}
 modal.querySelector('.err').textContent='';
 function stop(){stream.getTracks().forEach(track=>track.stop())}
 modal.addEventListener('close',stop,{once:true});v.hidden=false;v.style.width='100%';v.srcObject=stream;
 try{await v.play();while(modal.open&&v.isConnected){const [hit]=await detector.detect(v);if(hit){code=entryToken(hit.rawValue);await enter();break}await new Promise(r=>setTimeout(r,200))}}finally{stop()}
}

document.addEventListener('visibilitychange',()=>{
 if(!document.hidden&&screen==='exam'&&!test.finished&&test.switchLimit)run(async()=>{
 test=await api('switch',{exam:activeExam.id});mobile();notify(test.finished?'切屏达到上限，已自动交卷':'切屏行为已记录，请专注答题')
 })
});

document.addEventListener('change',e=>{
 if(e.target.id==='type'&&$('.option-rows')){
 const values=Array.from(document.querySelectorAll('[name=optionText]'),el=>el.value);
 const type=e.target.value;
 setOptions(type,type==='判断'?['正确','错误']:values,[]);
 }
 if(e.target.name==='linkOutline'){
   const items=(data.大纲||[]).find(o=>o.name===e.target.value)?.items||[];
   const select=e.target.closest('.outline-pair').querySelector('[name=linkCategory]');
   select.disabled=!e.target.value;select.replaceChildren(new Option('请选择分类',''),...items.map(v=>new Option(v,v)));
 }
});

function scoreSummary(){
 let correct=0;const types={};
 for(const q of test.qs){
   const matched=JSON.stringify(test.answers[q.id]||[])===JSON.stringify(q.right);
   const row=types[q.type]??={score:0,total:0};
   row.total+=q.points;
   if(matched){correct++;row.score+=q.points}
 }
 const stats=[['正确题数',correct+'/'+test.qs.length],['正确率',Math.round(100*correct/test.qs.length)+'%'],['用时',Math.floor(test.used/60)+'分'+test.used%60+'秒']];
 return '<div class="counts">'+stats.map(([name,value])=>'<div><b>'+value+'</b><small>'+name+'</small></div>').join('')+'</div><section class="type-scores"><h3>题型得分</h3>'+Object.entries(types).map(([type,row])=>'<div><span>'+esc(type)+'</span><b>'+row.score+' / '+row.total+'</b></div><progress max="'+row.total+'" value="'+row.score+'"></progress>').join('')+'</section>';

}

  function dashboard() {
    const states={'未开始':'ready','进行中':'doing','已结束':'done'};
    const exams=(data.考试||[]).map(e=>({...e,status:e.draft?'draft':states[phase(e)]}));
    const status=r=>r.draft?'draft':r.enabled===false?'off':'on';
    const pool=k=>(data[k]||[]).map(r=>({...r,status:status(r)}));
    const orgs=pool('机构'),students=pool('学生'),papers=pool('试卷'),outlines=pool('大纲');
    const questions=pool('题目').map(q=>({...q,refExam:exams.some(e=>e.qs.some(x=>x.id===q.id))}));
    const empty='<div class="empty-state">'+EMPTY_SVG+'<div class="empty-text">暂无数据</div></div>';
    var doingN = exams.filter(function (e) { return e.status === 'doing'; }).length;
    var doneN = exams.filter(function (e) { return e.status === 'done'; }).length;
    const pendingN=exams.reduce((sum,e)=>sum+pendingApplications(e),0);

    // 机构学生分布：机构管理中的机构 + 学生档案实际所属机构（并集），逐个统计学生数
    var orgStatus = {};
    orgs.forEach(function (o) { orgStatus[o.name] = o.status === 'on'; });
    students.forEach(function (s) {
      if (s.org && orgStatus[s.org] === undefined) orgStatus[s.org] = true;
    });
    var orgCounts = Object.keys(orgStatus).map(function (name) {
      return { name: name, on: orgStatus[name], n: students.filter(function (s) { return s.org === name; }).length };
    }).sort(function (a, b) { return b.n - a.n; });

    // 题库统计：题目总数 / 题型分布 / 启停 / 被考试引用
    var qOn = questions.filter(function (q) { return q.status === 'on'; }).length;
    var qRef = questions.filter(function (q) { return q.refExam; }).length;
    var typeCounts = ['单选','多选','判断'].map(function (t) {
      return { type: t, n: questions.filter(function (q) { return q.type === t; }).length };
    });
    var syMax = Math.max.apply(null, outlines.map(function (s) { return s.questions || 0; }).concat([1]));

    var statHtml =
      '<div class="stat-card"><div class="label">考试总数</div><div class="num">' + exams.length + '</div>' +
        '<div class="sub">进行中 ' + doingN + ' · 未开始 ' + exams.filter(function (e) { return e.status === 'ready'; }).length + ' · 草稿 ' + exams.filter(function (e) { return e.status === 'draft'; }).length + ' · 已结束 ' + doneN + '</div></div>' +
      '<div class="stat-card"><div class="label">题目总数</div><div class="num">' + questions.length + '</div>' +
        '<div class="sub">启用 ' + qOn + ' · 停用 ' + (questions.length - qOn) + ' · 被考试引用 ' + qRef + '</div></div>' +
      '<div class="stat-card"><div class="label">试卷总数</div><div class="num">' + papers.length + '</div>' +
        '<div class="sub">启用 ' + papers.filter(function (p) { return p.status === 'on'; }).length + ' · 草稿 ' + papers.filter(function (p) { return p.status === 'draft'; }).length + ' · 停用 ' + papers.filter(function (p) { return p.status === 'off'; }).length + ' · 被考试引用 ' + papers.filter(function (p) { return exams.some(e=>e.paper===p.name); }).length + '</div></div>' +
      '<div class="stat-card"><div class="label">考核大纲</div><div class="num">' + outlines.length + '</div>' +
        '<div class="sub">启用 ' + outlines.filter(function (s) { return s.status === 'on'; }).length + ' · 草稿 ' + outlines.filter(function (s) { return s.status === 'draft'; }).length + ' · 停用 ' + outlines.filter(function (s) { return s.status === 'off'; }).length + '</div></div>' +
      '<div class="stat-card"><div class="label">学生档案</div><div class="num">' + students.length + '</div>' +
        '<div class="sub">覆盖机构 ' + orgCounts.length + ' 个</div></div>';

    var totalStu = students.length;
    var orgMax = Math.max.apply(null, orgCounts.map(function (o) { return o.n; }).concat([1]));
    var orgBars = orgCounts.map(function (o) {
      var pct = totalStu ? Math.round(o.n / totalStu * 100) : 0;
      return '<div class="db-bar-item" title="' + esc(o.name) + (o.on ? '' : '（停用）') + '">' +
        '<span class="db-bar-label" title="' + esc(o.name) + '">' + esc(o.name) + '</span>' +
        '<span class="db-bar-status' + (o.on ? '' : ' off') + '">' + (o.on ? '启用' : '停用') + '</span>' +
        '<div class="db-bar-track"><i class="db-bar-fill' + (o.on ? '' : ' off') + '" style="width:' + Math.max(Math.round(o.n / orgMax * 100), o.n ? 4 : 0) + '%"></i></div>' +
        '<span class="db-bar-num' + (o.on ? '' : ' off') + '">' + o.n + ' · ' + pct + '%</span>' +
        '</div>';
    }).join('');

    // 题型分布环形图：分段圆环（占比）+ 图例（数量 / 百分比）
    var DONUT_COLORS = ['#4c72ff', '#22c55e', '#f59e0b'];
    var DONUT_C = 2 * Math.PI * 40;
    var donutAcc = 0;
    var donutSegs = typeCounts.map(function (t, i) {
      var dash = t.n / Math.max(1,questions.length) * DONUT_C;
      var offset = -donutAcc;
      donutAcc += dash;
      return '<circle cx="60" cy="60" r="40" fill="none" stroke="' + DONUT_COLORS[i % DONUT_COLORS.length] + '" stroke-width="16" stroke-dasharray="' + dash.toFixed(2) + ' ' + (DONUT_C - dash).toFixed(2) + '" stroke-dashoffset="' + offset.toFixed(2) + '" transform="rotate(-90 60 60)"/>';
    }).join('');
    var donutLegend = typeCounts.map(function (t, i) {
      var tOn = questions.filter(function (q) { return q.type === t.type && q.status === 'on'; }).length;
      var tOff = t.n - tOn;
      return '<div class="db-lg-item"><i style="background:' + DONUT_COLORS[i % DONUT_COLORS.length] + '"></i>' +
        '<span class="db-lg-name">' + t.type + '</span>' +
        '<span class="db-lg-status on">启用 ' + tOn + '</span>' +
        '<span class="db-lg-status off">停用 ' + tOff + '</span>' +
        '<b>' + t.n + '</b>' +
        '<span class="db-lg-pct">' + Math.round(t.n / Math.max(1,questions.length) * 100) + '%</span></div>';
    }).join('');
    var typeDonut =
      '<div class="db-donut-wrap">' +
        '<svg class="db-donut" viewBox="0 0 120 120">' +
          '<circle cx="60" cy="60" r="40" fill="none" stroke="#f2f3f7" stroke-width="16"/>' + donutSegs +
          '<text x="60" y="57" text-anchor="middle" class="db-donut-num">' + questions.length + '</text>' +
          '<text x="60" y="73" text-anchor="middle" class="db-donut-lbl">题目总数</text>' +
        '</svg>' +
        '<div class="db-legend">' + donutLegend + '</div>' +
      '</div>';

    // 考核大纲题目储备：仅统计启用/停用大纲（草稿不参与统计），按题量倒序；行首状态标签 + 颜色区分：启用紫 / 停用灰
    var SY_STATUS = { on: '启用', off: '停用', draft: '草稿' };
    var syBars = outlines.filter(function (s) { return s.status !== 'draft'; })
      .slice().sort(function (a, b) { return b.questions - a.questions; }).map(function (s) {
      var cls = s.status === 'on' ? '' : ' off';
      return '<div class="db-bar-item">' +
        '<span class="db-bar-label" title="' + esc(s.name) + '（' + SY_STATUS[s.status] + '）">' + esc(s.name) + '</span>' +
        '<span class="db-bar-status' + cls + '">' + SY_STATUS[s.status] + '</span>' +
        '<div class="db-bar-track"><i class="db-bar-fill' + cls + '" style="width:' + Math.max(Math.round(s.questions / syMax * 100), s.questions ? 4 : 0) + '%"></i></div>' +
        '<span class="db-bar-num">' + s.questions + '</span>' +
        '<span class="db-bar-org">覆盖 ' + s.coverage + '%</span>' +
        '</div>';
    }).join('');

    // 待办事项（独立于指标卡的通知口径）：仅有待办时显示在指标卡上方，点击前往考试管理处理
    var todoHtml = pendingN
      ? '<button type="button" class="todo-banner" data-act="menu" data-id="考试">' +
        '<span class="todo-icon"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3 5 5.8v5.4c0 4.3 2.9 7.8 7 9.8 4.1-2 7-5.5 7-9.8V5.8L12 3z"/><path d="m9 11.8 2.2 2.2 4-4"/></svg></span>' +
        '<div class="todo-main"><b>待办事项</b><span>有 ' + pendingN + ' 条入场申请待处理，请前往考试管理核实</span></div>' +
        '<span class="todo-go">前往处理 →</span>' +
      '</button>'
      : '';

    return '<div class="db-page">' +
      todoHtml +
      '<div class="stat-grid">' + statHtml + '</div>' +
      '<div class="db-row" style="margin-top:16px">' +
        '<div class="panel"><div class="panel-head"><h3>机构学生分布</h3><div class="desc">按机构与学生档案实际所属机构合并统计</div></div>' +
          '<div style="padding:12px 20px 16px">' + (orgBars||empty) + '</div></div>' +
        '<div class="panel"><div class="panel-head"><h3>题库题型分布</h3><div class="desc">题目总数 ' + questions.length + ' · 启用 ' + qOn + ' · 被考试引用 ' + qRef + '</div></div>' +
          '<div class="db-donut-body">' + (questions.length?typeDonut:empty) + '</div></div>' +
      '</div>' +
      '<div class="panel" style="margin-top:16px"><div class="panel-head"><h3>考核大纲题目储备</h3><div class="desc">仅统计启用与停用大纲（草稿不计入）</div></div>' +
        '<div style="padding:12px 20px 16px">' + (syBars||empty) + '</div></div>' +
      '</div>';

  }
modal.addEventListener('close',()=>{if(!modal.open){modal.replaceChildren();modal.className=''}});
modal.addEventListener('click',event=>{
 if(event.target!==modal)return;
 const box=modal.getBoundingClientRect();
 if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)modal.close();
});

document.addEventListener('input',e=>{const f=e.target.closest('.edit-page form');if(f)f.dataset.dirty='true'});

document.addEventListener('input',e=>{if(e.target.id==='bank-search'){for(const row of modal.querySelectorAll('.bank-item'))row.hidden=!row.textContent.includes(e.target.value.trim())}});

function downloadWorkbook(encoded,name){
 const bytes=Uint8Array.from(atob(encoded),char=>char.charCodeAt(0));
 const url=URL.createObjectURL(new Blob([bytes],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}));
 const link=document.createElement('a');
 link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function openQuestionDialog(id){
 const dialog=$(id);
 dialog.querySelector('.modal-close').onclick=dialog.querySelector('.btn-outline').onclick=()=>dialog.close();
 dialog.onclick=event=>{
   const box=dialog.getBoundingClientRect();
   if(event.target===dialog&&(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom))dialog.close();
 };
 dialog.showModal();
 return dialog;
}
function questionTemplate(kind){
 const prefix={'题目':'question','学生':'stu','机构':'org'}[kind];
 const dialog=openQuestionDialog(kind==='题目'?'#question-template':'#'+prefix+'tpl-modal');
 if(kind==='学生'){
   const names=(data.机构||[]).filter(o=>o.enabled!==false).map(o=>o.name);
   dialog.querySelectorAll('tbody tr:not(.tp-hint)').forEach((row,i)=>row.lastElementChild.textContent=names[i%names.length]||'');
 }
 dialog.querySelector('i').textContent=examDate(Date.now()/1000,true);
 dialog.querySelector('.btn-ok').onclick=()=>run(async()=>downloadWorkbook((await api('template',{kind})).file,kind==='题目'?'题库批量导入模板.xlsx':kind+'导入模板.xlsx'));
}
const questionHelp=$('#question-import .im-tpl-box').innerHTML;
function questionImport(kind){
 const dialog=openQuestionDialog('#question-import');
 $('#question-import-title').textContent='批量导入'+kind;
 const box=dialog.querySelector('.im-tpl-box');
 box.innerHTML=questionHelp;
 if(kind!=='题目'){
   const student=kind==='学生',cols=templateFields[kind];
   box.querySelector('b').textContent='模板说明（'+cols.join(' / ')+(student?'三列':'两列')+'）';
   box.querySelector('.im-cols').innerHTML=cols.map(c=>'<span class="im-col '+(c==='状态'?'':'req')+'">'+c+'</span>').join('');
   const rules=student?['姓名必填，≤20 字','手机号 11 位，即考生登录账号，全平台唯一','所属机构须为机构管理中已启用的机构，目前可用：'+((data.机构||[]).filter(o=>o.enabled).map(o=>o.name).join(' / ')||'暂无')]:['机构名称必填、≤30 字，且不可与已有机构重名','状态仅支持「启用 / 停用」，留空默认启用','一行一个机构；导入后可在列表中编辑或删除'];
   box.querySelector('.im-rules').innerHTML=rules.map(r=>'· '+esc(r)).join('<br>');
 }
 const input=$('#question-workbook'),zone=$('#question-drop'),report=$('#question-check'),commit=$('#question-commit');
 let payload=null,generation=0;
 function reset(){
   generation++;payload=null;input.value='';input.disabled=false;zone.hidden=false;zone.classList.remove('drag');
   report.replaceChildren();commit.disabled=true;commit.textContent='开始导入';
 }
 function show(result){
   report.innerHTML='<div class="im-file-row"><b>'+esc(payload.filename)+'</b><button class="btn-ghost">重新选择</button></div><div class="im-sum"><span class="ok"><b>'+result.count+'</b>校验通过</span><span class="bad"><b>'+(result.rows.length-result.count)+'</b>校验失败</span></div><div class="im-rt">'+result.rows.map(r=>'<div class="im-rt-item '+(r.error?'x':'v')+'"><span class="ic">'+(r.error?'✕':'✓')+'</span><span class="tx">第 '+r.line+' 行 · '+esc(r.error||'通过')+'</span></div>').join('')+'</div>';
   report.querySelector('button').onclick=reset;
 }
 async function preview(files){
   reset();const token=generation;
   if(!files.length)return;
   const selected=files[0];
   try{
     if(files.length!==1||!/[.](xlsx|xls|csv)$/i.test(selected.name)||selected.size>5*1024*1024)throw Error('请选择一个不超过 5 MB 的 .xlsx、.xls 或 .csv 文件');
     report.textContent='正在校验…';
     const content=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=()=>reject(Error('读取文件失败'));reader.readAsDataURL(selected)});
     const request={kind,file:content,filename:selected.name};
     const result=await api('previewImport',request);
     if(token!==generation||!dialog.open)return;
     payload=request;zone.hidden=true;show(result);commit.disabled=!result.count;
   }catch(error){if(token===generation)report.textContent=error.message}
 }
 reset();dialog.onclose=()=>{generation++};
 $('#question-preview').onclick=()=>questionTemplate(kind);
 zone.onclick=()=>input.click();
 input.onchange=()=>preview(Array.from(input.files));
 zone.ondragover=event=>{event.preventDefault();zone.classList.add('drag')};
 zone.ondragleave=()=>zone.classList.remove('drag');
 zone.ondrop=event=>{event.preventDefault();preview(Array.from(event.dataTransfer.files))};
 commit.onclick=()=>run(async()=>{
   commit.disabled=true;const token=generation;
   try{
     const result=await api('import',payload);
     if(token===generation&&dialog.open){
       if(!result.count){show(result);return}
       dialog.close();
     }
     await refresh();notify('已导入 '+result.count+' 行，跳过 '+(result.rows.length-result.count)+' 行');
   }catch(error){if(token===generation){report.textContent=error.message;commit.disabled=false}}
 });
}
