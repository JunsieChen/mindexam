const outline = (() => {
  const $ = id => document.getElementById(id);
  const toast = notify;
  let nextId = 0;
  const mkNode = name => ({id: ++nextId, name, children: []});
  let createLevel, createSubmitting = false, editor, editorSubmitting = false;

  async function apiCreateSyllabus(name,level) {
    try {
      const row={name,level,tree:[],draft:true,enabled:true,items:[]};
      const {id}=await api('create',{kind:'大纲',...row});
      data.大纲.push({...row,id});
      return {code:'OK',id};
    } catch(error) {
      if(error.message==='名称已存在')return {code:'DUPLICATED'};
      throw error;
    }
  }
  function nameErr(msg) {
    var f = $('f-cname');
    if (msg) { f.classList.add('err'); $('create-name-err').textContent = msg; }
    else f.classList.remove('err');
  }
  function levelErr(msg) {
    var f = $('f-level');
    if (msg) { f.classList.add('err'); $('level-err').textContent = msg; }
    else f.classList.remove('err');
  }
  function setCreateSubmitting(on) {
    createSubmitting = on;
    $('create-modal').inert=on;
    var btn = $('create-ok');
    btn.disabled = on;
    btn.innerHTML = on ? '<span class="spinner"></span><span>加载中…</span>' : '确认';
  }
  function resetCreateForm() {
    $('create-name').value = '';
    nameErr(''); levelErr('');
    createLevel = null;
    document.querySelectorAll('#level-options .level-opt').forEach(function (b) { b.classList.remove('selected'); });
    setCreateSubmitting(false);
  }
  function closeCreateModal() { $('create-modal').classList.remove('show'); }

  function openCreateModal() {
    resetCreateForm();
    $('create-modal').classList.add('show');
    $('create-name').focus();
  }

  // 大纲层级：单选，默认未选中
  document.querySelectorAll('#level-options .level-opt').forEach(function (btn) {
    btn.addEventListener('click', function () {
      document.querySelectorAll('#level-options .level-opt').forEach(function (b) { b.classList.remove('selected'); });
      btn.classList.add('selected');
      createLevel = parseInt(btn.getAttribute('data-level'), 10);
      levelErr('');
    });
  });
  $('create-name').addEventListener('focus', function () { nameErr(''); });

  $('create-close').addEventListener('click', closeCreateModal);  // 关闭：停留列表页
  $('create-cancel').addEventListener('click', function () {      // 取消：清空表单并关闭
    resetCreateForm();
    closeCreateModal();
  });
  $('create-modal').addEventListener('click', function (e) { if (e.target === this) closeCreateModal(); });

  $('create-ok').addEventListener('click', function () {
    if (createSubmitting) return; // 防重复提交
    var ok = true;
    var name = $('create-name').value.trim();
    if (!name)              { nameErr('请输入大纲名称'); ok = false; }
    else if (name.length > 30) { nameErr('大纲名称不能超过30个字符'); ok = false; }
    if (!createLevel)       { levelErr('请选择大纲层级'); ok = false; }
    if (!ok) return; // 校验失败：提示错误信息，弹窗不关闭

    setCreateSubmitting(true);
    apiCreateSyllabus(name, createLevel)
      .then(function (res) {
        if (res.code === 'OK') {
          resetCreateForm();
          closeCreateModal();
          toast('大纲创建成功', 'info');
          openEditor(res.id); // 校验通过 → 进入新增（编辑）页面
        } else if (res.code === 'DUPLICATED') {
          nameErr('大纲名称已存在'); // 弹窗保持打开，已输入内容不丢失
          setCreateSubmitting(false);
        }
      })
      .catch(function () {
        toast('网络异常，请稍后重试', 'error'); // 弹窗保持打开，内容不丢失
        setCreateSubmitting(false);
      });
  });
  function cloneTree(tree) { return JSON.parse(JSON.stringify(tree)); }
  function countNodes(nodes) {
    return nodes.reduce(function (n, x) { return n + 1 + countNodes(x.children); }, 0);
  }
  function findNode(nodes, id) {
    for (var i = 0; i < nodes.length; i++) {
      if (nodes[i].id === id) return nodes[i];
      var hit = findNode(nodes[i].children, id);
      if (hit) return hit;
    }
    return null;
  }
  function pathOf(nodes, id, stack) {
    for (var i = 0; i < nodes.length; i++) {
      var next = stack.concat([nodes[i]]);
      if (nodes[i].id === id) return next;
      var hit = pathOf(nodes[i].children, id, next);
      if (hit) return hit;
    }
    return null;
  }
  function removeFromTree(nodes, id) {
    var idx = nodes.findIndex(function (n) { return n.id === id; });
    if (idx !== -1) { nodes.splice(idx, 1); return true; }
    return nodes.some(function (n) { return removeFromTree(n.children, id); });
  }
  function isExpanded(id) {
    return editor.collapseAll ? !!editor.expanded[id] : editor.expanded[id] !== false;
  }

  function openEditor(id) {
    const item=data.大纲.find(row=>row.id===id);
    const tree=cloneTree(item.tree||[]);
    let level=item.level||1;
    if(!item.tree) {
      for(const path of item.items||[]) {
        let nodes=tree;
        const names=path.split('/').map(name=>name.trim());
        level=Math.max(level,names.length);
        for(const name of names) {
          let node=nodes.find(n=>n.name===name);
          if(!node){node=mkNode(name);nodes.push(node)}
          nodes=node.children;
        }
      }
    }
    function hydrate(nodes,path) {
      for(const node of nodes){
        nextId=Math.max(nextId,node.id);
        const branch=[...path,node.name];
        node.questions=(data.题目||[]).filter(q=>questionLinks(q).some(l=>l.outline===item.name&&l.category===branch.join('/'))).length;
        hydrate(node.children,branch);
      }
    }
    hydrate(tree,[]);
    editor={id,name:item.name,level,status:item.enabled===false?'off':'on',tree,dirty:false,
      expanded:{},collapseAll:false,selectedId:null,mode:'empty',addCtx:null,searchKW:''};
    renderEditorPage();
  }
  function goBackToList(){editor=null;refresh().catch(e=>notify(e.message))}
  async function persist(publish=false){
    const row=data.大纲.find(r=>r.id===editor.id);
    const changes={tree:editor.tree,level:editor.level,enabled:editor.status==='on'};
    await api('update',{...row,...changes,kind:'大纲',publish});
    Object.assign(row,{tree:cloneTree(editor.tree),level:editor.level});
  }
  function renderEditorPage() {
    const el=$('content');
    el.className='outline-ui';
    el.innerHTML =
      '<div class="panel editor-panel">' +
        '<div class="editor-header">' +
          '<span class="back-btn" id="ed-back"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="15 18 9 12 15 6"/></svg>返回</span>' +
          '<span class="editor-title" title="' + esc(editor.name) + '">' + esc(editor.name) + '</span>' +
          '<div class="spacer"></div>' +
          '<button class="btn-publish" id="ed-publish">发布</button>' +
        '</div>' +
        '<div class="editor-body">' +
          '<div class="editor-left">' +
            '<div class="ed-left-head">' +
              '<span class="ed-left-title">大纲结构</span>' +
              '<span class="ed-left-desc">' + editor.level + '级结构，最末级可挂题目</span>' +
              '<button class="btn-ghost" id="ed-add1">新增一级</button>' +
            '</div>' +
            '<div class="ed-search">' +
              '<div class="search-box">' +
                '<svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>' +
                '<input id="ed-search-input" maxlength="30" placeholder="请输入名称">' +
              '</div>' +
              '<span class="ed-toggle" id="ed-toggle">收起</span>' +
            '</div>' +
            '<div class="ed-tree" id="ed-tree"></div>' +
            '<div class="ed-status">' +
              '<span><span class="req">*</span>状态：</span>' +
              '<label><input type="radio" name="ed-status" value="on" ' + (editor.status === 'on' ? 'checked' : '') + '>启用</label>' +
              '<label><input type="radio" name="ed-status" value="off" ' + (editor.status === 'off' ? 'checked' : '') + '>停用</label>' +
            '</div>' +
          '</div>' +
          '<div class="editor-right" id="ed-right"></div>' +
        '</div>' +
      '</div>';

    // 顶部标题区
    // 返回：仅当名称「未保存」（右侧正处于新增/编辑表单）时二次确认；
    // 已点过确认的分类属于草稿暂存，返回时自动保存为草稿，不丢失、发布后才被引用
    $('ed-back').addEventListener('click', function () {
      if (editor.mode === 'add' || editor.mode === 'edit') {
        $('back-modal').classList.add('show'); // 存在未保存的分类名称 → 二次确认
      } else if (editor.dirty) {

        toast('已暂存为草稿，发布后生效', 'info');
        goBackToList();
      } else {
        goBackToList();
      }
    });
    $('ed-publish').addEventListener('click', function () {
      if (editorSubmitting) return;
      $('publish-modal').classList.add('show');
    });

    // 左侧操作
    $('ed-add1').addEventListener('click', function () {
      editor.mode = 'add';
      editor.addCtx = { parentId: null, level: 1 }; // 创建一级节点
      renderEditorRight();
    });
    $('ed-search-input').addEventListener('input', function () {
      editor.searchKW = this.value.trim();
      renderEditorTree(true);
    });
    $('ed-toggle').addEventListener('click', function () {
      editor.expanded={};
      editor.collapseAll = !editor.collapseAll;
      this.textContent = editor.collapseAll ? '展开' : '收起';
      renderEditorTree(false);
    });
    $('ed-tree').addEventListener('click', function (e) {
      var arrow = e.target.closest('.arrow:not(.ph)');
      if (arrow) {
        var tid = parseInt(arrow.getAttribute('data-toggle'), 10);
        editor.expanded[tid] = !isExpanded(tid);
        renderEditorTree(false);
        return;
      }
      var row = e.target.closest('.tree-row');
      if (row) {
        editor.selectedId = parseInt(row.getAttribute('data-id'), 10);
        editor.mode = 'view';
        renderEditorTree(false);
        renderEditorRight();
      }
    });
    document.querySelectorAll('input[name="ed-status"]').forEach(function (radio) {
      radio.addEventListener('change', function () {
        editor.status = this.value; // 状态随发布生效，暂存不改变列表状态
      });
    });

    // 发布按钮：至少存在 1 个分类才可点击
    updatePublishBtn();
    renderEditorTree(false);
    renderEditorRight();
  }

  function updatePublishBtn() {
    var btn = $('ed-publish');
    var empty = countNodes(editor.tree) === 0;
    btn.disabled = empty || editorSubmitting;
    btn.title = empty ? '当前大纲结构至少存在1个分类后可发布' : '';
  }

  /* ---- 左侧结构树 ---- */
  function renderEditorTree(scrollToHit) {
    var box = $('ed-tree');
    if (editor.searchKW) {
      var found = null;
      (function search(nodes) {
        for (var i = 0; i < nodes.length; i++) {
          if (nodes[i].name.toLowerCase().indexOf(editor.searchKW.toLowerCase()) !== -1) { found = nodes[i]; return true; }
          if (search(nodes[i].children)) return true;
        }
        return false;
      })(editor.tree);
      if (!found) {
        box.innerHTML = '<div class="tree-empty">暂无匹配数据</div>';
        return;
      }
      editor._hitId = found.id;
      pathOf(editor.tree,found.id,[]).slice(0,-1).forEach(n=>editor.expanded[n.id]=true);
    } else {
      editor._hitId = null;
    }

    if (countNodes(editor.tree) === 0) {
      box.innerHTML = '<div class="tree-empty">暂无分类，点击「新增一级」开始创建</div>';
      return;
    }

    var html = '';
    (function walk(nodes, depth) {
      nodes.forEach(function (n) {
        var isLeaf = depth === editor.level;
        var expanded = isExpanded(n.id);
        var arrow = isLeaf
          ? '<span class="arrow ph">▾</span>'
          : '<span class="arrow" data-toggle="' + n.id + '">' + (expanded ? '▾' : '▸') + '</span>';
        var badge = isLeaf
          ? '<span class="q-badge' + (n.questions ? '' : ' zero') + '">' + (n.questions || 0) + '</span>'
          : '';
        var cls = 'tree-row';
        if (editor.selectedId === n.id && (editor.mode === 'view' || editor.mode === 'edit')) cls += ' selected';
        if (editor._hitId === n.id) cls += ' search-hit';
        html += '<div class="' + cls + '" data-id="' + n.id + '">' +
                  '<div class="tree-line" style="padding-left:' + ((depth - 1) * 18 + 4) + 'px">' +
                    arrow +
                    '<span class="node-name" title="' + esc(n.name) + '">' + esc(n.name) + '</span>' +
                    badge +
                  '</div>' +
                '</div>';
        if (n.children.length && expanded) walk(n.children, depth + 1);
      });
    })(editor.tree, 1);
    box.innerHTML = html;

    // 搜索定位：首个匹配节点滚动至可视区域
    if (scrollToHit && editor._hitId) {
      var hitRow = box.querySelector('.tree-row.search-hit');
      if (hitRow) hitRow.scrollIntoView({ block: 'center' });
    }
  }

  /* ---- 右侧分类编辑区 ---- */
  function renderEditorRight() {
    var right = $('ed-right');
    if (editor.mode === 'empty' || !editor.selectedId && editor.mode === 'view') {
      right.innerHTML = '<div class="ed-right-empty">请在左侧选择一个大纲分类，或新增一级</div>';
      return;
    }

    var node = editor.selectedId ? findNode(editor.tree, editor.selectedId) : null;
    if (editor.mode !== 'add' && !node) {
      editor.mode = 'empty';
      right.innerHTML = '<div class="ed-right-empty">请在左侧选择一个大纲分类，或新增一级</div>';
      return;
    }

    var isAdd = editor.mode === 'add';
    var isEdit = editor.mode === 'edit';
    var level = isAdd ? editor.addCtx.level : nodeDepth(editor.tree, node.id);

    // 层级标题（面包屑）：新增 → 父级链 + 新增N级；选中/编辑 → 完整路径
    var crumb;
    if (isAdd) {
      var chain = editor.addCtx.parentId ? pathOf(editor.tree, editor.addCtx.parentId, []) : [];
      crumb = chain.map(function (n) { return esc(n.name); }).join('/');
      crumb += (crumb ? '/' : '') + '新增' + level + '级';
    } else {
      crumb = pathOf(editor.tree, node.id, []).map(function (n) { return esc(n.name); }).join('/');
    }

    // 标题与操作按钮
    var title = isAdd ? '新增' : esc(node.name);
    var actions;
    if (isAdd || isEdit) {
      actions = '<button class="btn-ghost" id="ed-cancel">取消</button><button class="btn-ghost" id="ed-confirm">确认</button>';
    } else {
      actions =
        '<button class="btn-ghost" id="ed-add-sib">新增同级</button>' +
        (level < editor.level ? '<button class="btn-ghost" id="ed-add-child">新增子级</button>' : '') + // 最末级不显示新增子级
        '<button class="btn-ghost" id="ed-edit">编辑</button>' +
        '<button class="btn-ghost" id="ed-del">删除</button>';
    }

    var nameValue = isAdd ? '' : esc(node.name);
    var readonly = isAdd || isEdit ? '' : 'readonly';

    right.innerHTML =
      '<div class="ed-right-head">' +
        '<span class="ed-right-title">' + title + '</span>' +
        '<div class="ed-right-actions">' + actions + '</div>' +
      '</div>' +
      '<div class="ed-right-body">' +
        '<div class="ed-breadcrumb">' + crumb + '</div>' +
        '<div class="form-row field" id="f-edname">' +
          '<div class="f-label"><span class="req">*</span>' + level + '级名称：</div>' +
          '<div class="f-main">' +
            '<div class="f-input-box">' +
              '<input type="text" id="ed-name-input" maxlength="30" placeholder="请输入' + level + '级名称" value="' + nameValue + '" ' + readonly + '>' +
            '</div>' +
            '<div class="err-msg" id="ed-name-err"></div>' +
          '</div>' +
        '</div>' +
      '</div>';

    var input = $('ed-name-input');

    function edNameErr(msg) {
      var f = $('f-edname');
      if (msg) { f.classList.add('err'); $('ed-name-err').textContent = msg; }
      else f.classList.remove('err');
    }
    input.addEventListener('focus', function () { edNameErr(''); });

    if (isAdd || isEdit) {
      $('ed-cancel').addEventListener('click', function () {
        // 放弃本次新增/编辑，返回原详情展示
        editor.mode = editor.selectedId ? 'view' : 'empty';
        renderEditorRight();
      });
      $('ed-confirm').addEventListener('click', async function () {
        if (editorSubmitting) return; // 防重复提交
        var ok = true;
        var name = input.value.trim();
        if (!name)             { edNameErr('请输入' + level + '级名称'); ok = false; }
        else if (name.length > 30) { edNameErr('名称不能超过30个字符'); ok = false; }
        if (!ok) return;

        editorSubmitting = true;

        // 唯一性校验：同一父节点下名称不可重复（提交时校验）
        var siblings = isAdd
          ? (editor.addCtx.parentId ? findNode(editor.tree, editor.addCtx.parentId).children : editor.tree)
          : (function () {
              var p = findParentNode(editor.tree, node.id);
              var list = p ? p.children : editor.tree;
              return list.filter(function (n) { return n.id !== node.id; });
            })();
        const before=cloneTree(editor.tree);
        try {
          var dup = siblings.some(function (n) { return n.name === name; });
          if (dup) {
            editorSubmitting=false;
            edNameErr('同级下名称已存在');
            return;
          }
          // 应用变更（确认即暂存）
          var targetId;
          if (isAdd) {
            var newNode = mkNode(name);
            if (editor.addCtx.parentId) findNode(editor.tree, editor.addCtx.parentId).children.push(newNode);
            else editor.tree.push(newNode);
            targetId = newNode.id;
          } else {
            node.name = name;
            targetId = node.id;
          }
          root.inert=true;
          try {await persist()} catch(error){editor.tree=before;toast(error.message);return}
          finally {root.inert=false}
          editor.dirty = true;
          editor.selectedId = targetId;
          editor.mode = 'view';

          toast('操作成功', 'info');
          renderEditorTree(false);
          renderEditorRight();
          updatePublishBtn();
        } finally {editorSubmitting=false}
      });
    } else {
      // 选中态操作
      $('ed-add-sib').addEventListener('click', function () {
        var p = findParentNode(editor.tree, node.id);
        editor.mode = 'add';
        editor.addCtx = { parentId: p ? p.id : null, level: level }; // 父节点与当前分类相同
        renderEditorRight();
      });
      var addChildBtn = $('ed-add-child');
      if (addChildBtn) addChildBtn.addEventListener('click', function () {
        editor.mode = 'add';
        editor.addCtx = { parentId: node.id, level: level + 1 }; // 父节点即当前分类
        renderEditorRight();
      });
      $('ed-edit').addEventListener('click', function () {
        editor.mode = 'edit';
        renderEditorRight();
      });
      $('ed-del').addEventListener('click', async function () {
        const before=cloneTree(editor.tree);
        removeFromTree(editor.tree, node.id);
        root.inert=true;
        try {await persist()} catch(error){editor.tree=before;toast(error.message);renderEditorRight();return}
        finally {root.inert=false}
        editor.dirty = true;
        editor.selectedId = null;
        editor.mode = 'empty';
        toast('操作成功', 'info');
        renderEditorTree(false);
        renderEditorRight();
        updatePublishBtn();
      });
    }
  }

  function nodeDepth(nodes, id) {
    var path = pathOf(nodes, id, []);
    return path ? path.length : 0;
  }
  function findParentNode(nodes, id) {
    var path = pathOf(nodes, id, []);
    return path && path.length > 1 ? path[path.length - 2] : null;
  }

  /* ---- 返回 / 发布二次确认弹窗 ---- */
  function closeBackModal() { $('back-modal').classList.remove('show'); }
  $('back-close').addEventListener('click', closeBackModal);
  $('back-cancel').addEventListener('click', closeBackModal);
  $('back-modal').addEventListener('click', function (e) { if (e.target === this) closeBackModal(); });
  $('back-ok').addEventListener('click', function () { closeBackModal(); goBackToList(); }); // 不保存，返回列表页

  var publishSubmitting = false;
  function setPublishSubmitting(on) {
    publishSubmitting = on;
    editorSubmitting = on;
    var btn = $('publish-ok');
    btn.disabled = on;
    btn.innerHTML = on ? '<span class="spinner"></span><span>加载中…</span>' : '确认';
    var pb = $('ed-publish');
    if (pb) {
      pb.disabled = on;
      pb.innerHTML = on ? '<span class="spinner"></span><span>加载中…</span>' : '发布';
    }
  }
  function closePublishModal() {
    $('publish-modal').classList.remove('show');
    setPublishSubmitting(false);
  }
  $('publish-close').addEventListener('click', closePublishModal);
  $('publish-cancel').addEventListener('click', closePublishModal);
  $('publish-modal').addEventListener('click', function (e) { if (e.target === this) closePublishModal(); });

  $('publish-ok').addEventListener('click',async ()=>{
    if(publishSubmitting)return;
    setPublishSubmitting(true);
    $('publish-modal').inert=true;
    try {
      await persist(true);
      closePublishModal();
      editor=null;
      await refresh();
      toast('发布成功');
    } catch(error){toast(error.message)}
    finally {$('publish-modal').inert=false;setPublishSubmitting(false)}
  });
  let importCfg,importParsed,payload,uploadVersion=0;
  function openTplModal(){
    $('tpl-time').textContent=document.lastModified;
    $('tpl-modal').classList.add('show');
  }
  function syllabusImportCfg() {
    return {
      title: '导入大纲',
      tplName: '考核大纲导入模板.xlsx',
      tplTitle: '模板说明（一级 ~ 五级分类列，按大纲实际层级删列）',
      openTpl: openTplModal, // 模板说明区下载按钮 → 打开大纲模板预览弹窗
      columns: ['一级分类', '二级分类', '三级分类', '四级分类', '五级分类'],
      required: [],
      rules: [
        '一次只能导入一个大纲：一个模板文件 = 一个完整大纲，导入时以文件名作为大纲名称（≤30 字、全局唯一），请勿与已有大纲重名',
        '模板含一级 ~ 五级分类列，按大纲实际层级删列；一行 = 一条末级分类路径，同一父级的分类用合并单元格或留空表示',
        '大纲层级按分类最深级数自动判定（1-5 级），超出 5 级校验失败',
        '导入后统一为「草稿」状态；启用 / 停用需在编辑页手动操作'
      ],
    };
  }
  function openImportModal(cfg) {
    importCfg = cfg;
    importParsed = null;
    $('import-title').textContent = cfg.title;
    $('import-ok').disabled = true;
    $('import-ok').textContent = '开始导入';
    renderImportBody();
    $('import-modal').classList.add('show');
  }
  function closeImportModal() {
    $('import-modal').classList.remove('show');
    uploadVersion++;importCfg = null;
    importParsed = null;
  }

  function uploadZoneHtml() {
    return '<div class="im-upload" id="im-drop">' +
      '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/></svg>' +
      '<p>点击选择文件或将文件拖拽到此处</p>' +
      '<span>支持 .xlsx / .xls / .csv 格式，单文件 ≤5MB</span>' +
      '<input type="file" id="im-file" accept=".xlsx,.xls,.csv" style="display:none">' +
    '</div>';
  }

  function parsedHtml() {
    var p = importParsed;
    return '<div class="im-file-row">' +
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/></svg>' +
        '<b title="' + esc(p.file) + '">' + esc(p.file) + '</b>' +
        '<button class="btn-ghost" id="im-rechoose">重新选择</button>' +
      '</div>' +
      '<div class="im-sum">' +
        '<span class="ok"><b>' + p.valid.length + '</b>校验通过</span>' +
        '<span class="bad"><b>' + p.invalid.length + '</b>校验失败</span>' +
      '</div>' +
      '<div class="im-rt">' +
        p.valid.map(function (r) {
          return '<div class="im-rt-item v"><span class="ic">✓</span><span class="tx">' + (r.row ? '第 ' + r.row + ' 行 · ' : '') + esc(r.label) + '</span><span class="er">通过</span></div>';
        }).concat(p.invalid.map(function (r) {
          return '<div class="im-rt-item x"><span class="ic">✕</span><span class="tx">' + (r.row ? '第 ' + r.row + ' 行 · ' : '') + esc(r.label) + '</span><span class="er">' + esc(r.err) + '</span></div>';
        })).join('') +
      '</div>';
  }

  function renderImportBody() {
    var c = importCfg;
    $('import-body').innerHTML =
      '<div class="im-step"><span class="no">1</span><div><b>下载模板</b>，按模板列顺序与填写规则整理数据</div></div>' +
      '<div class="im-step"><span class="no">2</span><div><b>上传文件</b>，系统自动校验并逐行列出校验结果</div></div>' +
      '<div class="im-step"><span class="no">3</span><div><b>确认导入</b>，整份文件校验通过后创建草稿</div></div>' +
      '<div class="im-tpl-box">' +
        '<div class="im-tpl-title"><b>' + (c.tplTitle || '模板说明（' + c.columns.length + ' 列，橙色为必填）') + '</b>' +
          '<button class="btn-ghost" id="im-tpl-dl">下载模板</button></div>' +
        '<div class="im-cols">' + c.columns.map(function (col) {
          return '<span class="im-col' + (c.required.indexOf(col) > -1 ? ' req' : '') + '">' + col + '</span>';
        }).join('') + '</div>' +
        '<div class="im-rules">' + c.rules.map(function (r) { return '· ' + r; }).join('<br>') + '</div>' +
      '</div>' +
      '<div id="im-file-area">' + (importParsed ? parsedHtml() : uploadZoneHtml()) + '</div>';

    $('im-tpl-dl').addEventListener('click', function () { openTplModal(); });
    if (importParsed) {
      $('im-rechoose').addEventListener('click', function () {
        importParsed = null;
        $('import-ok').disabled = true;
        $('import-ok').textContent = '开始导入';
        renderImportBody();
      });
    } else {
      var zone = $('im-drop');
      zone.addEventListener('click', function () { $('im-file').click(); });
      zone.addEventListener('dragover', function (e) { e.preventDefault(); zone.classList.add('drag'); });
      zone.addEventListener('dragleave', function () { zone.classList.remove('drag'); });
      zone.addEventListener('drop', function (e) {
        e.preventDefault();
        zone.classList.remove('drag');
        if (e.dataTransfer.files.length) parseImportFile(e.dataTransfer.files[0]);
      });
      $('im-file').addEventListener('change', function () {
        if (this.files.length) parseImportFile(this.files[0]);
      });
    }
  }

  async function parseImportFile(file){
    const version=++uploadVersion;
    $('import-ok').disabled=true;
    let result,error;
    try{
      if(file.size>5*1024*1024)throw Error('文件超过 5MB');
      const encoded=await new Promise((resolve,reject)=>{
        const reader=new FileReader();reader.onerror=reject;
        reader.onload=()=>resolve(reader.result.split(',')[1]);reader.readAsDataURL(file);
      });
      const request={kind:'大纲',filename:file.name,file:encoded};
      result=await api('previewImport',request);
      if(version===uploadVersion)payload=request;
    }catch(e){error=e.message||'文件读取失败'}
    if(version!==uploadVersion)return;
    importParsed={file:file.name,valid:result?[{label:result.name+' · '+result.count+' 行分类'}]:[],invalid:error?[{label:file.name,err:error}]:[]};
    renderImportBody();
    $('import-ok').disabled=!result;$('import-ok').textContent='确认导入';
  }
  $('import-ok').onclick=async()=>{
    $('import-modal').inert=true;
    try{const result=await api('import',payload);closeImportModal();await refresh();notify('大纲导入成功（草稿）：'+result.name)}
    catch(e){notify(e.message)}finally{$('import-modal').inert=false}
  };
  for(const id of ['import','tpl']){
    const mask=$(id+'-modal');
    const close=id==='import'?closeImportModal:()=>mask.classList.remove('show');
    $(id+'-close').onclick=close;$(id+'-cancel').onclick=close;
    mask.onmousedown=e=>{if(e.target===mask)close()};
  }
  $('tpl-dl').onclick=async()=>{
    try{const res=await api('template',{kind:'大纲'});
      const link=document.createElement('a');link.download='考核大纲导入模板.xlsx';
      link.href='data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,'+res.file;link.click();
      $('tpl-modal').classList.remove('show');notify('模板已下载：'+link.download);
    }catch(e){notify(e.message)}
  };
  return {template:openTplModal,importFile:()=>openImportModal(syllabusImportCfg()),open:row=>row?openEditor(row.id):openCreateModal()};
})();
