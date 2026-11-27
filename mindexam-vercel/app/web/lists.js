const EMPTY_SVG = '<img src="/list-empty.png" alt="">';
  function Pager(container, opts) {
    this.$el = container;
    this.total = opts.total;          // 数据总条数
    this.getRows = opts.getRows;      // (page, size) -> 行数组
    this.renderRows = opts.renderRows;// (rows) -> tbody html
    this.page = 1;
    this.size = 10;                   // 默认 10 条/页
  }
  Pager.prototype.totalPages = function () {
    return Math.max(1, Math.ceil(this.total / this.size));
  };
  // 页码序列：总页数 > 7 时启用省略号折叠（始终含第 1 页、最后 1 页、当前页 ±2）
  Pager.prototype.pageList = function () {
    var N = this.totalPages(), c = this.page;
    if (N <= 7) {
      var all = []; for (var i = 1; i <= N; i++) all.push(i); return all;
    }
    var set = {};
    [1, N, c - 2, c - 1, c, c + 1, c + 2].forEach(function (p) {
      if (p >= 1 && p <= N) set[p] = true;
    });
    var nums = Object.keys(set).map(Number).sort(function (a, b) { return a - b; });
    var out = [];
    nums.forEach(function (p, i) {
      if (i > 0 && p - nums[i - 1] > 1) out.push('…');
      out.push(p);
    });
    return out;
  };
  Pager.prototype.go = function (p, refreshData) {
    var N = this.totalPages();
    if (p < 1) p = 1;
    if (p > N) p = N; // 快速跳转超出总页数 → 自动修正为末页
    this.page = p;
    if (refreshData !== false) this.refresh();
  };
  Pager.prototype.refresh = function () {
    var self = this;
    var N = this.totalPages();
    // 数据行
    var rows = this.getRows(this.page, this.size);
    var body = this.$el.querySelector('.panel-body');
    if (this.total === 0) {
      body.innerHTML = '<div class="empty-state">' + EMPTY_SVG + '<div class="empty-text">暂无数据</div></div>';
    } else {
      body.innerHTML = '<table class="data-table"><thead><tr>' +
        this.getColumns().map(function (c) { return '<th>' + c + '</th>'; }).join('') +
        '</tr></thead><tbody>' + this.renderRows(rows) + '</tbody></table>';
    }
    // 分页条
    var prevDisabled = this.page <= 1 ? ' disabled' : '';
    var nextDisabled = this.page >= N ? ' disabled' : '';
    var numsHtml = this.pageList().map(function (p) {
      if (p === '…') return '<span class="pg-ellipsis">…</span>';
      return '<button class="pg-btn num' + (p === self.page ? ' active' : '') + '" data-page="' + p + '">' + p + '</button>';
    }).join('');
    this.$el.querySelector('.pagination').innerHTML =
      '<div class="total">共查询到<b>' + this.total + '</b>条数据</div>' +
      '<div class="pg-controls">' +
        '<button class="pg-btn" data-nav="prev"' + prevDisabled + ' title="上一页"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg></button>' +
        numsHtml +
        '<button class="pg-btn" data-nav="next"' + nextDisabled + ' title="下一页"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg></button>' +
        '<select class="pg-size" title="条数选择">' +
          [10, 20, 50, 100].map(function (n) {
            return '<option value="' + n + '"' + (n === self.size ? ' selected' : '') + '>' + n + '条/页</option>';
          }).join('') +
        '</select>' +
        '<span class="jump-label">跳至</span>' +
        '<input class="pg-jump-input" value="' + this.page + '" title="快速跳转">' +
        '<span class="jump-label">页</span>' +
      '</div>';
    this.bindEvents();
  };
  Pager.prototype.getColumns = function () { return this._columns || []; };
  Pager.prototype.bindEvents = function () {
    var self = this;
    var pag = this.$el.querySelector('.pagination');
    // 上一页 / 下一页 / 数字页码
    pag.querySelectorAll('.pg-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        if (btn.disabled || btn.classList.contains('active')) return;
        var nav = btn.getAttribute('data-nav');
        if (nav === 'prev')      self.go(self.page - 1);
        else if (nav === 'next') self.go(self.page + 1);
        else                     self.go(parseInt(btn.getAttribute('data-page'), 10));
      });
    });
    // 条数选择：切换后重置到第 1 页并刷新
    var sizeSel = pag.querySelector('.pg-size');
    sizeSel.addEventListener('change', function () {
      self.size = parseInt(sizeSel.value, 10);
      self.go(1);
    });
    // 快速跳转输入框：仅正整数；大于总页数自动修正为末页
    var jump = pag.querySelector('.pg-jump-input');
    jump.addEventListener('input', function () {
      var v = jump.value.replace(/\D/g, '').replace(/^0+(?=\d)/, '');
      if (v !== jump.value) jump.value = v;
    });
    function applyJump() {
      var v = jump.value.trim();
      if (v === '') { jump.value = self.page; return; } // 空值恢复当前页
      self.go(parseInt(v, 10));
    }
    jump.addEventListener('keydown', function (e) { if (e.key === 'Enter') { applyJump(); jump.blur(); } });
    jump.addEventListener('blur', applyJump);
    jump.addEventListener('focus', function () { jump.select(); });

};

const managementPagers=new Map();
function managementPager(){
 if(!managementPagers.has(menu))managementPagers.set(menu,new Pager(null,{total:0}));
 return managementPagers.get(menu);
}
function renderManagementList(){
 const el=$('#content'),query=listQueries.get(menu)||{},pager=managementPager();
 el.className='management-list outline-ui';
 const states=menu==='考试'?['草稿','未开始','进行中','已结束']:menu==='申请'?['待核实','已准入','已拒绝','已失效']:['试卷','大纲'].includes(menu)?['草稿','启用','停用']:['机构','题目','角色','账号','字典'].includes(menu)?['启用','停用']:[];
 const picks=[];
 function filter(key,label,options){
   if(options.length)picks.push('<div class="select-box"><select aria-label="'+label+'" name="'+key+'"><option value="">请选择'+label+'</option>'+options.map(v=>'<option '+(query[key]===v?'selected':'')+'>'+esc(v)+'</option>').join('')+'</select></div>');
 }
 filter('status','状态',states);
 if(menu==='题目'){
   filter('type','题型',['单选','多选','判断']);
   filter('outline','关联大纲',(data.大纲||[]).filter(r=>!r.draft&&r.enabled).map(r=>r.name));
   filter('category','分类',(data.大纲||[]).find(r=>r.name===query.outline)?.items||['']);
 }
 if(menu==='考试')filter('paper','关联试卷',(data.试卷||[]).map(r=>r.name));
 if(menu==='账号')filter('roleName','角色',(data.角色||[]).map(r=>r.name));
 if(menu==='学生')filter('org','所属机构',(data.机构||[]).map(r=>r.name));
 const title={申请:'入场申请',成绩:'考试成绩'}[menu]||menu+'列表';
 const placeholder={学生:'姓名/手机号',题目:'题干',账号:'账号/姓名',成绩:'考试名称或手机号',申请:'考生姓名或手机号'}[menu]||menu+'名称';
 const imports=['学生','题目','大纲','机构'].includes(menu);
 const toolbar=(imports?btn('下载模板',menu==='大纲'?'outlineTemplate':'template','','btn-ghost')+btn(menu==='大纲'?'导入大纲':'批量导入',menu==='大纲'?'outlineImport':'import','','btn-ghost'):'')+
 (!['申请','成绩'].includes(menu)?btn('+ 新建'+menu,'create','','btn-solid'):'');
 el.innerHTML='<section class="panel"><div class="page-toolbar"><div class="toolbar-title">'+title+'</div><div class="toolbar-actions">'+toolbar+'</div></div>'+
 '<form class="filter-bar" data-form="filter"><div class="search-box"><svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="m17 17 5 5"/></svg><input name="keyword" id="search" maxlength="'+(menu==='题目'?500:30)+'" placeholder="请输入'+placeholder+'" value="'+esc(query.keyword||'')+'"><button type="button" class="clear-btn" title="一键清空">×</button></div>'+picks.join('')+'<div class="filter-spacer"></div>'+btn('重置','resetQuery','','btn-ghost')+'<button class="btn-ghost">查询</button></form><div class="panel-body"></div><div class="pagination"></div></section>';
 const input=$('#search'),clear=el.querySelector('.clear-btn');
 const toggle=()=>clear.style.display=input.value?'block':'none';
 clear.onclick=()=>{input.value='';toggle();input.focus()};input.oninput=toggle;toggle();
 const outlineSelect=el.querySelector('[name=outline]');
 if(outlineSelect)outlineSelect.onchange=()=>{
   const cats=(data.大纲||[]).find(r=>r.name===outlineSelect.value)?.items||[];
   el.querySelector('[name=category]').replaceChildren(new Option('请选择分类',''),...cats.map(v=>new Option(v,v)));
 };
 const matches=data[menu].filter(r=>{
   const state=r.draft?'草稿':menu==='考试'?phase(r):r.status||(r.enabled===false?'停用':'启用');
   return Object.entries(query).every(([k,v])=>!v||(k==='keyword'?[r.name,r.phone,r.examName,r.displayName].join(' ').toLowerCase().includes(v.toLowerCase()):k==='status'?state===v:['outline','category'].includes(k)?questionLinks(r).some(l=>l[k]===v&&(!query.outline||l.outline===query.outline)):k==='roleName'?data.角色?.find(role=>role.id===r.roleId)?.name===v:r[k]===v));
 }).sort((a,b)=>(b.updated||0)-(a.updated||0)||(b.id||0)-(a.id||0));
 const columns=tableColumns[menu];
 pager.$el=el.querySelector('.panel');pager.total=matches.length;
 pager._columns=columns.map(([label,key])=>key==='mobile'?label+' '+btn(plainPhone?'隐藏':'显示','phoneToggle','','th-eye'):label).concat('操作');
 pager.getRows=(p,size)=>matches.slice((p-1)*size,p*size);
 pager.renderRows=rows=>rows.map(r=>{
   const actions=menu==='账号'?btn('编辑','edit',r.id)+btn('重置密码','resetAccount',r.id)+btn('删除','remove',r.id):['大纲','机构','学生','角色'].includes(menu)?btn('编辑','edit',r.id)+btn('删除','remove',r.id):(menu==='申请'&&r.status==='待核实'?btn('准入','approve',r.exam+'-'+r.phone)+btn('拒绝','reject',r.exam+'-'+r.phone):menu==='成绩'?btn('答题详情','submission',r.exam+'-'+r.phone):r.id?btn(menu==='试卷'?'预览':'详情','view',r.id)+((menu!=='考试'||r.draft||r.start>Date.now()/1000)?btn('编辑','edit',r.id)+btn('删除','remove',r.id):''):'');
   return '<tr>'+cells(r,columns)+'<td>'+((menu==='考试'&&!r.draft&&phase(r)!=='已结束'?btn('考场码','qr',r.id):'')+actions+(menu==='考试'&&data.成绩&&canShowResults(r)?btn('查看成绩','examScores',r.id):'')+(menu==='考试'&&!r.draft&&phase(r)==='进行中'?btn('结束考试','endExam',r.id):'')).replaceAll('class=""','class="link-btn"')+'</td></tr>';
 }).join('');
 pager.go(pager.page);
}
