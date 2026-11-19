<template>
  <div class="page">
    <div class="page-head">
      <div>
        <div class="back" @click="router.push('/papers')"><el-icon><ArrowLeft /></el-icon> 返回试卷列表</div>
        <h2>{{ isEdit ? '编辑试卷' : '新建试卷' }}</h2>
        <p>选择大纲与分类范围，设置题型抽题数量与分值，完成组卷。</p>
      </div>
      <div class="toolbar-right">
        <el-button @click="router.push('/papers')">取消</el-button>
        <el-button @click="save('draft')" :loading="saving">保存草稿</el-button>
        <el-button type="primary" @click="openPublish">发布试卷</el-button>
      </div>
    </div>

    <div class="layout">
      <div class="left">
        <div class="panel">
          <div class="section-title">基本信息</div>
          <div class="form-grid">
            <el-form-item label="试卷名称" required>
              <el-input v-model="form.name" maxlength="30" show-word-limit placeholder="请输入试卷名称" />
            </el-form-item>
            <el-form-item label="关联大纲" required>
              <el-select v-model="form.syllabus_id" placeholder="请选择大纲" style="width: 100%" @change="onSyllabusChange">
                <el-option v-for="s in syllabi" :key="s.id" :label="s.name" :value="s.id" />
              </el-select>
            </el-form-item>
          </div>
          <div class="form-grid">
            <el-form-item label="组卷方式">
              <el-radio-group v-model="form.mode">
                <el-radio value="random">随机抽题</el-radio>
                <el-radio value="manual">手动选题</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="发布状态">
              <el-tag :type="statusType(form.status)" effect="plain">{{ statusText(form.status) }}</el-tag>
            </el-form-item>
          </div>
        </div>

        <div class="panel">
          <div class="section-title">分类范围</div>
          <div class="cat-head">
            <span class="form-tip">勾选分类后，抽题与选题仅在所选范围内进行；不勾选则默认全部末级分类。</span>
            <div class="toolbar-right">
              <el-button size="small" @click="selectAllLeaves">选择全部末级</el-button>
              <el-button size="small" @click="clearCategories">清空</el-button>
            </div>
          </div>
          <div v-if="tree.length" class="tree-box">
            <el-tree
              ref="treeRef"
              :data="tree"
              node-key="id"
              show-checkbox
              default-expand-all
              :props="{ label: 'name', children: 'children' }"
              @check="syncCategories"
            >
              <template #default="{ data }">
                <span class="tree-label">
                  {{ data.name }}
                  <em v-if="data.is_leaf">末级</em>
                </span>
              </template>
            </el-tree>
          </div>
          <div v-else class="empty-block" style="padding: 24px 0">请先选择大纲</div>
        </div>

        <div class="panel">
          <div class="section-title">题型与分值</div>
          <div class="type-config">
            <div class="type-head">
              <span>题型</span>
              <span>抽题数量</span>
              <span>每题分值</span>
              <span>题库可用</span>
            </div>
            <div v-for="t in typeList" :key="t.value" class="type-line">
              <div class="type-name">
                <el-tag size="small" effect="plain" :type="t.tag">{{ t.label }}</el-tag>
              </div>
              <el-input-number v-model="form.type_config[t.value].count" :min="0" :max="99" size="small" :disabled="form.mode === 'manual'" />
              <el-input-number v-model="form.type_config[t.value].score" :min="1" :max="100" size="small" @change="onScoreChange(t.value)" />
              <span class="capacity" :class="{ low: form.type_config[t.value].count > (capacity[t.value] || 0) }">
                {{ capacity[t.value] ?? '-' }} 题
              </span>
            </div>
          </div>
          <div class="actions-row">
            <el-button v-if="form.mode === 'random'" type="primary" plain :loading="drawing" @click="drawQuestions">
              按配置随机抽题
            </el-button>
            <el-button v-else type="primary" plain @click="openPicker">从题库选题</el-button>
            <span class="form-tip" v-if="form.mode === 'random'">抽题将覆盖当前题目列表</span>
            <span class="form-tip" v-else>手动模式可逐题添加，题数不受题型配置限制</span>
          </div>
        </div>

        <div class="panel">
          <div class="section-title">题目明细（{{ form.questions.length }}）</div>
          <el-table :data="form.questions" size="small" max-height="480">
            <el-table-column label="序号" width="60">
              <template #default="{ $index }">{{ $index + 1 }}</template>
            </el-table-column>
            <el-table-column label="题型" width="80">
              <template #default="{ row }">
                <el-tag size="small" effect="plain">{{ typeText(row.type) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="题干" min-width="240">
              <template #default="{ row }">
                <div class="q-stem">{{ row.stem }}</div>
              </template>
            </el-table-column>
            <el-table-column label="答案" width="90">
              <template #default="{ row }">{{ row.answer?.join('、') }}</template>
            </el-table-column>
            <el-table-column label="分值" width="110">
              <template #default="{ row }">
                <el-input-number v-model="row.score" :min="1" :max="100" size="small" controls-position="right" style="width: 84px" />
              </template>
            </el-table-column>
            <el-table-column label="操作" width="70">
              <template #default="{ $index }">
                <button class="link-btn danger" @click="form.questions.splice($index, 1)">移除</button>
              </template>
            </el-table-column>
          </el-table>
          <div v-if="!form.questions.length" class="empty-block" style="padding: 30px 0">
            暂无题目，请先按题型配置抽题或手动选题
          </div>
        </div>
      </div>

      <div class="right">
        <div class="panel summary">
          <div class="section-title">组卷摘要</div>
          <div class="sum-row"><span>试卷名称</span><strong>{{ form.name || '-' }}</strong></div>
          <div class="sum-row"><span>关联大纲</span><strong>{{ currentSyllabus?.name || '-' }}</strong></div>
          <div class="sum-row"><span>题目数量</span><strong>{{ form.questions.length }} 题</strong></div>
          <div class="sum-row"><span>试卷总分</span><strong class="text-brand">{{ totalScore }} 分</strong></div>
          <div class="type-sum">
            <div v-for="t in typeList" :key="t.value">
              <span>{{ t.label }}</span>
              <span>{{ countByType(t.value) }} 题 / {{ scoreByType(t.value) }} 分</span>
            </div>
          </div>
          <el-button style="width: 100%; margin-top: 12px" @click="previewVisible = true">预览试卷</el-button>
          <div class="sum-tip">
            试卷发布并启用后，方可在考试管理中选用。已发布试卷仍可编辑，但编辑后不影响已发布考试的试卷快照。
          </div>
        </div>
      </div>
    </div>

    <el-dialog v-model="pickerVisible" title="从题库选题" width="880px" top="5vh">
      <div class="filters">
        <el-input v-model="picker.stem" placeholder="搜索题干" clearable style="width: 200px" @keyup.enter="loadPicker" />
        <el-select v-model="picker.type" placeholder="全部题型" clearable style="width: 130px" @change="loadPicker">
          <el-option label="单选题" value="single" />
          <el-option label="多选题" value="multiple" />
          <el-option label="判断题" value="judge" />
        </el-select>
        <el-select v-model="picker.category_id" placeholder="全部分类" clearable style="width: 200px" @change="loadPicker">
          <el-option v-for="c in currentLeaves" :key="c.id" :label="c.path" :value="c.id" />
        </el-select>
        <el-button type="primary" plain @click="loadPicker">查询</el-button>
      </div>
      <el-table :data="pickerItems" size="small" max-height="420" @selection-change="(rows) => (pickerSelection = rows)">
        <el-table-column type="selection" width="46" :selectable="(row) => !isPicked(row.id)" />
        <el-table-column label="题型" width="80">
          <template #default="{ row }"><el-tag size="small" effect="plain">{{ row.type_label }}</el-tag></template>
        </el-table-column>
        <el-table-column label="题干" min-width="280">
          <template #default="{ row }">
            <div class="q-stem">{{ row.stem }}</div>
          </template>
        </el-table-column>
        <el-table-column label="答案" width="100">
          <template #default="{ row }">{{ row.answer?.join('、') }}</template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">{{ isPicked(row.id) ? '已选' : '可选' }}</template>
        </el-table-column>
      </el-table>
      <el-pagination
        v-model:current-page="picker.page"
        :page-size="picker.page_size"
        :total="pickerTotal"
        layout="total, prev, pager, next"
        @current-change="loadPicker"
      />
      <template #footer>
        <el-button @click="pickerVisible = false">取消</el-button>
        <el-button type="primary" :disabled="!pickerSelection.length" @click="addPicked">
          添加所选题目（{{ pickerSelection.length }}）
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="publishVisible" title="发布试卷" width="440px">
      <p class="muted" style="margin-top: 0">发布后试卷状态将变更，可在考试管理中选用。</p>
      <el-radio-group v-model="publishStatus">
        <el-radio value="enabled">发布并启用</el-radio>
        <el-radio value="disabled">发布并停用</el-radio>
      </el-radio-group>
      <template #footer>
        <el-button @click="publishVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save(publishStatus)">确认发布</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="previewVisible" title="试卷预览" width="720px" top="6vh">
      <div class="preview-head">
        <strong>{{ form.name || '未命名试卷' }}</strong>
        <span class="muted">{{ form.questions.length }} 题 / {{ totalScore }} 分</span>
      </div>
      <div v-for="(q, i) in form.questions" :key="q.question_id || q.id" class="preview-q">
        <div class="q-title">
          <span class="q-no">{{ i + 1 }}</span>
          <el-tag size="small" effect="plain">{{ typeText(q.type) }}</el-tag>
          <span class="muted">{{ q.score }} 分</span>
        </div>
        <div class="q-stem">{{ q.stem }}</div>
        <div class="q-options">
          <span v-for="o in q.options" :key="o.key" :class="{ right: q.answer?.includes(o.key) }">{{ o.key }}. {{ o.content }}</span>
        </div>
      </div>
      <template #footer><el-button type="primary" @click="previewVisible = false">关闭</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { paperApi, questionApi, syllabusApi } from '../api'

const route = useRoute()
const router = useRouter()
const isEdit = computed(() => !!route.params.id)
const saving = ref(false)
const drawing = ref(false)
const syllabi = ref([])
const tree = ref([])
const treeRef = ref(null)
const capacity = ref({})
const currentLeaves = ref([])

const typeList = [
  { value: 'single', label: '单选题', tag: '' },
  { value: 'multiple', label: '多选题', tag: 'warning' },
  { value: 'judge', label: '判断题', tag: 'success' }
]

const form = reactive({
  id: null,
  name: '',
  syllabus_id: null,
  mode: 'random',
  status: 'draft',
  category_ids: [],
  type_config: {
    single: { count: 0, score: 2 },
    multiple: { count: 0, score: 3 },
    judge: { count: 0, score: 2 }
  },
  questions: []
})

const publishVisible = ref(false)
const publishStatus = ref('enabled')
const previewVisible = ref(false)
const pickerVisible = ref(false)
const pickerItems = ref([])
const pickerTotal = ref(0)
const pickerSelection = ref([])
const picker = reactive({ stem: '', type: '', category_id: null, page: 1, page_size: 8 })

const currentSyllabus = computed(() => syllabi.value.find((s) => s.id === form.syllabus_id))
const totalScore = computed(() => form.questions.reduce((s, q) => s + (q.score || 0), 0))
const statusText = (s) => ({ draft: '草稿', enabled: '已启用', disabled: '已停用' }[s] || s)
const statusType = (s) => ({ draft: 'info', enabled: 'success', disabled: 'warning' }[s] || 'info')
const typeText = (t) => ({ single: '单选题', multiple: '多选题', judge: '判断题' }[t] || t)

function countByType(type) {
  return form.questions.filter((q) => q.type === type).length
}
function scoreByType(type) {
  return form.questions.filter((q) => q.type === type).reduce((s, q) => s + (q.score || 0), 0)
}

async function loadSyllabusTree(id, keepChecks = false) {
  tree.value = []
  currentLeaves.value = []
  if (!id) return
  const detail = await syllabusApi.detail(id)
  tree.value = detail.tree || []
  currentLeaves.value = flattenLeaves(tree.value)
  if (!keepChecks) {
    form.category_ids = []
    await nextTick()
    treeRef.value?.setCheckedKeys([])
  } else {
    await nextTick()
    treeRef.value?.setCheckedKeys(form.category_ids)
  }
  await loadCapacity()
}

function flattenLeaves(nodes, out = []) {
  for (const n of nodes) {
    if (n.is_leaf) out.push({ id: n.id, path: buildPath(n) })
    if (n.children?.length) flattenLeaves(n.children, out)
  }
  return out
}

function buildPath(node, map = null) {
  const all = map || buildNodeMap(tree.value)
  const parts = []
  let cur = node
  while (cur) {
    parts.unshift(cur.name)
    cur = cur.parent_id ? all[cur.parent_id] : null
  }
  return parts.join(' / ')
}

function buildNodeMap(nodes, map = {}) {
  for (const n of nodes) {
    map[n.id] = n
    if (n.children?.length) buildNodeMap(n.children, map)
  }
  return map
}

async function onSyllabusChange(id) {
  form.questions = []
  await loadSyllabusTree(id)
}

function syncCategories() {
  form.category_ids = treeRef.value?.getCheckedKeys() || []
  loadCapacity()
}

function selectAllLeaves() {
  const ids = currentLeaves.value.map((c) => c.id)
  treeRef.value?.setCheckedKeys(ids)
  form.category_ids = ids
  loadCapacity()
}

function clearCategories() {
  treeRef.value?.setCheckedKeys([])
  form.category_ids = []
  loadCapacity()
}

async function loadCapacity() {
  if (!form.syllabus_id) return
  capacity.value = await paperApi.capacity({
    syllabus_id: form.syllabus_id,
    category_ids: form.category_ids.join(',')
  })
}

async function drawQuestions() {
  if (!form.syllabus_id) return ElMessage.warning('请先选择关联大纲')
  if (!form.category_ids.length) return ElMessage.warning('请选择分类范围')
  const conf = Object.fromEntries(
    Object.entries(form.type_config).filter(([, v]) => v.count > 0).map(([k, v]) => [k, { count: v.count, score: v.score }])
  )
  if (!Object.keys(conf).length) return ElMessage.warning('请设置至少一种题型的抽题数量')
  if (form.questions.length) {
    await ElMessageBox.confirm('重新抽题将覆盖当前题目列表，是否继续？', '抽题确认', { type: 'warning' })
  }
  drawing.value = true
  try {
    const data = await paperApi.draw({ syllabus_id: form.syllabus_id, category_ids: form.category_ids, type_config: conf })
    form.questions = data.items
    ElMessage.success(`抽题完成，共 ${data.total} 题`)
  } finally {
    drawing.value = false
  }
}

function onScoreChange(type) {
  const score = form.type_config[type].score
  form.questions.filter((q) => q.type === type).forEach((q) => (q.score = score))
}

async function openPicker() {
  if (!form.syllabus_id) return ElMessage.warning('请先选择关联大纲')
  picker.stem = ''
  picker.type = ''
  picker.category_id = null
  picker.page = 1
  pickerVisible.value = true
  loadPicker()
}

async function loadPicker() {
  if (!form.syllabus_id) return
  const data = await questionApi.list({
    syllabus_id: form.syllabus_id,
    category_id: picker.category_id,
    type: picker.type,
    stem: picker.stem,
    status: 'enabled',
    page: picker.page,
    page_size: picker.page_size
  })
  pickerItems.value = data.items
  pickerTotal.value = data.total
}

function isPicked(id) {
  return form.questions.some((q) => (q.question_id || q.id) === id)
}

function addPicked() {
  for (const row of pickerSelection.value) {
    if (isPicked(row.id)) continue
    form.questions.push({
      question_id: row.id,
      type: row.type,
      stem: row.stem,
      options: row.options,
      answer: row.answer,
      score: form.type_config[row.type]?.score || 2
    })
  }
  pickerSelection.value = []
  pickerVisible.value = false
  ElMessage.success('已添加所选题目')
}

function openPublish() {
  publishStatus.value = form.status === 'disabled' ? 'disabled' : 'enabled'
  publishVisible.value = true
}

async function save(status) {
  if (!form.name.trim()) return ElMessage.warning('请输入试卷名称')
  if (!form.syllabus_id) return ElMessage.warning('请选择关联大纲')
  if (!form.questions.length) return ElMessage.warning('请先完成抽题或选题')
  if (form.questions.some((q) => !q.score || q.score <= 0)) return ElMessage.warning('请设置题目分值')
  saving.value = true
  try {
    const payload = {
      name: form.name.trim(),
      syllabus_id: form.syllabus_id,
      mode: form.mode,
      category_ids: form.category_ids,
      type_config: form.type_config,
      status,
      questions: form.questions.map((q) => ({ question_id: q.question_id || q.id, score: q.score }))
    }
    if (isEdit.value) await paperApi.update(route.params.id, payload)
    else await paperApi.create(payload)
    ElMessage.success(status === 'draft' ? '已保存为草稿' : '试卷已发布')
    router.push('/papers')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  syllabi.value = await syllabusApi.options()
  if (isEdit.value) {
    const data = await paperApi.detail(route.params.id)
    form.id = data.id
    form.name = data.name
    form.syllabus_id = data.syllabus_id
    form.mode = data.mode
    form.status = data.status
    form.category_ids = [...(data.category_ids || [])]
    for (const t of ['single', 'multiple', 'judge']) {
      if (data.type_config?.[t]) form.type_config[t] = { ...form.type_config[t], ...data.type_config[t] }
    }
    form.questions = data.questions.map((q) => ({
      question_id: q.id,
      type: q.type,
      stem: q.stem,
      options: q.options,
      answer: q.answer,
      score: q.score
    }))
    await loadSyllabusTree(form.syllabus_id, true)
  }
})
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

.layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 16px;
  align-items: start;
}

.left {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.right {
  position: sticky;
  top: 76px;
}

.cat-head {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
  align-items: flex-start;
}

.tree-box {
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px 12px;
  max-height: 260px;
  overflow-y: auto;
}

.tree-label em {
  font-style: normal;
  font-size: 10px;
  color: #16a34a;
  background: #ecfdf3;
  border-radius: 4px;
  padding: 1px 4px;
  margin-left: 6px;
}

.type-head,
.type-line {
  display: grid;
  grid-template-columns: 1.3fr 1fr 1fr 1fr;
  gap: 12px;
  align-items: center;
}

.type-head {
  font-size: 12px;
  color: var(--muted);
  padding-bottom: 10px;
  border-bottom: 1px dashed var(--border);
}

.type-line {
  padding: 12px 0;
  border-bottom: 1px dashed #f4f1fb;
}

.capacity {
  font-size: 12.5px;
  color: var(--success);
}

.capacity.low {
  color: var(--danger);
}

.actions-row {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 16px;
}

.q-stem {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  line-height: 1.6;
}

.summary .sum-row {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  padding: 9px 0;
  border-bottom: 1px dashed #f2eefb;
  color: #6f6a86;
}

.summary .sum-row strong {
  color: var(--text);
  font-weight: 600;
  max-width: 170px;
  text-align: right;
}

.type-sum {
  margin-top: 12px;
  background: #faf9ff;
  border-radius: 10px;
  padding: 10px 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12px;
  color: #6f6a86;
}

.type-sum > div {
  display: flex;
  justify-content: space-between;
}

.sum-tip {
  margin-top: 12px;
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.8;
}

.preview-head {
  display: flex;
  justify-content: space-between;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 8px;
}

.preview-q {
  padding: 12px 0;
  border-bottom: 1px dashed #f0ecfa;
}

.q-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.q-no {
  width: 22px;
  height: 22px;
  border-radius: 6px;
  background: var(--brand-soft);
  color: var(--brand);
  font-size: 12px;
  display: grid;
  place-items: center;
}

.q-options {
  display: flex;
  flex-direction: column;
  gap: 3px;
  font-size: 12.5px;
  color: #6f6a86;
  margin-top: 6px;
}

.q-options .right {
  color: var(--success);
}

:deep(.el-form-item) {
  display: block;
  margin-bottom: 16px;
}

:deep(.el-form-item__label) {
  display: block;
  text-align: left;
  font-size: 12.5px;
  color: #6f6a86;
  padding: 0 0 6px;
  line-height: 1.4;
}
</style>
