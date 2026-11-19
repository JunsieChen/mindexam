<template>
  <div class="page">
    <div class="page-head">
      <div>
        <div class="back" @click="router.push('/syllabus')">
          <el-icon><ArrowLeft /></el-icon> 返回大纲列表
        </div>
        <h2>
          {{ detail?.name || '大纲结构' }}
          <el-tag v-if="detail" :type="statusType(detail.status)" effect="plain" size="small" style="margin-left: 8px">
            {{ statusText(detail.status) }}
          </el-tag>
        </h2>
        <p>{{ detail?.level }} 级大纲 · 共 {{ leafCount }} 个末级分类 · 关联 {{ detail?.question_count || 0 }} 道题目</p>
      </div>
      <div class="toolbar-right">
        <el-button :icon="'Plus'" @click="openAdd(null)">新增一级分类</el-button>
        <el-button type="primary" @click="openPublish">发布大纲</el-button>
      </div>
    </div>

    <div class="layout">
      <div class="panel tree-panel">
        <div class="section-title">分类结构</div>
        <div class="tree-tip">点击「+」添加子级，末级分类可被题目关联；最多支持 {{ detail?.level }} 级。</div>
        <el-tree
          v-if="detail?.tree?.length"
          :data="detail.tree"
          node-key="id"
          default-expand-all
          :expand-on-click-node="false"
          class="custom-tree"
        >
          <template #default="{ node, data }">
            <div class="tree-node">
              <span class="node-level">L{{ data.level }}</span>
              <span class="node-name">{{ data.name }}</span>
              <span v-if="data.is_leaf" class="node-leaf">末级</span>
              <span class="node-count">{{ data.question_count }} 题</span>
              <span class="node-actions">
                <button v-if="data.level < detail.level" class="link-btn" @click.stop="openAdd(data)">添加子级</button>
                <button class="link-btn" @click.stop="openRename(data)">重命名</button>
                <button class="link-btn danger" @click.stop="removeNode(data)">删除</button>
              </span>
            </div>
          </template>
        </el-tree>
        <div v-else class="empty-block">
          <p>当前大纲还没有分类</p>
          <el-button type="primary" plain @click="openAdd(null)">添加第一个分类</el-button>
        </div>
      </div>

      <div class="panel side-panel">
        <div class="section-title">发布前检查</div>
        <div class="check-item">
          <span>分类完整性</span>
          <strong :class="detail?.tree?.length ? 'text-success' : 'text-danger'">
            {{ detail?.tree?.length ? '已配置' : '未配置' }}
          </strong>
        </div>
        <div class="check-item">
          <span>末级分类数量</span>
          <strong>{{ leafCount }} 个</strong>
        </div>
        <div class="check-item">
          <span>分类覆盖率</span>
          <strong>{{ detail?.coverage || 0 }}%</strong>
        </div>
        <div class="check-item">
          <span>最后更新</span>
          <strong class="muted">{{ detail?.updated_at }}</strong>
        </div>
        <div class="note">
          发布后，大纲可用于题目关联；停用后不可新增关联，已关联的题目及试卷不受影响。
        </div>
        <div class="side-actions">
          <el-button v-if="detail?.status === 'enabled'" style="width: 100%" @click="publish('disabled')">停用大纲</el-button>
          <el-button v-else type="primary" style="width: 100%" @click="publish('enabled')">
            {{ detail?.status === 'draft' ? '发布并启用' : '重新启用' }}
          </el-button>
        </div>
      </div>
    </div>

    <el-dialog v-model="editVisible" :title="editForm.id ? '重命名分类' : '新增分类'" width="420px">
      <div class="dialog-tip" v-if="editForm.parentName">
        父级：{{ editForm.parentName }}
      </div>
      <el-input v-model="editForm.name" maxlength="30" show-word-limit placeholder="请输入分类名称" @keyup.enter="submitNode" />
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitNode">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="publishVisible" title="发布大纲" width="440px">
      <p class="muted" style="margin-top: 0">请选择发布后的状态：</p>
      <el-radio-group v-model="publishStatus">
        <el-radio value="enabled">发布并启用</el-radio>
        <el-radio value="disabled">发布并停用</el-radio>
      </el-radio-group>
      <div class="form-tip" style="margin-top: 12px">启用状态下可被题目关联，停用状态不可新增关联。</div>
      <template #footer>
        <el-button @click="publishVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitPublish">确认</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { syllabusApi } from '../api'

const route = useRoute()
const router = useRouter()
const detail = ref(null)
const saving = ref(false)
const editVisible = ref(false)
const editForm = reactive({ id: null, parentId: null, parentName: '', name: '' })
const publishVisible = ref(false)
const publishStatus = ref('enabled')

const statusText = (s) => ({ draft: '草稿', enabled: '启用', disabled: '停用' }[s] || s)
const statusType = (s) => ({ draft: 'info', enabled: 'success', disabled: 'warning' }[s] || 'info')

const leafCount = computed(() => (detail.value?.tree || []).reduce((sum, n) => sum + countLeaf(n), 0))

function countLeaf(node) {
  if (!node.children?.length) return node.is_leaf ? 1 : 0
  return node.children.reduce((s, c) => s + countLeaf(c), 0)
}

async function load() {
  detail.value = await syllabusApi.detail(route.params.id)
}

function openAdd(parent) {
  editForm.id = null
  editForm.parentId = parent?.id || null
  editForm.parentName = parent?.name || ''
  editForm.name = ''
  editVisible.value = true
}

function openRename(node) {
  editForm.id = node.id
  editForm.parentId = node.parent_id
  editForm.parentName = ''
  editForm.name = node.name
  editVisible.value = true
}

async function submitNode() {
  if (!editForm.name.trim()) return ElMessage.warning('请输入分类名称')
  saving.value = true
  try {
    if (editForm.id) {
      await syllabusApi.updateCategory(route.params.id, editForm.id, { name: editForm.name.trim() })
    } else {
      await syllabusApi.addCategory(route.params.id, { parent_id: editForm.parentId, name: editForm.name.trim() })
    }
    ElMessage.success('操作成功')
    editVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function removeNode(node) {
  const extra = node.children?.length ? '该分类下的子级也将一并删除，' : ''
  await ElMessageBox.confirm(`${extra}确认删除分类「${node.name}」吗？`, '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除'
  })
  await syllabusApi.removeCategory(route.params.id, node.id)
  ElMessage.success('删除成功')
  load()
}

function openPublish() {
  publishStatus.value = detail.value?.status === 'disabled' ? 'disabled' : 'enabled'
  publishVisible.value = true
}

async function submitPublish() {
  saving.value = true
  try {
    await syllabusApi.publish(route.params.id, { status: publishStatus.value })
    ElMessage.success('发布成功')
    publishVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function publish(status) {
  await syllabusApi.publish(route.params.id, { status })
  ElMessage.success(status === 'enabled' ? '已启用' : '已停用')
  load()
}

onMounted(load)
</script>

<style scoped>
.back {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12.5px;
  color: var(--muted);
  cursor: pointer;
  margin-bottom: 8px;
}

.back:hover {
  color: var(--brand);
}

.layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 16px;
}

.tree-tip {
  font-size: 12px;
  color: var(--muted);
  margin-bottom: 12px;
}

.custom-tree {
  --el-tree-node-hover-bg-color: #faf8ff;
}

.tree-node {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 4px 0;
}

.node-level {
  font-size: 10px;
  color: #9b94b5;
  background: #f4f1fb;
  border-radius: 4px;
  padding: 1px 5px;
}

.node-name {
  font-size: 13.5px;
  color: var(--text);
}

.node-leaf {
  font-size: 10px;
  color: #16a34a;
  background: #ecfdf3;
  border-radius: 4px;
  padding: 1px 5px;
}

.node-count {
  font-size: 11px;
  color: var(--muted);
}

.node-actions {
  margin-left: auto;
  display: flex;
  gap: 10px;
  opacity: 0;
  transition: opacity 0.15s;
}

.tree-node:hover .node-actions {
  opacity: 1;
}

.side-panel {
  align-self: start;
}

.check-item {
  display: flex;
  justify-content: space-between;
  padding: 10px 0;
  border-bottom: 1px dashed #f0ecfa;
  font-size: 13px;
  color: #6f6a86;
}

.note {
  font-size: 12px;
  color: var(--muted);
  line-height: 1.8;
  background: #faf9ff;
  border-radius: 10px;
  padding: 12px;
  margin: 14px 0;
}

.side-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.dialog-tip {
  font-size: 12px;
  color: var(--muted);
  margin-bottom: 10px;
}
</style>
