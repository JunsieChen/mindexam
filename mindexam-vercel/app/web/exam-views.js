'use strict';
function examDate(stamp, seconds=false){
 return stamp?new Date(stamp*1000).toLocaleString('sv-SE',{timeZone:'Asia/Shanghai'}).slice(0,seconds?19:16):'—';
}
function examBadge(e){
 const state=e.draft?'草稿':phase(e);
 return '<span class="exam-badge '+({'草稿':'draft','进行中':'active','已结束':'ended'}[state]||'')+'">'+state+'</span>';
}
function examField(label,value,wide=false){
 return '<div class="exam-detail-item '+(wide?'wide':'')+'"><div class="k">'+label+'</div><div class="v">'+value+'</div></div>';
}
function examDialog(title,kind,body,footer){
 pop(title,'');
 modal.querySelector('.dialog-body').innerHTML=body;
 modal.classList.add('exam-view',kind);
 modal.querySelector('.dialog-foot').innerHTML=footer;
}
function examDetail(e){
 const scores=(data.成绩||[]).filter(r=>r.exam===e.id);
 const avg=scores.length?(scores.reduce((n,r)=>n+r.score,0)/scores.length).toFixed(1):'—';
 const rules=[e.switchLimit?'防切屏检测（阈值 '+e.switchLimit+' 次 · '+e.switchRule+'）':'',e.shuffleQ?'题目顺序按考生随机':'',e.shuffleO?'选项顺序按考生随机':'',e.autoSubmit===false?'到时手动交卷':'超时自动交卷',e.early?'允许提前交卷':''].filter(Boolean);
 const fields=[['考试名称',esc(e.name)],['考试状态',examBadge(e)],['关联试卷',esc(e.paper)+'（'+e.qs.length+' 题 · 满分 '+e.total+' 分）'],['考试时间',examDate(e.start)+' 至 '+examDate(e.end)],['考试时长',Math.round((e.end-e.start)/60)+' 分钟'],['考生范围',esc(e.scope)],['入场方式',esc(e.entry)],['成绩公布',e.publish==='立即公布'?'交卷后立即公布':'考试结束后公布'],['更新时间',examDate(e.updated,true)],['防作弊策略',esc(rules.join('；')),true],['考试说明',esc(e.desc||'—'),true]];
 const stats=[['应考人数',e.draft?'—':e.roster.length],['已交卷',data.成绩?scores.length:'—'],['平均分',canShowResults(e)?avg:'—'],['缺考',data.成绩&&canShowResults(e)?Math.max(0,e.roster.length-scores.length):'—']];
 examDialog('考试详情','detail-view','<div class="exam-detail-grid">'+fields.map(f=>examField(...f)).join('')+'</div><div class="exam-stats">'+stats.map(([k,v])=>'<div class="exam-stat"><div class="num">'+v+'</div><div class="lbl">'+k+'</div></div>').join('')+'</div>',(!e.draft&&phase(e)!=='已结束'?btn('考场码','qr',e.id):'')+(!e.draft&&data.申请?btn('入场记录','examEntries',e.id):'')+btn('关闭','close')+(e.draft?btn('编辑','edit',e.id,'primary'):phase(e)==='进行中'?btn('结束考试','endExam',e.id,'primary'):''));
}
async function examQr(id){
 const e=data.考试.find(r=>r.id===id),{matrix}=await api('qr',{exam:id,origin:location.origin});
 examDialog('考场码','qr-view','<div class="exam-qr-wrap"><div class="exam-qr-box"><canvas aria-label="考场二维码"></canvas></div><div class="exam-qr-meta exam-detail-grid">'+examField('考试名称',esc(e.name),true)+examField('入场方式',esc(e.entry),true)+examField('考试时间',examDate(e.start)+' 至 '+examDate(e.end),true)+'</div><div class="exam-qr-tip">考生请使用考生端「扫码进入考试」；名单内扫码方式将校验考生身份与考试名单，名单外人员需建立档案并核实入场后方可答题。二维码仅对已发布的考试有效。</div></div>',btn('关闭','close')+'<button type="button" class="primary" id="qr-download">下载二维码</button>');
 const canvas=modal.querySelector('canvas'),scale=10;
 canvas.width=canvas.height=(matrix.length+8)*scale;
 const ctx=canvas.getContext('2d');
 ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.fillStyle='#202430';
 matrix.forEach((row,y)=>row.forEach((black,x)=>{if(black)ctx.fillRect((x+4)*scale,(y+4)*scale,scale,scale)}));
 $('#qr-download').onclick=()=>{const a=document.createElement('a');a.href=canvas.toDataURL();a.download=e.name+'-考场码.png';a.click()};
}
let scoreView;
const scoreColumns=['姓名','所属机构','手机号','入场时间','交卷时间','得分','状态'];
function modeTag(mode){
 const color={'正常交卷':'normal','超时自动交卷':'auto','违纪强制交卷':'force','缺考':'absent'}[mode]||'absent';
 return '<span class="rs-tag '+color+'">'+esc(mode)+'</span>';
}
async function showScores(id,back=false){
 if(!back||scoreView?.exam.id!==id){
   const {rows,exam}=await api('examResults',{exam:id});
   scoreView={exam,rows,query:'',status:'',plain:false};
 }
 const v=scoreView,exam=v.exam,submitted=v.rows.filter(r=>r.score!=null),scores=submitted.map(r=>r.score);
 const stats=[['应考人数',exam.roster.length],['已交卷',scores.length],['缺考',v.rows.filter(r=>r.mode==='缺考').length],['平均分',scores.length?(scores.reduce((a,b)=>a+b,0)/scores.length).toFixed(1):'—'],['最高分',scores.length?Math.max(...scores):'—'],['最低分',scores.length?Math.min(...scores):'—']];
 examDialog('考试成绩','score-view','<div class="rs-top"><div class="rs-exam"><b class="nm">'+esc(exam.name)+'</b>'+examBadge(exam)+'</div><div class="rs-sums">'+stats.map(([k,n])=>'<div class="rs-sum"><div class="n">'+n+'</div><div class="l">'+k+'</div></div>').join('')+'</div></div><div class="rs-bar"><input class="rs-search" placeholder="搜索考生姓名或手机号"><select class="rs-sel" aria-label="交卷状态"><option value="">全部状态</option>'+[...new Set(['正常交卷','超时自动交卷','违纪强制交卷','缺考',...v.rows.map(r=>r.mode)])].map(m=>'<option>'+esc(m)+'</option>').join('')+'</select><span class="sp"></span><span class="rs-count"></span></div><div class="rs-table-wrap"><table class="rs-table"><thead><tr>'+scoreColumns.map(k=>'<th>'+k+(k==='手机号'?' <button class="phone-toggle"></button>':'')+'</th>').join('')+'<th>操作</th></tr></thead><tbody></tbody></table></div>','<button id="score-export">导出成绩</button>'+btn('关闭','close','','primary'));
 const search=modal.querySelector('.rs-search'),select=modal.querySelector('.rs-sel'),toggle=modal.querySelector('.phone-toggle');
 search.value=v.query;select.value=v.status;
 const filtered=()=>v.rows.filter(r=>(!v.status||r.mode===v.status)&&[r.name,r.phone].some(value=>value.includes(v.query.trim())));
 function values(r,plain){return [r.name,r.org,plain?r.phone:r.phone.replace(/^(...)(....)(.*)$/,'$1****$3'),examDate(r.started).slice(-5),examDate(r.finished).slice(-5),r.score==null?'—':r.score+' / '+exam.total,r.mode]}
 function render(){
   const rows=filtered();
   toggle.textContent=v.plain?'明文':'密文';modal.querySelector('.rs-count').textContent='共 '+rows.length+' 条';
   modal.querySelector('tbody').innerHTML=rows.map(r=>'<tr>'+values(r,v.plain).map((val,i)=>'<td>'+(i===6?modeTag(val):esc(val))+'</td>').join('')+'<td>'+(r.score==null?'—':btn('答卷','submission',id+'-'+r.phone,'link-btn'))+'</td></tr>').join('')||'<tr><td colspan="8" class="rs-empty">暂无数据</td></tr>';
 }
 search.oninput=()=>{v.query=search.value;render()};select.onchange=()=>{v.status=select.value;render()};toggle.onclick=()=>{v.plain=!v.plain;render()};render();
 $('#score-export').onclick=()=>{
   const csv=[scoreColumns,...filtered().map(r=>values(r,true))].map(row=>row.map(value=>'"'+String(value).replace(/^[=+@-]/,"'$&").replaceAll('"','""')+'"').join(',')).join('\r\n');
   const url=URL.createObjectURL(new Blob(['\ufeff',csv],{type:'text/csv;charset=utf-8'})),a=document.createElement('a');
   a.href=url;a.download=exam.name+'-成绩.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 };
}
async function showSubmission(id){
 const [key,phone]=id.split('-'),examId=Number(key);
 if(scoreView?.exam.id!==examId)await showScores(examId);
 const {exam,rows}=scoreView,r=rows.find(item=>item.phone===phone);
 const attempt=await api('submission',{exam:examId,phone});
 let correct=0;
 const items=attempt.qs.map((q,index)=>{
   const mine=attempt.answers[q.id]||[],ok=mine.length===q.right.length&&q.right.every(i=>mine.includes(i));
   if(ok)correct++;
   const opts=q.options.map((text,i)=>{
     const selected=mine.includes(i),right=q.right.includes(i);
     return '<div class="ans-opt '+(right?'correct ':'')+(selected?(ok?'chosen':'chosen-wrong'):'')+'"><span class="ans-opt-no">'+String.fromCharCode(65+i)+'</span><span class="ans-opt-text">'+esc(text)+'</span>'+(selected?'<span class="ans-opt-tag '+(ok?'t-right':'t-wrong')+'">考生答案</span>':'')+(right&&!ok?'<span class="ans-opt-tag t-right">正确答案</span>':'')+'</div>';
   }).join('');
   return '<div class="ans-item '+(ok?'ok':'bad')+'"><div class="ans-q"><span class="ans-no">'+(index+1)+'.</span><span class="ans-type">'+esc(q.type)+'题</span><span>'+esc(q.name)+'</span></div>'+pictures(q)+'<div class="ans-opts">'+opts+'</div><div class="ans-ans">得分：<b>'+(ok?q.points:0)+' / '+q.points+'</b></div></div>';
 });
 const kpis=[['得分',r.score+' / '+exam.total],['用时',Math.ceil(attempt.used/60)+' 分钟'],['切屏',r.switches+' 次'],['交卷方式',modeTag(r.mode)]];
 examDialog('答题详情','score-view','<div class="ans-head"><div class="ans-who"><div class="nm">'+esc(r.name)+'</div><div class="meta">'+esc(r.org)+' · '+esc(scoreView.plain?phone:phone.replace(/^(...)(....)(.*)$/,'$1****$3'))+'</div></div><div class="ans-kpi">'+kpis.map(([k,v])=>'<div><div class="k">'+k+'</div><div class="v">'+v+'</div></div>').join('')+'</div></div><div class="ans-bar"><span class="rs-count">共 '+items.length+' 题 · 答对 '+correct+' 题 · 答错 '+(items.length-correct)+' 题</span><span style="flex:1"></span><label><input type="checkbox">只看错题</label></div><div class="ans-list">'+items.join('')+'</div>','<button id="score-back">返回成绩列表</button>'+btn('关闭','close','','primary'));
 modal.querySelector('.ans-bar input').onchange=event=>{
   modal.querySelector('.ans-list').innerHTML=(event.target.checked?items.filter((_,i)=>{const q=attempt.qs[i];const mine=attempt.answers[q.id]||[];return mine.length!==q.right.length||q.right.some(n=>!mine.includes(n))}):items).join('')||'<div class="rs-empty">没有错题，全部答对</div>';
 };
 $('#score-back').onclick=()=>showScores(examId,true);
}

async function showEntries(id,plain=false){
 const e=data.考试.find(x=>x.id===id);
 const {rows,canArchive}=await api('entries',{exam:id});
 const ended=phase(e)==='已结束',free=e.entry==='扫码入场';
 const pending=pendingApplications(e,rows.map(r=>({...r,exam:id})));
 const expired=rows.filter(row=>row.status==='已失效').length;
 const head=ended?'考试已结束 · 未处理 '+expired+' 条（已自动失效）':'待处理 '+pending+' 条';
 const note=free?'本场入场方式为「扫码入场」：考生扫码即可入场，无需建档、无需审核。记录用于留痕备查。':'本场入场方式为「名单内扫码」：考生扫码时后端按<b>档案匹配 → 考生范围 → 考试名单</b>逐项校验。核实后可<b>授权入场</b>或<b>拒绝入场</b>；无论是否已审核，均可<b>建立档案</b>，建档不改变入场申请的审核结果。';
 function table(group,checked){
   const titles=checked?['考生','手机号','所属机构','扫码时间','未通过原因','状态','档案','操作']:['考生','手机号','所属机构','入场时间','入场方式','状态','档案'];
   const header=titles.map(t=>'<th>'+t+(t==='手机号'?' <button class="phone-toggle">'+(plain?'明文':'密文')+'</button>':'')+'</th>').join('');
   const lines=group.map(r=>{
     const tag={'待核实':['待处理','wait'],'已拒绝':['已拒绝','force'],'已准入':[checked?'已授权':'已入场','normal'],'已失效':['已失效','absent']}[r.status];
     const status='<span class="rs-tag '+tag[1]+'">'+tag[0]+'</span>';
     const archive=r.archived?'已建档':canArchive?'<button class="link-btn" data-archive="'+esc(r.phone)+'">建立档案</button>':'未建档';
     const actions=ended?'—':['已准入','已拒绝'].map((status,i)=>'<button class="link-btn" data-review="'+status+'" data-phone="'+esc(r.phone)+'">'+(i?'拒绝入场':'授权入场')+'</button>').join(' ');
     const cells=[esc(r.name),esc(plain?r.phone:r.phone.replace(/^(...)(....)(.*)$/,'$1****$3')),esc(r.org),examDate(r.scanned,true),checked?esc(r.reason||'历史记录未保存校验原因')+(r.reason?.startsWith('所属机构')?'<small>本场考生范围：'+esc(e.scope)+'</small>':''):esc(e.entry),status,archive];
     if(checked)cells.push(actions);
     return '<tr>'+cells.map(v=>'<td>'+v+'</td>').join('')+'</tr>';
   }).join('');
   return '<div class="rs-table-wrap"><table class="rs-table"><thead><tr>'+header+'</tr></thead><tbody>'+(lines||'<tr><td class="rs-empty" colspan="'+titles.length+'">暂无入场记录</td></tr>')+'</tbody></table></div>';
 }
 const passed=rows.filter(r=>e.roster.includes(r.phone)),failed=rows.filter(r=>!e.roster.includes(r.phone));
 const sections=free?'<div class="rs-sec-title">免档案入场<span class="cnt">共 '+rows.length+' 人</span></div>'+table(rows,false):
 '<div class="rs-sec-title">名单校验未通过<span class="sub">入场审核 / 档案 分开处理</span><span class="cnt">'+head+'</span></div>'+table(failed,true)+(passed.length?'<div class="rs-sec-title">名单内入场</div>'+table(passed,false):'');
 examDialog('入场记录','entry-view','<div class="rs-top"><div class="rs-exam"><b class="nm">'+esc(e.name)+'</b><span class="rs-count">'+head+'</span></div></div><div class="rs-note '+(free?'free':'')+'">'+note+'</div>'+sections,btn('关闭','close'));
 modal.querySelectorAll('.phone-toggle').forEach(b=>b.onclick=()=>run(()=>showEntries(id,!plain)));
 modal.querySelectorAll('[data-review]').forEach(b=>b.onclick=()=>run(async()=>{
   const status=b.dataset.review,phone=b.dataset.phone;
   if(rows.find(r=>r.phone===phone).status===status){notify('该考生已'+(status==='已准入'?'授权':'拒绝')+'入场');return}
   if(status==='已拒绝'&&!await confirmChange('拒绝入场','拒绝后该考生无法进入本场考试，请确认身份信息。','确认拒绝'))return;
   await api('review',{exam:id,phone,status});await refresh();await showEntries(id,plain);
 }));
 modal.querySelectorAll('[data-archive]').forEach(b=>b.onclick=()=>{
   const r=rows.find(row=>row.phone===b.dataset.archive);
   const orgs=(data.机构||[]).filter(o=>o.enabled).map(o=>o.name);
   examDialog('建立档案','archive-view','<form id="entry-archive">'+input('姓名','archive-name','text',r.name)+field('手机号','archive-phone','<input id="archive-phone" readonly value="'+esc(r.phone)+'">')+select('所属机构','archive-org',choices(orgs.length?orgs:[r.org]))+'<p class="err" role="alert"></p></form>','<button id="archive-cancel">取消</button><button type="submit" form="entry-archive" class="primary">确认建档</button>');
   $('#archive-org').value=r.org;
   $('#archive-cancel').onclick=()=>run(()=>showEntries(id,plain));
   $('#entry-archive').onsubmit=event=>{event.preventDefault();event.stopPropagation();run(async()=>{
     await api('archiveEntry',{exam:id,phone:r.phone,name:$('#archive-name').value,org:$('#archive-org').value});await showEntries(id,plain);
   },event.currentTarget)};
 });
}

function openExamEditor(old){
 const dialog=openQuestionDialog('#exam-modal');
 const get=k=>dialog.querySelector('#exam-'+k);
 const available=(data.试卷||[]).filter(p=>(p.enabled&&!p.draft)||p.name===old?.paper);
 const selected=new Set(old?.scopeOrgs||(old&&old.scope!=='全部机构'?[old.scope]:[]));
 const orgs=[...new Set([...(data.机构||[]).filter(o=>o.enabled).map(o=>o.name),...selected])];
 get('modal-title').textContent=old?'编辑考试':'新建考试';
 get('name').value=old?.name||'';
 get('paper').replaceChildren(new Option('请选择试卷',''),...available.map(p=>new Option(p.name,p.id)));
 get('paper').value=available.find(p=>p.name===old?.paper)?.id||'';
 get('entry').value=old?.entry||'名单内扫码';
 get('publish').value=old?.publish==='立即公布'?'交卷后立即公布':'考试结束后公布';
 get('late').value=old?.late??15;
 get('desc').value=old?.desc||'';
 for(const [id,v] of [['screen-chk',old?.switchLimit],['shuffle-q',old?.shuffleQ],['shuffle-o',old?.shuffleO],['auto-submit',old?.autoSubmit??true],['allow-early',old?.early??true]])get(id).checked=!!v;
 get('screen-limit').value=old?.switchLimit||3;get('screen-rule').value=old?.switchRule||'自动交卷';
 const tomorrow=examDate(Date.now()/1000+86400).slice(0,10);
 for(const k of ['start','end']){
   const dt=old?examDate(old[k]):tomorrow+(k==='start'?' 09:00':' 10:30');
   get(k+'-date').value=dt.slice(0,10);
   for(const [key,n,val] of [['h',24,dt.slice(11,13)],['m',60,dt.slice(14,16)]]){
     get(k+'-'+key).replaceChildren(...Array.from({length:n},(_,i)=>new Option(String(i).padStart(2,'0'))));
     get(k+'-'+key).value=val;
   }
 }
 const stamp=k=>get(k+'-date').value+'T'+get(k+'-h').value+':'+get(k+'-m').value;
 function update(){
   const p=available.find(p=>p.id===Number(get('paper').value));
   get('paper-hint').textContent=p?'共 '+p.qs.length+' 题 · 满分 '+p.total+' 分':'仅可选择「启用」状态的试卷';
   const minutes=(Date.parse(stamp('end')+'+08:00')-Date.parse(stamp('start')+'+08:00'))/60000;
   get('duration-val').textContent=Number.isFinite(minutes)?minutes+' 分钟':'—';
   get('duration-val').classList.toggle('pending',!Number.isFinite(minutes));
   get('scope-hint').textContent='该范围启用状态学生 '+(data.学生||[]).filter(s=>s.enabled!==false&&(!selected.size||selected.has(s.org))).length+' 人，将计入应考人数';
   get('desc-count').textContent=get('desc').value.length;
   get('screen-extra').classList.toggle('show',get('screen-chk').checked);
 }
 function scopeMenu(){
   get('scope-chips').innerHTML=selected.size?[...selected].map(s=>'<span class="ms-chip">'+esc(s)+' <button type="button" data-remove-org="'+esc(s)+'" aria-label="移除'+esc(s)+'">×</button></span>').join(''):'全部机构';
   get('scope-menu').innerHTML=['全部机构',...orgs].map(s=>'<label class="ms-opt"><input type="checkbox" value="'+esc(s)+'" '+((s==='全部机构'?!selected.size:selected.has(s))?'checked':'')+'>'+esc(s)+'</label>').join('');
   update();
 }
 get('scope-wrap').classList.remove('open');
 get('scope-box').onclick=ev=>{const x=ev.target.closest('[data-remove-org]');if(x){selected.delete(x.dataset.removeOrg);scopeMenu()}else get('scope-wrap').classList.toggle('open')};
 get('scope-menu').onchange=ev=>{const s=ev.target.value;if(s==='全部机构')selected.clear();else if(selected.has(s))selected.delete(s);else selected.add(s);scopeMenu()};
 const dismiss=dialog.onclick;
 dialog.onclick=ev=>{dismiss(ev);if(!ev.target.closest('#exam-scope-wrap'))get('scope-wrap').classList.remove('open')};
 dialog.oninput=update;scopeMenu();
 const publishing=!old||old.draft;
 get('draft').hidden=!publishing;get('ok').textContent=publishing?'发布':'保存';
 const clear=()=>dialog.querySelectorAll('.field.err').forEach(el=>el.classList.remove('err'));
 clear();get('err').textContent='';
 async function save(draft){
   clear();get('err').textContent='';
   const payload={kind:'考试',name:get('name').value.trim(),paper:Number(get('paper').value),start:stamp('start'),end:stamp('end'),scopeOrgs:[...selected],entry:get('entry').value,publish:get('publish').value==='交卷后立即公布'?'立即公布':'结束后公布',late:Number(get('late').value),desc:get('desc').value,switchLimit:get('screen-chk').checked?Number(get('screen-limit').value):0,switchRule:get('screen-rule').value,early:get('allow-early').checked,autoSubmit:get('auto-submit').checked,shuffleQ:get('shuffle-q').checked,shuffleO:get('shuffle-o').checked,draft};
   const duration=(Date.parse(payload.end+'+08:00')-Date.parse(payload.start+'+08:00'))/60000;
   for(const [k,bad,msg] of [['name',!payload.name,'请输入考试名称'],['paper',!payload.paper,'请选择关联试卷'],['duration',!(duration>=1&&duration<=600),'考试时长需在 1–600 分钟内'],['late',get('late').value===''||!Number.isInteger(payload.late)||payload.late<0||payload.late>120||payload.late>=duration,'允许迟到须为 0–120 的整数，且小于考试时长'],['screen',get('screen-chk').checked&&!(Number.isInteger(payload.switchLimit)&&payload.switchLimit>=1&&payload.switchLimit<=99),'切屏阈值须为 1–99 的整数']]){
     if(bad){get(k+'-err').textContent=msg;const f=dialog.querySelector('#f-exam-'+k);f.classList.add('err');f.scrollIntoView({block:'nearest'});return}
   }
   if(publishing&&!draft&&!await confirmChange('发布考试','发布后考生将按考试时间参加考试，请确认是否发布。','确认发布'))return;
   try{
     await api(old?'update':'create',{...payload,id:old?.id});dialog.close();managementPager().page=1;await refresh();notify(draft?'已保存为草稿':publishing?'发布成功':'保存成功');
   }catch(e){get('err').textContent=e.message;get('err').scrollIntoView({block:'nearest'})}
 }
 get('ok').onclick=()=>run(()=>save(false));get('draft').onclick=()=>run(()=>save(true));
}
