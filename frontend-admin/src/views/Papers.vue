<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2>试卷管理</h2>
        <p>按大纲与分类范围组卷，支持随机抽题和手动选题。</p>
      </div>
      <el-button type="primary" :icon="'Plus'" @click="router.push('/papers/new')">新建试卷</el-button>
    </div>

    <div class="panel">
      <div class="filters">
        <el-input v-model="filters.name" placeholder="搜索试卷名称" clearable style="width: 220px" @keyup.enter="search">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 140px" @change="search">
          <el-option label="草稿" value="draft" />
          <el-option label="已启用" value="enabled" />
          <el-option label="已停用" value="disabled" />
        </el-select>
        <el-select v-model="filters.syllabus_id" placeholder="全部大纲" clearable style="width: 180px" @change="search">
          <el-option v-for="s in syllabi" :key="s.id" :label="s.name" :value="s.id" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <el-button @click="reset">重置</el-button>
      </div>

      <el-table :data="items" v-loading="loading">
        <el-table-column label="试卷名称" min-width="190">
          <template #default="{ row }">
            <span class="link-name" @click="router.push(`/papers/${row.id}/edit`)">{{ row.name }}</span>
            <el-tag v-if="row.ref_exam" size="small" effect="plain" type="warning" style="margin-left: 6px">被引用</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="syllabus_name" label="关联大纲" min-width="140" />
        <el-table-column label="组卷方式" width="100">
          <template #default="{ row }">{{ row.mode === 'random' ? '随机抽题' : '手动选题' }}</template>
        </el-table-column>
        <el-table-column prop="question_count" label="题目数" width="85" />
        <el-table-column label="总分" width="80">
          <template #default="{ row }">{{ row.total_score }} 分</template>
        </el-table-column>
        <el-table-column label="状态" width="95">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" effect="plain" size="small">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="165" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <button class="link-btn" @click="preview(row)">预览</button>
            <button class="link-btn" @click="router.push(`/papers/${row.id}/edit`)">编辑</button>
            <button class="link-btn" @click="toggleStatus(row)">{{ row.status === 'enabled' ? '停用' : '启用' }}</button>
            <button class="link-btn danger" :disabled="row.ref_exam" :title="row.ref_exam ? '已被考试引用，不可删除' : ''" @click="remove(row)">
              删除
            </button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="load"
      />
    </div>

    <el-dialog v-model="previewVisible" :title="`试卷预览 · ${previewData?.name || ''}`" width="760px" top="6vh">
      <div v-if="previewData" class="preview">
        <div class="preview-head">
          <div>
            <strong>{{ previewData.name }}</strong>
            <span class="muted"> · {{ previewData.syllabus_name }}</span>
          </div>
          <div class="muted">{{ previewData.question_count }} 题 / {{ previewData.total_score }} 分</div>
        </div>
        <div v-for="(q, i) in previewData.questions" :key="q.id" class="preview-q">
          <div class="q-title">
            <span class="q-no">{{ i + 1 }}</span>
            <el-tag size="small" effect="plain">{{ typeText(q.type) }}</el-tag>
            <span class="q-score">{{ q.score }} 分</span>
          </div>
          <div class="q-stem">{{ q.stem }}</div>
          <div class="q-options">
            <span v-for="o in q.options" :key="o.key" :class="{ right: q.answer.includes(o.key) }">
              {{ o.key }}. {{ o.content }}
            </span>
          </div>
          <div class="q-analysis" v-if="q.analysis">解析：{{ q.analysis }}</div>
        </div>
      </div>
      <template #footer><el-button type="primary" @click="previewVisible = false">关闭</el-button></template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { paperApi, syllabusApi } from '../api'

const router = useRouter()
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const syllabi = ref([])
const filters = reactive({ name: '', status: '', syllabus_id: null })
const previewVisible = ref(false)
const previewData = ref(null)

const statusText = (s) => ({ draft: '草稿', enabled: '已启用', disabled: '已停用' }[s] || s)
const statusType = (s) => ({ draft: 'info', enabled: 'success', disabled: 'warning' }[s] || 'info')
const typeText = (t) => ({ single: '单选题', multiple: '多选题', judge: '判断题' }[t] || t)

async function load() {
  loading.value = true
  try {
    const data = await paperApi.list({ ...filters, page: page.value, page_size: pageSize.value })
    items.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

function reset() {
  filters.name = ''
  filters.status = ''
  filters.syllabus_id = null
  search()
}

async function preview(row) {
  previewData.value = await paperApi.detail(row.id)
  previewVisible.value = true
}

async function toggleStatus(row) {
  const next = row.status === 'enabled' ? 'disabled' : 'enabled'
  await paperApi.publish(row.id, next)
  ElMessage.success(next === 'enabled' ? '试卷已启用' : '试卷已停用')
  load()
}

async function remove(row) {
  await ElMessageBox.confirm(`确认删除试卷「${row.name}」吗？`, '删除确认', { type: 'warning', confirmButtonText: '确认删除' })
  await paperApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

onMounted(async () => {
  syllabi.value = await syllabusApi.options()
  load()
})
</script>

<style scoped>
.link-name {
  color: var(--brand);
  cursor: pointer;
}

.preview-head {
  display: flex;
  justify-content: space-between;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 16px;
}

.preview-q {
  padding: 14px 0;
  border-bottom: 1px dashed #f0ecfa;
}

.q-title {
  display: flex;
  align-items: center;
  gap: 8px;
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

.q-score {
  font-size: 12px;
  color: var(--muted);
}

.q-stem {
  margin: 8px 0;
  line-height: 1.7;
}

.q-options {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 13px;
  color: #6f6a86;
}

.q-options .right {
  color: var(--success);
}

.q-analysis {
  margin-top: 8px;
  font-size: 12px;
  color: var(--muted);
  background: #faf9ff;
  border-radius: 8px;
  padding: 8px 10px;
}
</style>
