const papers=(()=>{
  const $=id=>document.getElementById(id);
  const toast=notify;
  let bank=[],outlines=[];
  function load(){
    bank=(data.题目||[]).map(q=>({...q,stem:q.name,status:q.enabled?'on':'off',used:(data.试卷||[]).filter(p=>p.qs.some(it=>it.id===q.id)).length}));
    outlines=(data.大纲||[]).filter(o=>!o.draft&&o.enabled).map(o=>{
      const tree=[];let id=0,level=o.level||1;
      for(const path of o.items||[]){
        const parts=path.split('/');level=Math.max(level,parts.length);let nodes=tree;
        for(const name of parts){
          let hit=nodes.find(n=>n.name===name);
          if(!hit){hit={name,id:++id,children:[]};nodes.push(hit)}nodes=hit.children;
        }
      }
      return {...o,tree,level,status:'on'};
    });
  }
  var composer = null;
  var cpChoice = '';
  var cpSubmitting = false;
  var paperSaving = false;
  var drawer = null;   // 从题库选题抽屉状态
  var qbPager = null;
  var TYPE_ORDER = ['单选', '多选', '判断'];
  var CN_NUMS = ['一', '二', '三'];

  function paperNameExists(name, exceptId) { // 编辑时排除自身
    return data.试卷.some(function (p) { return p.name === name && p.id !== exceptId; });
  }

  function qDisplayOpts(q){return q.options.map((text,i)=>({text,correct:q.right.includes(i)}))}
  function openCreatePaperModal() {
    cpChoice = '';
    document.querySelectorAll('.type-card').forEach(function (c) { c.classList.remove('active'); c.setAttribute('aria-pressed','false'); });
    $('cp-modal').classList.add('show');
  }
  function closeCreatePaperModal() {
    $('cp-modal').classList.remove('show');

    cpSubmitting = false;
  }
  $('cp-modal').addEventListener('click', function (e) {
    var card = e.target.closest('.type-card');
    if (card) {
      cpChoice = card.getAttribute('data-mode');
      document.querySelectorAll('.type-card').forEach(function (c) { c.classList.toggle('active', c === card); c.setAttribute('aria-pressed', String(c === card)); });
      return;
    }
    if (e.target === this) closeCreatePaperModal(); // 关闭：停留试卷列表页
  });
  $('cp-close').addEventListener('click', closeCreatePaperModal);
  $('cp-cancel').addEventListener('click', function () { // 取消：清空选择
    cpChoice = '';
    document.querySelectorAll('.type-card').forEach(function (c) { c.classList.remove('active'); c.setAttribute('aria-pressed','false'); });
    closeCreatePaperModal();
  });

  $('cp-ok').onclick=()=>{if(!cpChoice){toast('请选择组卷方式');return}closeCreatePaperModal();openComposer(cpChoice)};
  function openComposer(mode) {
    composer = {
      mode: mode, // smart | manual
      name: '',
      outline: '',
      checked: {}, // 分类树勾选状态 { nodeId: true }
      cfg: { '单选': { num: 0, score: 0 }, '多选': { num: 0, score: 0 }, '判断': { num: 0, score: 0 } },
      questions: [], // 题目 id 列表（单选→多选→判断 分组）
      status: 'on',
      dirty: false
    };
    renderComposer();
  }
  function exitComposer() { composer = null; admin(); }

  /* ---- 编辑试卷：复用组卷页，带出已有数据 ---- */

  function openComposerEdit(id){
    const p=data.试卷.find(r=>r.id===id);openComposer(p.buildMode||'manual');
    Object.assign(composer,{editId:id,name:p.name,outline:p.outline||'',status:p.enabled?'on':'off',checked:p.checked||{},questions:p.qs.map(q=>q.id)});
    TYPE_ORDER.forEach(t=>composer.cfg[t].score=p.scores?.[t]||p.qs.find(q=>q.type===t)?.points||0);
    syncCfgNums();renderComposer();
  }
  function composerOutline() {
    return outlines.find(function (r) { return r.name === composer.outline; }) || null;
  }
  function composerTree() { var it = composerOutline(); return it && it.tree ? it.tree : []; }
  function composerLevel() { var it = composerOutline(); return it ? it.level : 0; }
  function eachLeaf(nodes, path, depth, inherited, level, cb) {
    nodes.forEach(function (n) {
      var p = path ? path + '/' + n.name : n.name;
      var inc = inherited || !!composer.checked[n.id];
      if (depth === level) { if (inc) cb(p); }
      else if (n.children.length) eachLeaf(n.children, p, depth + 1, inc, level, cb);
    });
  }
  function checkedLeafSet() { // 勾选节点（含其子级末级分类）
    var s = {};
    if (!composer.outline) return s;
    eachLeaf(composerTree(), '', 1, false, composerLevel(), function (p) { s[p] = true; });
    return s;
  }
  function hasCheckedDesc(n) {
    if (composer.checked[n.id]) return true;
    return n.children.some(hasCheckedDesc);
  }

  function composerPool(){
    const paths=checkedLeafSet();
    return bank.filter(q=>q.enabled&&questionLinks(q).some(l=>l.outline===composer.outline&&paths[l.category]));
  }
  function typeMax(t) { return composerPool().filter(function (q) { return q.type === t; }).length; }
  function typeCount(t) { return composer.questions.filter(function (id) { var q = findQ(id); return q && q.type === t; }).length; }
  function findQ(id) { return bank.find(function (r) { return r.id === id; }) || null; }
  function totalScore() {
    return TYPE_ORDER.reduce(function (s, t) { return s + composer.cfg[t].num * composer.cfg[t].score; }, 0);
  }
  function syncCfgNums() { // 题数与实际题目数联动
    TYPE_ORDER.forEach(function (t) { composer.cfg[t].num = typeCount(t); });
  }

  function renderComposer() {
    var isSmart = composer.mode === 'smart';
    var el = $('content');el.className='outline-ui';
    var tree = composerTree();
    var summary = '';
    for (var i = 0; i < tree.length; i++) {
      if (hasCheckedDesc(tree[i])) { summary = tree[i].name; break; }
    }

    function cfgRow(t) {
      var c = composer.cfg[t];
      var maxHtml = isSmart ? '<span class="cfg-max">/ ' + typeMax(t) + '</span>' : '';
      return '<div class="cfg-line">' +
        '<span class="cfg-name">' + t + '：</span>' +
        '<span class="cfg-label">题数</span>' +
        '<input class="cfg-input" data-tnum="' + t + '" value="' + c.num + '"' + (isSmart ? '' : ' readonly') + '>' +
        maxHtml +
        '<span class="cfg-label" style="margin-left:auto">分数</span>' +
        '<input class="cfg-input" data-tscore="' + t + '" value="' + c.score + '">' +
      '</div>';
    }
    function catNode(n, depth) {
      var checked = !!composer.checked[n.id];
      var allKids = n.children.length && n.children.every(function (c) { return composer.checked[c.id] || hasCheckedDesc(c) && c.children.every(function (x) { return composer.checked[x.id]; }); });
      return '<div class="cat-node" style="padding-left:' + (depth * 18) + 'px">' +
        '<input type="checkbox" data-cid="' + n.id + '"' + (checked ? ' checked' : '') + '>' +
        '<span>' + esc(n.name) + '</span>' +
      '</div>' + n.children.map(function (c) { return catNode(c, depth + 1); }).join('');
    }

    el.innerHTML =
      '<div class="panel editor-panel">' +
        '<div class="editor-header">' +
          '<span class="back-btn" id="cp-back"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg>返回</span>' +
          '<span class="editor-title">' + (composer.editId ? '编辑试卷' : (isSmart ? '智能抽题' : '手动选题')) + '</span>' +
          '<div class="spacer"></div>' +
          '<button class="btn-outline" id="cp-switch">' + (isSmart ? '切换至手动选题' : '切换至智能抽题') + '</button>' +
          '<button class="btn-outline" id="cp-preview">预览</button>' +
          '<button class="btn-outline" id="cp-save">保存为草稿</button>' +
          '<button class="btn-publish" id="cp-publish">发布</button>' +
        '</div>' +
        '<div class="cp-body">' +
          '<div class="cp-left">' +
            '<div class="cp-left-head"><h4>' + (isSmart ? '抽题配置' : '选题配置') + '</h4>' +
              '<button class="btn-ghost" id="cp-start">' + (isSmart ? '开始抽题' : '手动选题') + '</button></div>' +
            '<div class="cp-row" id="row-cp-name">' +
              '<div class="cp-label">试卷名称：<span class="req">*</span></div>' +
              '<div class="cp-field"><input class="cp-input" id="cp-name" maxlength="30" placeholder="请输入试卷名称" value="' + esc(composer.name) + '">' +
                '<div class="cp-err">请输入试卷名称</div></div>' +
            '</div>' +
            '<div class="cp-row" id="row-cp-outline">' +
              '<div class="cp-label">关联大纲：<span class="req">*</span></div>' +
              '<div class="cp-field cp-select"><div class="select-box"><select id="cp-outline">' +
                '<option value="">请选择关联大纲</option>' +
                outlines.filter(function (r) { return r.status === 'on'; })
                  .map(function (r) { return '<option value="' + esc(r.name) + '"' + (r.name === composer.outline ? ' selected' : '') + '>' + esc(r.name) + '</option>'; }).join('') +
              '</select></div><div class="cp-err">请选择关联大纲</div></div>' +
            '</div>' +
            '<div class="cp-row align-top" id="row-cp-cat">' +
              '<div class="cp-label">分类范围：<span class="req">*</span></div>' +
              '<div class="cp-field">' +
                '<div class="cp-input" id="cp-cat-box" style="color:' + (summary ? 'var(--text-main)' : 'var(--text-placeholder)') + ';cursor:pointer">' + (summary ? esc(summary) : '请选择分类范围') + '</div>' +
                '<div class="cat-tree' + (tree.length ? '' : ' hidden') + '" id="cp-cat-tree">' +
                  (tree.length ? tree.map(function (n) { return catNode(n, 0); }).join('') : '<div style="font-size:12px;color:var(--text-placeholder)">请先选择关联大纲</div>') +
                '</div>' +
                '<div class="cp-err">请选择分类范围</div>' +
              '</div>' +
            '</div>' +
            TYPE_ORDER.map(cfgRow).join('') +
            '<div class="cp-row" id="row-cp-cfg"><div class="cp-label"></div><div class="cp-field"><div class="cp-err"></div></div></div>' +
            '<div class="cp-row">' +
              '<div class="cp-label">总分：</div>' +
              '<div class="cp-field"><input class="cp-input" id="cp-total" readonly value="' + totalScore() + '"></div>' +
            '</div>' +
            '<div class="cp-row">' +
              '<div class="cp-label">状态：<span class="req">*</span></div>' +
              '<div class="cp-field"><div class="qe-status-labels" style="padding-top:4px">' +
                '<label><input type="radio" name="cp-status" value="on"' + (composer.status === 'on' ? ' checked' : '') + '>启用</label>' +
                '<label><input type="radio" name="cp-status" value="off"' + (composer.status === 'off' ? ' checked' : '') + '>停用</label>' +
              '</div></div>' +
            '</div>' +
          '</div>' +
          '<div class="cp-right" id="cp-right"></div>' +
        '</div>' +
      '</div>';

    renderComposerRight();
    bindComposerEvents();
  }

  function renderComposerRight() {
    var box = $('cp-right');
    if (!composer.questions.length) {
      box.innerHTML = '<div class="pp-empty"><div class="empty-state">' + EMPTY_SVG + '<div class="empty-text">暂无数据</div></div></div>';
      return;
    }
    var counts = {};
    TYPE_ORDER.forEach(function (t) { counts[t] = typeCount(t); });
    var html =
      '<div class="pp-head">' +
        '<span class="pp-title" title="' + esc(composer.name) + '">' + esc(composer.name || '未命名试卷') + '</span>' +
        '<span class="pp-meta">总分：' + totalScore() + '分</span>' +
        '<span class="pp-meta">题数：' + composer.questions.length + '题</span>' +
        '<div class="spacer"></div>' +
        '<button class="btn-ghost" id="cp-add">补题</button>' +
      '</div>';
    TYPE_ORDER.forEach(function (t, gi) {
      var ids = composer.questions.filter(function (id) { var q = findQ(id); return q && q.type === t; });
      if (!ids.length) return;
      html += '<div class="pp-group-head">' + CN_NUMS[gi] + '、' + t + '题' +
        '<span class="pp-sub">' + counts[t] + '题 · 每题' + composer.cfg[t].score + '分 · 共' + (counts[t] * composer.cfg[t].score) + '分</span></div>';
      html += ids.map(function (id, i) {
        var q = findQ(id);
        if (!q) return '';
        var opts = qDisplayOpts(q).map(function (o) { return esc(o.text); }).join('　');
        return '<div class="pp-q">' +
          '<div class="pp-main">' +
            '<div class="pp-stem">' + (i + 1) + '.' + esc(q.stem) + '</div>' +
            '<div class="pp-opts">' + opts + '</div>' +
          '</div>' +
          '<div class="pp-acts">' +
            '<span class="link-btn" data-swap="' + id + '">换题</span>' +
            '<span class="link-btn danger" data-qdel="' + id + '">删除</span>' +
          '</div>' +
        '</div>';
      }).join('');
    });
    box.innerHTML = html;
  }

  function cpClearErr(rowId) {
    var row = $(rowId);
    if (row) row.classList.remove('err');
  }
  function cpErr(rowId, msg) {
    var row = $(rowId);
    if (!row) return;
    row.classList.add('err');
    var el = row.querySelector('.cp-err');
    if (el && msg) el.textContent = msg;
  }

  function bindComposerEvents() {
    $('cp-name').addEventListener('input', function () {
      composer.name = this.value;
      cpClearErr('row-cp-name');
      composer.dirty = true;
      var t = $('cp-right').querySelector('.pp-title');
      if (t) t.textContent = this.value || '未命名试卷';
    });
    $('cp-outline').addEventListener('change', function () {
      composer.outline = this.value;
      composer.checked = {};
      composer.questions = []; // 切换大纲清空已选分类范围与已抽题目
      TYPE_ORDER.forEach(function (t) { composer.cfg[t].num = 0; });
      composer.dirty = true;
      renderComposer();
    });

    // 分类范围：父级勾选联动全选子级（勾选状态存 checked，渲染时继承向下）
    $('cp-cat-box').addEventListener('click', function () {
      if (composerTree().length) $('cp-cat-tree').classList.toggle('hidden');
    });
    $('cp-cat-tree').addEventListener('change', function (e) {
      var input = e.target.closest('input[data-cid]');
      if (!input) return;
      var cid = parseInt(input.getAttribute('data-cid'), 10);
      var val = input.checked;
      (function setAll(nodes) {
        nodes.forEach(function (n) {
          composer.checked[n.id] = val; // 父级勾选联动全选子级
          setAll(n.children);
        });
      })(findTreeNode(composerTree(), cid) ? findTreeNode(composerTree(), cid).children : []);
      composer.checked[cid] = val;
      cpClearErr('row-cp-cat');
      composer.dirty = true;
      renderComposer();
    });

    // 题型配置：仅正整数，总分实时更新
    document.querySelectorAll('.cfg-input').forEach(function (input) {
      input.addEventListener('input', function () {
        var v = this.value.replace(/\D/g, ''); // 仅正整数
        if (this.value !== v) this.value = v;
        if (input.hasAttribute('data-tnum')) composer.cfg[input.getAttribute('data-tnum')].num = parseInt(v || '0', 10);
        else composer.cfg[input.getAttribute('data-tscore')].score = parseInt(v || '0', 10);
        $('cp-total').value = totalScore();
        cpClearErr('row-cp-cfg');
        composer.dirty = true;
        renderComposerRight();
      });
    });

    // 状态
    document.querySelectorAll('input[name="cp-status"]').forEach(function (radio) {
      radio.addEventListener('change', function () { composer.status = this.value; composer.dirty = true; });
    });

    // 开始抽题 / 手动选题
    $('cp-start').addEventListener('click', function () {
      if (composer.mode === 'manual') { openQbankDrawer(); return; }
      if (!validateComposerStart()) return;
      if (composer.questions.length) {
        pcConfirm('重新抽题将替换当前内容，请确认是否重新抽题', function () { drawPool(); });
      } else {
        drawPool();
      }
    });

    // 右侧操作（换题 / 删除 / 补题）
    $('cp-right').addEventListener('click', function (e) {
      if (e.target.closest('#cp-add')) { openQbankDrawer(); return; }
      var swap = e.target.closest('[data-swap]');
      if (swap) {
        var qid = parseInt(swap.getAttribute('data-swap'), 10);
        var q = findQ(qid);
        var inPaper = {}; composer.questions.forEach(function (id) { inPaper[id] = true; });
        var candidates = composerPool().filter(function (x) { return x.type === q.type && !inPaper[x.id]; });
        if (!candidates.length) { toast('题库中无更多可替换题目', 'warn'); return; }
        var pick = candidates[Math.floor(Math.random() * candidates.length)];
        composer.questions[composer.questions.indexOf(qid)] = pick.id; // 随机换一道同题型题
        composer.dirty = true;
        renderComposerRight();
        toast('换题成功', 'info');
        return;
      }
      var del = e.target.closest('[data-qdel]');
      if (del) {
        var did = parseInt(del.getAttribute('data-qdel'), 10);
        composer.questions.splice(composer.questions.indexOf(did), 1);
        syncCfgNums(); // 题数、总分联动更新
        composer.dirty = true;
        renderComposer();
      }
    });

    // 顶部按钮
    $('cp-back').addEventListener('click', function () {
      if (composer.questions.length || composer.dirty) {
        pcConfirm('当前内容未保存，请确认是否退出', function () { exitComposer(); });
      } else {
        exitComposer();
      }
    });
    $('cp-switch').addEventListener('click', function () { // 互切：配置与已抽题目带入
      syncCfgNums();
      composer.mode = composer.mode === 'smart' ? 'manual' : 'smart';
      renderComposer();
    });
    $('cp-preview').addEventListener('click', function () {
      composer.name = $('cp-name').value.trim();
      if (!composer.name || paperNameExists(composer.name, composer.editId)) {
        cpErr('row-cp-name', !composer.name ? '请输入试卷名称' : '试卷名称已存在');
        return;
      }
      if (!composer.questions.length) { toast('请先完成抽题', 'warn'); return; }

      renderPaperPreview();

    });
    $('cp-save').addEventListener('click', function () { saveComposer(true); });
    $('cp-publish').addEventListener('click', function () { saveComposer(false); });
  }

  function findTreeNode(nodes, id) {
    for (var i = 0; i < nodes.length; i++) {
      if (nodes[i].id === id) return nodes[i];
      var hit = findTreeNode(nodes[i].children, id);
      if (hit) return hit;
    }
    return null;
  }

  function validateComposerStart() {
    ['row-cp-name', 'row-cp-outline', 'row-cp-cat', 'row-cp-cfg'].forEach(cpClearErr);
    composer.name = $('cp-name').value.trim(); // 首尾空格自动过滤
    var ok = true;
    if (!composer.name) { cpErr('row-cp-name', '请输入试卷名称'); ok = false; }
    else if (paperNameExists(composer.name, composer.editId)) { cpErr('row-cp-name', '试卷名称已存在'); ok = false; }
    if (!composer.outline) { cpErr('row-cp-outline', '请选择关联大纲'); ok = false; }
    if (!Object.keys(checkedLeafSet()).length) { cpErr('row-cp-cat', '请选择分类范围'); ok = false; }
    var any = TYPE_ORDER.some(function (t) { return composer.cfg[t].num > 0; });
    if (!any) {
      cpErr('row-cp-cfg', '请至少设置一种题型的抽题数量'); ok = false;
    } else {
      for (var i = 0; i < TYPE_ORDER.length; i++) {
        var t = TYPE_ORDER[i], c = composer.cfg[t];
        if (c.num > 0 && c.score <= 0) { cpErr('row-cp-cfg', '请设置' + t + '题的分值'); ok = false; break; }
        var max = typeMax(t);
        if (c.num > max) { cpErr('row-cp-cfg', '该题型题库仅剩' + max + '题，请调整抽题数量'); ok = false; break; }
      }
    }
    return ok;
  }

  function drawPool() { // 按分类范围与各题型题数随机抽取
    var pool = composerPool();
    var picked = [];
    TYPE_ORDER.forEach(function (t) {
      var n = composer.cfg[t].num;
      if (n <= 0) return;
      var ids = pool.filter(function (q) { return q.type === t; }).map(function (q) { return q.id; });
      for (var i = ids.length - 1; i > 0; i--) { // 洗牌
        var j = Math.floor(Math.random() * (i + 1));
        var tmp = ids[i]; ids[i] = ids[j]; ids[j] = tmp;
      }
      picked = picked.concat(ids.slice(0, n));
    });
    composer.questions = picked;
    composer.dirty = true;
    renderComposer();
    toast('抽题成功，共 ' + picked.length + ' 题', 'info');
  }

  function saveComposer(asDraft) {
    if (paperSaving) return;
    ['row-cp-name', 'row-cp-cfg'].forEach(cpClearErr);
    composer.name = $('cp-name').value.trim();
    if (!composer.name) { cpErr('row-cp-name', '请输入试卷名称'); return; }
    if (paperNameExists(composer.name, composer.editId)) { cpErr('row-cp-name', '试卷名称已存在'); return; }
    if (!composer.questions.length) { toast('请先完成抽题', 'warn'); return; }
    var bad = TYPE_ORDER.some(function (t) { return composer.cfg[t].num > 0 && composer.cfg[t].score <= 0; });
    if (bad) { cpErr('row-cp-cfg', '请设置题型分值'); return; }


    const save=async()=>{
      if(paperSaving)return;paperSaving=true;root.inert=true;
      try{
        const scores=Object.fromEntries(TYPE_ORDER.map(t=>[t,composer.cfg[t].score]));
        await api(composer.editId?'update':'create',{kind:'试卷',id:composer.editId,name:composer.name,ids:composer.questions,
          points:1,scores,enabled:composer.status==='on',draft:asDraft,outline:composer.outline,checked:composer.checked,buildMode:composer.mode});
        composer=null;await refresh();notify(asDraft?'草稿已保存':'发布成功');
      }catch(e){notify(e.message)}finally{paperSaving=false;root.inert=false}
    };
    if(asDraft)save();else pcConfirm('发布后试卷可被考试引用，请确认是否发布',save);
  }
  function renderPaperPreview(){
    recordDetail({name:composer.name,qs:composer.questions.map(id=>{const q=findQ(id);return {...q,points:composer.cfg[q.type].score}})});
  }
  async function pcConfirm(message,accept){if(await confirmChange('确认',message,'确认'))await accept()}
  function openQbankDrawer() {
    drawer = { kw: '', type: '', checked: {} };
    $('qb-kw').value = '';
    $('qb-type').value = '';
    $('qb-type').classList.add('placeholder');
    $('qbank-drawer').classList.add('show');
    if (!qbPager) {
      qbPager = new Pager(null, {
        total: 0,
        getRows: function (page, size) { return qbankPool().slice((page - 1) * size, page * size); },
        renderRows: function (rows) {
          return rows.map(function (q) {
            var picked = !!drawer.checked[q.id];
            return '<tr class="qb-tr' + (picked ? ' picked' : '') + '" data-qid="' + q.id + '">' +
              '<td style="width:36px"><input type="checkbox"' + (picked ? ' checked' : '') + '></td>' +
              '<td><span class="tag ' + (q.type === '单选' ? 'blue' : q.type === '多选' ? 'gray' : 'green') + '" style="margin-right:8px">' + q.type + '</span>' +
                '<span class="qb-stem">' + esc(q.stem) + '</span>' +
                '<div class="qb-meta">使用' + q.used + '次</div></td>' +
            '</tr>';
          }).join('');
        }
      });
      qbPager._columns = [''];
    }
    refreshQbank();
  }
  function qbankPool() {
    var inPaper = {};
    composer.questions.forEach(function (id) { inPaper[id] = true; });
    return bank.filter(function (q) {
      return q.status === 'on' && !inPaper[q.id] &&
        (!drawer.type || q.type === drawer.type) &&
        (!drawer.kw || q.stem.toLowerCase().indexOf(drawer.kw.toLowerCase()) !== -1);
    });
  }
  function refreshQbank() {
    var pool = qbankPool();
    // 已不在池中的勾选（被筛选掉）仍保留勾选状态，提交时按 id 加入
    qbPager.$el = $('qb-panel');
    qbPager.total = pool.length;
    qbPager.page = 1;
    qbPager.refresh();
    var picked = Object.keys(drawer.checked).filter(function (k) { return drawer.checked[k]; });
    $('qb-count').innerHTML = '已选 <b>' + picked.length + '</b> 题';
  }
  function closeQbankDrawer() { $('qbank-drawer').classList.remove('show'); drawer = null; }
  $('qb-close').addEventListener('click', closeQbankDrawer);
  $('qb-cancel').addEventListener('click', closeQbankDrawer);
  $('qbank-drawer').addEventListener('click', function (e) {
    if (e.target === this) { closeQbankDrawer(); return; }
    var row = e.target.closest('.qb-tr');
    if (!row || !drawer) return;
    var qid = parseInt(row.getAttribute('data-qid'), 10);
    drawer.checked[qid] = !drawer.checked[qid];
    row.classList.toggle('picked', drawer.checked[qid]);
    row.querySelector('input').checked = drawer.checked[qid];
    var picked = Object.keys(drawer.checked).filter(function (k) { return drawer.checked[k]; });
    $('qb-count').innerHTML = '已选 <b>' + picked.length + '</b> 题';
  });
  $('qb-type').addEventListener('change', function () {
    if (!drawer) return;
    this.classList.toggle('placeholder', !this.value);
    drawer.type = this.value;
    refreshQbank();
  });
  $('qb-kw').addEventListener('input', function () {
    if (!drawer) return;
    drawer.kw = this.value.trim();
    refreshQbank();
  });
  $('qb-ok').addEventListener('click', function () {
    if (!drawer) return;
    var picked = Object.keys(drawer.checked).filter(function (k) { return drawer.checked[k]; }).map(Number);
    if (!picked.length) { toast('请先勾选题目', 'warn'); return; }
    picked.forEach(function (id) { composer.questions.push(id); }); // 加入试卷末尾对应题型分组
    syncCfgNums(); // 题数、总分联动更新
    composer.dirty = true;
    closeQbankDrawer();
    renderComposer();
    toast('已加入 ' + picked.length + ' 题到试卷', 'info');
  });

  return {open(row){load();if(row)openComposerEdit(row.id);else openCreatePaperModal()}};
})();
