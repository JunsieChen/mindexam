const dictionary=(()=>{
 const $=id=>document.getElementById(id);
 let types=[];
  var DICT_CAT = { biz: { label: '业务', cls: 'biz' }, sys: { label: '内置', cls: 'sys' } };

  var dictState = { typeKw: '', typePage: 1, typeId: null, kw: '', status: '', page: 1, size: 10 };
  var dictPager = null;
  function curDictType() {
    return types.find(function (t) { return t.id === dictState.typeId; }) || null;
  }
  function filteredDictTypes() {
    var kw = dictState.typeKw.toLowerCase();
    return types.filter(function (t) {
      return !kw || t.name.toLowerCase().indexOf(kw) !== -1 || t.code.toLowerCase().indexOf(kw) !== -1;
    });
  }
  function filteredDictItems() {
    var t = curDictType();
    if (!t) return [];
    var kw = dictState.kw.toLowerCase();
    return t.items.filter(function (it) {
      var okKw = !kw || it.label.toLowerCase().indexOf(kw) !== -1 || it.value.toLowerCase().indexOf(kw) !== -1;
      var okStatus = !dictState.status || it.status === dictState.status;
      return okKw && okStatus;
    }).sort(function (a, b) { return a.sort - b.sort; }); // 按排序号升序
  }

  function renderDictPage() {
    var el = $('content');
    el.className='management-list outline-ui dict-page';
    el.innerHTML =
      '<div class="page-toolbar">' +
        '<div class="toolbar-title">字典列表</div>' +
        '<div class="toolbar-actions">' +
          '<button class="btn-outline" id="dict-btn-edit-type">编辑字典类型</button>' +
          '<button class="btn-outline" id="dict-btn-del-type">删除字典类型</button>' +
          '<button class="btn-solid" id="dict-btn-new-type">+ 新建字典类型</button>' +
        '</div>' +
      '</div>' +
      '<div class="dict-layout">' +
        '<div class="panel dict-left">' +
          '<div class="dict-panel-head"><h3>字典类型</h3></div>' +
          '<div class="dict-type-search">' +
            '<div class="search-box">' +
              '<svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>' +
              '<input id="dict-type-kw" maxlength="30" placeholder="请输入字典类型/编码" value="' + esc(dictState.typeKw) + '">' +
            '</div>' +
          '</div>' +
          '<div class="dict-type-list" id="dict-type-list"></div>' +
          '<div class="dict-type-pg" id="dict-type-pg"></div>' +
        '</div>' +
        '<div class="panel dict-right" id="dict-panel">' +
          '<div class="dict-panel-head">' +
            '<h3>字典项</h3>' +
            '<button class="btn-outline" id="dict-btn-new-item">新建字典项</button>' +
          '</div>' +
          '<div class="filter-bar">' +
            '<div class="search-box">' +
              '<svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>' +
              '<input id="dict-kw-q" maxlength="30" placeholder="请输入标签/键值" value="' + esc(dictState.kw) + '">' +
              '<span class="clear-btn" id="dict-clear" title="一键清空" style="display:none">×</span>' +
            '</div>' +
            '<div class="select-box">' +
              '<select id="dict-status-q">' +
                '<option value="">请选择状态</option>' +
                '<option value="on">启用</option>' +
                '<option value="off">停用</option>' +
              '</select>' +
            '</div>' +
            '<div class="filter-spacer"></div>' +
            '<button class="btn-ghost" id="dict-reset">重置</button>' +
            '<button class="btn-ghost" id="dict-query">查询</button>' +
          '</div>' +
          '<div class="panel-body"></div>' +
          '<div class="pagination"></div>' +
        '</div>' +
      '</div>';

    // 选中类型失效时回退到第一个（并回到第 1 页，保证选中项可见）
    var list = filteredDictTypes();
    if (!list.some(function (t) { return t.id === dictState.typeId; })) {
      dictState.typeId = list.length ? list[0].id : null;
      dictState.typePage = 1;
    }

    renderDictTypes();
    renderDictItems();

    bindDictEvents();
  }

  // 左侧类型卡片列表（10 条/页分页）
  function renderDictTypes() {
    var list = filteredDictTypes();
    var pages = Math.max(1, Math.ceil(list.length / 10));
    if (dictState.typePage > pages) dictState.typePage = pages;
    if (dictState.typePage < 1) dictState.typePage = 1;
    var rows = list.slice((dictState.typePage - 1) * 10, dictState.typePage * 10);

    $('dict-type-list').innerHTML = rows.length ? rows.map(function (t) {
      return '<div class="dict-type-card' + (t.id === dictState.typeId ? ' active' : '') + '" data-dtype="' + t.id + '">' +
        '<div class="dict-type-row">' +
          '<span class="dict-type-name">' + esc(t.name) + '</span>' +
          '<span class="dict-tag ' + DICT_CAT[t.cat].cls + '">' + DICT_CAT[t.cat].label + '</span>' +
        '</div>' +
        '<div class="dict-type-meta">' +
          '<span>' + esc(t.code) + '</span>' +
          '<span>' + t.items.length + '项</span>' +
        '</div>' +
      '</div>';
    }).join('') : '<div class="empty-state">' + EMPTY_SVG + '<div class="empty-text">暂无数据</div></div>';

    // 分页条：‹ 1/N ›
    var pg = '';
    if (list.length) {
      pg += '<button data-dtp="prev"' + (dictState.typePage <= 1 ? ' disabled' : '') + '>‹</button>';
      for (var i = 1; i <= pages; i++) {
        pg += '<button data-dtp="' + i + '"' + (i === dictState.typePage ? ' class="active"' : '') + '>' + i + '</button>';
      }
      pg += '<button data-dtp="next"' + (dictState.typePage >= pages ? ' disabled' : '') + '>›</button>';
    }
    $('dict-type-pg').innerHTML = pg;

    // 删除 / 编辑字典类型按钮：无选中类型时置灰
    $('dict-btn-del-type').disabled = !curDictType();
    $('dict-btn-edit-type').disabled = !curDictType();
  }

  // 右侧字典项列表
  function renderDictItems() {
    var t = curDictType();
    var kwInput = $('dict-kw-q');
    var statusSel = $('dict-status-q');
    kwInput.value = dictState.kw;
    statusSel.value = dictState.status;
    statusSel.classList.toggle('placeholder', !statusSel.value);
    $('dict-clear').style.display = kwInput.value ? 'block' : 'none';
    $('dict-btn-new-item').disabled = !t;

    if (!dictPager) {
      dictPager = new Pager(null, {
        total: 0,
        getRows: function (page, size) {
          var list = filteredDictItems();
          return list.slice((page - 1) * size, page * size);
        },
        renderRows: function (rows) {
          return rows.map(function (it) {
            return '<tr>' +
              '<td>' + esc(it.label) + '</td>' +
              '<td>' + esc(it.value) + '</td>' +
              '<td>' + it.sort + '</td>' +
              '<td>' + (it.status === 'on' ? '启用' : '停用') + '</td>' +
              '<td><span class="link-btn" data-diedit="' + it.sort + '">编辑</span>&nbsp;&nbsp;&nbsp;<span class="link-btn" data-didel="' + it.sort + '">删除</span></td>' +
            '</tr>';
          }).join('');
        }
      });
      dictPager._columns = ['标签', '键值', '排序', '状态', '操作'];
      var origGo = dictPager.go.bind(dictPager);
      dictPager.go = function (p) {
        origGo(p);
        dictState.page = this.page;
        dictState.size = this.size;
      };
    }
    dictPager.$el = $('dict-panel');
    dictPager.total = filteredDictItems().length;
    dictPager.page = dictState.page || 1;
    dictPager.size = dictState.size || 10; // 兜底：避免 undefined 导致 totalPages 为 NaN、行数据为空
    dictPager.go(dictPager.page);
  }
  function bindDictEvents() {
    // 左侧类型搜索：输入即筛选（回车等效，重置回第 1 页）
    var typeKw = $('dict-type-kw');
    typeKw.addEventListener('input', function () {
      dictState.typeKw = typeKw.value.trim();
      dictState.typePage = 1;
      var list = filteredDictTypes();
      if (!list.some(function (t) { return t.id === dictState.typeId; })) {
        dictState.typeId = list.length ? list[0].id : null;
      }
      renderDictTypes();
      renderDictItems();
    });
    typeKw.addEventListener('keydown', function (e) { if (e.key === 'Enter') typeKw.blur(); });

    // 类型卡片：点击选中并高亮，右侧加载该类型的字典项
    $('dict-type-list').addEventListener('click', function (e) {
      var card = e.target.closest('[data-dtype]');
      if (!card) return;
      var id = parseInt(card.getAttribute('data-dtype'), 10);
      if (id === dictState.typeId) return;
      dictState.typeId = id;
      dictState.kw = '';        // 切换类型重置右侧筛选
      dictState.status = '';
      dictState.page = 1;
      renderDictTypes();
      renderDictItems();
    });

    // 左侧分页
    $('dict-type-pg').addEventListener('click', function (e) {
      var btn = e.target.closest('button[data-dtp]');
      if (!btn || btn.disabled) return;
      var v = btn.getAttribute('data-dtp');
      dictState.typePage = v === 'prev' ? dictState.typePage - 1 : (v === 'next' ? dictState.typePage + 1 : parseInt(v, 10));
      renderDictTypes();
    });

    $('dict-btn-new-type').onclick=()=>typeForm();
    $('dict-btn-edit-type').onclick=()=>typeForm(curDictType());
    $('dict-btn-del-type').onclick=()=>run(()=>action('remove',curDictType().id));
    $('dict-btn-new-item').onclick=()=>itemForm();
    $('dict-panel').onclick=e=>{
      const edit=e.target.closest('[data-diedit]'),del=e.target.closest('[data-didel]');
      if(edit)itemForm(Number(edit.dataset.diedit));
      if(del)run(async()=>{
        if(!await confirmChange('删除字典项','请确认是否删除当前字典项，删除后不可恢复','确认'))return;
        await saveItems(curDictType().items.filter(i=>i.sort!==Number(del.dataset.didel)));
      });
    };
    function query(){
      dictState.kw=$('dict-kw-q').value.trim();dictState.status=$('dict-status-q').value;
      dictState.page=1;renderDictItems();
    }
    $('dict-kw-q').oninput=e=>$('dict-clear').style.display=e.target.value?'block':'none';
    $('dict-clear').onclick=()=>{$('dict-kw-q').value='';$('dict-clear').style.display='none';$('dict-kw-q').focus()};
    $('dict-kw-q').onkeydown=e=>{if(e.key==='Enter')query()};
    $('dict-query').onclick=query;
    $('dict-reset').onclick=()=>{$('dict-kw-q').value='';$('dict-status-q').value='';query()};
  }
  function typeForm(t){
    pop((t?'编辑':'新建')+'字典类型',form('dictType',input('类型名称','name','text',t?.name)+input('类型编码','dictCode','text',t?.code)+select('字典分类','cat',[['biz','业务'],['sys','内置']])+select('状态','enabled',[[1,'启用'],[0,'停用']]),'确认'));
    if(t){$('dictCode').readOnly=true;$('cat').value=t.cat;$('enabled').value=Number(t.enabled);modal.querySelector('form').dataset.edit=t.id}
  }
  function itemForm(sort){
    const t=curDictType(),item=t.items.find(i=>i.sort===sort),max=t.items.length+(item?0:1);
    pop((item?'编辑':'新建')+'字典项',form('dictItem',input('标签','label','text',item?.label)+input('键值','value','text',item?.value)+input('排序','sort','number',sort||max)+select('状态','status',[['on','启用'],['off','停用']]),'确认'));
    $('sort').min=1;$('sort').max=max;
    if(item){$('value').readOnly=true;$('status').value=item.status;modal.querySelector('form').dataset.edit=item.value}
  }
  async function saveItems(items){
    const t=curDictType();
    await api('update',{kind:'字典',...t,entries:items.map((v,i)=>({...v,sort:i+1})),items:items.map(v=>v.label)});
    modal.close();await refresh();
  }
  async function save(f,d){
    if(f.dataset.form==='dictItem'){
      const items=curDictType().items.filter(i=>i.value!==f.dataset.edit);
      items.splice(Number(d.sort)-1,0,{label:d.label.trim(),value:d.value.trim(),status:d.status});
      await saveItems(items);return;
    }
    const old=types.find(t=>t.id===Number(f.dataset.edit));
    const res=await api(old?'update':'create',{...old,...d,code:d.dictCode,kind:'字典',enabled:d.enabled==='1',entries:old?.items||[],items:(old?.items||[]).map(i=>i.label)});
    dictState.typeId=old?.id||res.id;modal.close();await refresh();
  }
  function render(){
    types=data.字典.map(t=>({...t,code:t.code||('dict_'+t.id),cat:t.cat||'biz',items:t.entries||(t.items||[]).map((label,i)=>({label,value:'item_'+(i+1),sort:i+1,status:'on'}))}));
    renderDictPage();
  }
  return {render,save};
})();
