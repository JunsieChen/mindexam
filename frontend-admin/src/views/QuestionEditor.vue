<template>
  <div class="page">
    <div class="page-head">
      <div>
        <div class="back" @click="router.push('/questions')"><el-icon><ArrowLeft /></el-icon> 返回题库</div>
        <h2>{{ isEdit ? '编辑题目' : '新增题目' }}</h2>
        <p>完善题干、选项与正确答案，并关联到启用大纲的末级分类。</p>
      </div>
      <div class="toolbar-right">
        <el-button @click="router.push('/questions')">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">保存题目</el-button>
      </div>
    </div>

    <div class="layout">
      <div class="panel main-panel">
        <div class="section-title">题型</div>
        <div class="type-row">
          <button
            v-for="t in types"
            :key="t.value"
            class="type-card"
            :class="{ active: form.type === t.value }"
            @click="changeType(t.value)"
          >
            <strong>{{ t.label }}</strong>
            <span>{{ t.desc }}</span>
          </button>
        </div>

        <div class="section-title" style="margin-top: 26px">题干</div>
        <el-input
          v-model="form.stem"
          type="textarea"
          :rows="4"
          maxlength="500"
          show-word-limit
          placeholder="请输入题干内容，支持纯文本"
        />
        <div class="upload-row">
          <div v-for="(img, i) in form.images" :key="img" class="thumb">
            <el-image :src="img" fit="cover" :preview-src-list="form.images" :initial-index="i" />
            <button class="thumb-del" @click="form.images.splice(i, 1)">×</button>
          </div>
          <el-upload
            v-if="form.images.length < 3"
            class="thumb uploader"
            :show-file-list="false"
            accept=".jpg,.jpeg,.png"
            :http-request="uploadImage"
          >
            <div class="upload-box">
              <el-icon><Plus /></el-icon>
              <span>图片</span>
            </div>
          </el-upload>
          <span class="form-tip" style="align-self: flex-end">最多 3 张，jpg/png，单张 ≤5MB</span>
        </div>

        <div class="section-title" style="margin-top: 22px">选项与答案</div>
        <div class="options">
          <div v-for="(opt, idx) in form.options" :key="opt.key" class="option-row">
            <button class="answer-mark" :class="{ on: isAnswer(opt.key) }" @click="toggleAnswer(opt.key)">
              {{ opt.key }}
            </button>
            <el-input v-model="opt.content" maxlength="100" :placeholder="`选项${opt.key}内容`" />
            <button
              v-if="form.type !== 'judge' && form.options.length > 2"
              class="link-btn danger"
              @click="removeOption(idx)"
            >
              删除
            </button>
          </div>
          <el-button
            v-if="form.type !== 'judge' && form.options.length < 8"
            size="small"
            :icon="'Plus'"
            @click="addOption"
            style="margin-top: 8px"
          >
            添加选项
          </el-button>
          <div class="form-tip" style="margin-top: 10px">
            {{ form.type === 'multiple' ? '多选题：点击左侧字母选择多个正确答案' : '点击左侧字母设为正确答案' }}
          </div>
        </div>

        <div class="section-title" style="margin-top: 22px">答案解析</div>
        <el-input v-model="form.analysis" type="textarea" :rows="3" maxlength="500" show-word-limit placeholder="选填，交卷后展示给考生" />
      </div>

      <div class="panel side-panel">
        <div class="section-title">题目设置</div>
        <div class="field-label">状态</div>
        <div class="status-toggle">
          <el-switch v-model="form.status" active-value="enabled" inactive-value="disabled" />
          <span>{{ form.status === 'enabled' ? '启用' : '停用' }}</span>
        </div>
        <div class="form-tip" style="margin-top: 6px">停用题目不参与组卷抽题。</div>

        <div class="field-label" style="margin-top: 22px">关联大纲 / 分类</div>
        <div class="form-tip" style="margin-bottom: 10px">仅启用状态大纲可关联，每份大纲可选一个末级分类。</div>
        <div v-for="(link, idx) in form.links" :key="idx" class="link-editor">
          <el-select
            v-model="link.syllabus_id"
            placeholder="选择大纲"
            size="small"
            @change="(val) => onLinkSyllabus(val, idx)"
          >
            <el-option v-for="s in syllabi" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
          <el-select v-model="link.category_id" placeholder="选择末级分类" size="small" filterable>
            <el-option v-for="c in linkLeaves(idx)" :key="c.id" :label="c.path" :value="c.id" />
          </el-select>
          <button class="link-btn danger" @click="form.links.splice(idx, 1)">移除</button>
        </div>
        <el-button size="small" :icon="'Plus'" style="margin-top: 8px" @click="addLink">添加关联</el-button>
        <div v-if="!syllabi.length" class="empty-tip">暂无已启用的大纲，请先在大纲管理中发布大纲。</div>

        <div class="side-summary" v-if="form.stem">
          <div class="summary-title">题目预览</div>
          <div class="preview-stem">{{ form.stem }}</div>
          <div class="preview-answer">正确答案：{{ form.answer.join('、') || '未设置' }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { questionApi, syllabusApi } from '../api'

const route = useRoute()
const router = useRouter()
const isEdit = computed(() => !!route.params.id)
const saving = ref(false)
const syllabi = ref([])

const types = [
  { value: 'single', label: '单选题', desc: '仅一个正确答案' },
  { value: 'multiple', label: '多选题', desc: '至少两个正确答案' },
  { value: 'judge', label: '判断题', desc: '正确 / 错误' }
]

const form = reactive({
  type: 'single',
  stem: '',
  options: [
    { key: 'A', content: '' },
    { key: 'B', content: '' },
    { key: 'C', content: '' },
    { key: 'D', content: '' }
  ],
  answer: [],
  analysis: '',
  images: [],
  status: 'enabled',
  links: []
})

function letter(i) {
  return String.fromCharCode(65 + i)
}

function changeType(type) {
  if (form.type === type) return
  form.type = type
  form.answer = []
  if (type === 'judge') {
    form.options = [
      { key: 'A', content: '正确' },
      { key: 'B', content: '错误' }
    ]
  } else if (!form.options.length || form.options.length < 2) {
    form.options = [
      { key: 'A', content: '' },
      { key: 'B', content: '' }
    ]
  } else if (form.options.length > 8) {
    form.options = form.options.slice(0, 8)
  }
  form.options.forEach((o, i) => (o.key = letter(i)))
}

function isAnswer(key) {
  return form.answer.includes(key)
}

function toggleAnswer(key) {
  if (form.type === 'multiple') {
    if (form.answer.includes(key)) form.answer = form.answer.filter((k) => k !== key)
    else form.answer.push(key)
    form.answer.sort()
  } else {
    form.answer = [key]
  }
}

function addOption() {
  form.options.push({ key: letter(form.options.length), content: '' })
}

function removeOption(idx) {
  const removed = form.options[idx].key
  form.options.splice(idx, 1)
  form.options.forEach((o, i) => (o.key = letter(i)))
  form.answer = form.answer.filter((k) => k !== removed)
}

function addLink() {
  const used = form.links.map((l) => l.syllabus_id)
  const next = syllabi.value.find((s) => !used.includes(s.id))
  if (!next) return ElMessage.warning('没有可关联的大纲')
  form.links.push({ syllabus_id: next.id, category_id: null })
}

function onLinkSyllabus(val, idx) {
  form.links[idx].category_id = null
}

function linkLeaves(idx) {
  const id = form.links[idx]?.syllabus_id
  return syllabi.value.find((s) => s.id === id)?.leaves || []
}

async function uploadImage(options) {
  const data = await questionApi.uploadImage(options.file)
  form.images.push(data.url)
}

async function submit() {
  if (!form.stem.trim()) return ElMessage.warning('请输入题干')
  if (form.options.some((o) => !o.content.trim())) return ElMessage.warning('请完善题目选项')
  if (!form.answer.length) return ElMessage.warning('请设置正确答案')
  if (form.type === 'multiple' && form.answer.length < 2) return ElMessage.warning('多选题至少设置两个正确答案')
  if (!form.links.length) return ElMessage.warning('请关联大纲及分类')
  if (form.links.some((l) => !l.syllabus_id || !l.category_id)) return ElMessage.warning('请选择完整的关联大纲与分类')
  saving.value = true
  try {
    const payload = {
      type: form.type,
      stem: form.stem.trim(),
      options: form.options.map((o) => ({ key: o.key, content: o.content.trim() })),
      answer: form.answer,
      analysis: form.analysis || '',
      images: form.images,
      status: form.status,
      links: form.links.map((l) => ({ syllabus_id: l.syllabus_id, category_id: l.category_id }))
    }
    if (isEdit.value) {
      await questionApi.update(route.params.id, payload)
    } else {
      await questionApi.create(payload)
    }
    ElMessage.success('保存成功')
    router.push('/questions')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  syllabi.value = await syllabusApi.options()
  if (isEdit.value) {
    const data = await questionApi.detail(route.params.id)
    form.type = data.type
    form.stem = data.stem
    form.options = data.options?.length ? data.options.map((o) => ({ ...o })) : form.options
    form.answer = [...(data.answer || [])]
    form.analysis = data.analysis || ''
    form.images = [...(data.images || [])]
    form.status = data.status
    form.links = (data.links || []).map((l) => ({ syllabus_id: l.syllabus_id, category_id: l.category_id }))
    if (!form.links.length) addLink()
  } else {
    addLink()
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
  grid-template-columns: minmax(0, 1fr) 330px;
  gap: 16px;
}

.type-row {
  display: flex;
  gap: 12px;
}

.type-card {
  flex: 1;
  border: 1px solid var(--border);
  background: #fff;
  border-radius: 12px;
  padding: 14px 16px;
  text-align: left;
  display: flex;
  flex-direction: column;
  gap: 4px;
  cursor: pointer;
  transition: all 0.18s;
}

.type-card strong {
  font-size: 14px;
}

.type-card span {
  font-size: 11.5px;
  color: var(--muted);
}

.type-card:hover {
  border-color: #d9ccff;
}

.type-card.active {
  border-color: var(--brand);
  background: #f8f5ff;
  box-shadow: 0 0 0 2px rgba(109, 74, 255, 0.08);
}

.type-card.active strong {
  color: var(--brand);
}

.upload-row {
  display: flex;
  gap: 10px;
  margin-top: 12px;
  align-items: center;
}

.thumb {
  position: relative;
  width: 74px;
  height: 74px;
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid var(--border);
}

.thumb :deep(.el-image) {
  width: 74px;
  height: 74px;
  display: block;
}

.thumb-del {
  position: absolute;
  top: 2px;
  right: 2px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  border: none;
  background: rgba(0, 0, 0, 0.45);
  color: #fff;
  cursor: pointer;
  font-size: 12px;
  line-height: 1;
  display: grid;
  place-items: center;
}

.thumb.uploader {
  border: none;
}

.upload-box {
  width: 74px;
  height: 74px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  color: var(--muted);
  font-size: 11px;
  border: 1px dashed #d9d2ea;
  border-radius: 10px;
}

.options {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.option-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.answer-mark {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  border: 1px solid #ddd6ee;
  background: #fff;
  color: #8b86a3;
  cursor: pointer;
  font-size: 13px;
  flex-shrink: 0;
  transition: all 0.15s;
}

.answer-mark.on {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
  box-shadow: 0 4px 10px rgba(109, 74, 255, 0.3);
}

.side-panel {
  align-self: start;
}

.field-label {
  font-size: 13px;
  color: #4b4560;
  margin-bottom: 8px;
  font-weight: 500;
}

.status-toggle {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.link-editor {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 10px;
  border: 1px solid var(--border);
  border-radius: 10px;
  margin-bottom: 8px;
  align-items: flex-start;
}

.link-editor .el-select {
  width: 100%;
}

.empty-tip {
  font-size: 12px;
  color: var(--warning);
  background: #fffbeb;
  border-radius: 8px;
  padding: 10px;
  margin-top: 10px;
}

.side-summary {
  margin-top: 22px;
  border-top: 1px dashed var(--border);
  padding-top: 16px;
}

.summary-title {
  font-size: 12px;
  color: var(--muted);
  margin-bottom: 8px;
}

.preview-stem {
  font-size: 13px;
  line-height: 1.7;
  background: #faf9ff;
  border-radius: 8px;
  padding: 12px;
}

.preview-answer {
  margin-top: 8px;
  font-size: 12px;
  color: var(--success);
}
</style>
