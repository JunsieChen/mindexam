"""Copy only syllabus, question bank, papers, and their referenced images to Neon."""
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'app'))
import os
import server

def migrate():
    if not os.environ.get('DATABASE_URL'):
        raise SystemExit('DATABASE_URL is required')
    source = sqlite3.connect((root/'app/mindexam.sqlite3').as_uri()+'?mode=ro',uri=True)
    server.initialize()
    with source, server.connect() as target:
        source.execute('begin')
        target.execute('begin immediate')
        counts=Counter()
        images=set()
        for key,kind,body in source.execute("select id,kind,body from records where kind in ('大纲','题目','试卷') order by id"):
            existing=target.execute('select kind,body from records where id=?',(key,)).fetchone()
            if existing and (existing['kind']!=kind or json.loads(existing['body'])!=json.loads(body)):
                raise ValueError(f'目标数据库记录 ID {key} 冲突')
            if not existing:
                target.execute('insert into records values(?,?,?)',(key,kind,body))
            data=json.loads(body)
            for q in [data,*data.get('qs',[])]:images.update(q.get('images',[]))
            counts[kind]+=1
        for key in images:
            row=source.execute('select key,mime,body from images where key=?',(key,)).fetchone()
            if not row:raise ValueError('缺少题目配图')
            target.execute('insert into images values(?,?,?) on conflict do nothing',row)
        target.execute("select setval(pg_get_serial_sequence('records','id'),greatest((select coalesce(max(id),1) from records),(select last_value from records_id_seq)))")
    print(dict(counts),'配图',len(images))

if __name__=='__main__':migrate()
