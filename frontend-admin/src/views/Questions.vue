<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2>题库管理</h2>
        <p>维护考试题目，题目需关联启用状态大纲的末级分类。</p>
      </div>
      <div class="toolbar-right">
        <el-button :icon="'Download'" @click="downloadTemplate">下载模板</el-button>
        <el-button :icon="'Upload'" @click="importVisible = true">导入题目</el-button>
        <el-button type="primary" :icon="'Plus'" @click="router.push('/questions/new')">新增题目</el-button>
      </div>
    </div>

    <div class="panel">
      <div class="filters">
        <el-input v-model="filters.stem" placeholder="搜索题干" clearable style="width: 220px" @keyup.enter="search">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="filters.type" placeholder="全部题型" clearable style="width: 130px" @change="search">
          <el-option label="单选题" value="single" />
          <el-option label="多选题" value="multiple" />
          <el-option label="判断题" value="judge" />
        </el-select>
        <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 130px" @change="search">
          <el-option label="启用" value="enabled" />
          <el-option label="停用" value="disabled" />
        </el-select>
        <el-select v-model="filters.syllabus_id" placeholder="全部大纲" clearable style="width: 170px" @change="onSyllabusChange">
          <el-option v-for="s in syllabi" :key="s.id" :label="s.name" :value="s.id" />
        </el-select>
        <el-select v-model="filters.category_id" placeholder="全部分类" clearable style="width: 190px" @change="search">
          <el-option v-for="c in leaves" :key="c.id" :label="c.path" :value="c.id" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <el-button @click="reset">重置</el-button>
      </div>

      <div class="toolbar">
        <div class="toolbar-left">
          <span class="muted">共 {{ total }} 道题</span>
        </div>
        <div class="toolbar-right">
          <el-button size="small" :disabled="!selection.length" @click="batchStatus('enabled')">批量启用</el-button>
          <el-button size="small" :disabled="!selection.length" @click="batchStatus('disabled')">批量停用</el-button>
        </div>
      </div>

      <el-table :data="items" v-loading="loading" @selection-change="(rows) => (selection = rows)">
        <el-table-column type="selection" width="46" />
        <el-table-column label="题干" min-width="320">
          <template #default="{ row }">
            <div class="stem" @click="router.push(`/questions/${row.id}/edit`)">{{ row.stem }}</div>
            <div class="stem-meta">
              <span v-if="row.images?.length" class="muted">含图片 · </span>
              <span class="muted">{{ row.answer?.join('、') || '-' }} 项为正确答案</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="题型" width="90">
          <template #default="{ row }">
            <el-tag :type="typeTag(row.type)" effect="plain" size="small">{{ row.type_label }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="关联大纲 / 分类" min-width="220">
          <template #default="{ row }">
            <div v-for="link in row.links" :key="link.syllabus_id" class="link-row">
              <span class="strong">{{ link.syllabus_name }}</span>
              <span class="muted"> / {{ link.category_name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="使用" width="90">
          <template #default="{ row }">
            <span>{{ row.used_times }} 次</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'enabled' ? 'success' : 'info'" effect="plain" size="small">
              {{ row.status === 'enabled' ? '启用' : '停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="165" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <button class="link-btn" @click="router.push(`/questions/${row.id}/edit`)">编辑</button>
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

    <el-dialog v-model="importVisible" title="导入题目" width="560px">
      <div class="soft-card">
        <strong>导入说明</strong>
        <ul class="tips">
          <li>题型填「单选 / 多选 / 判断」，正确答案填选项序号（1=选项一），多选逗号分隔。</li>
          <li>判断题答案填「正确 / 错误」，选项固定为两项。</li>
          <li>关联大纲须为启用状态，「分类路径」须为末级分类且与系统一致。</li>
          <li>存在错误行时仅跳过该行，其余数据正常导入。</li>
        </ul>
      </div>
      <el-upload
        drag
        :auto-upload="false"
        :limit="1"
        accept=".xlsx,.xlsm,.csv"
        :on-change="onFileChange"
        :file-list="fileList"
      >
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">将文件拖到此处，或 <em>点击上传</em></div>
      </el-upload>
      <div v-if="importResult" class="import-result">
        <el-alert
          :title="`导入完成：成功 ${importResult.imported} 条，失败 ${importResult.failed} 条`"
          :type="importResult.failed ? 'warning' : 'success'"
          :closable="false"
          show-icon
        />
        <div v-if="importResult.failed" class="fail-list">
          <div v-for="r in importResult.results.filter((x) => !x.success)" :key="r.line">
            第 {{ r.line }} 行：{{ r.message }}
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="importVisible = false">关闭</el-button>
        <el-button :icon="'Download'" @click="downloadTemplate">下载模板</el-button>
        <el-button type="primary" :loading="saving" @click="submitImport">开始导入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { questionApi, syllabusApi } from '../api'
import { downloadFile } from '../utils/download'

const router = useRouter()
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const saving = ref(false)
const selection = ref([])
const filters = reactive({ stem: '', type: '', status: '', syllabus_id: null, category_id: null })
const syllabi = ref([])
const leaves = ref([])
const importVisible = ref(false)
const fileList = ref([])
const importResult = ref(null)
let importFile = null

const typeTag = (t) => ({ single: '', multiple: 'warning', judge: 'success' }[t] || 'info')

async function load() {
  loading.value = true
  try {
    const data = await questionApi.list({
      stem: filters.stem,
      type: filters.type,
      status: filters.status,
      syllabus_id: filters.syllabus_id,
      category_id: filters.category_id,
      page: page.value,
      page_size: pageSize.value
    })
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
  filters.stem = ''
  filters.type = ''
  filters.status = ''
  filters.syllabus_id = null
  filters.category_id = null
  leaves.value = []
  search()
}

function onSyllabusChange(id) {
  filters.category_id = null
  leaves.value = syllabi.value.find((s) => s.id === id)?.leaves || []
  search()
}

async function batchStatus(status) {
  await questionApi.batchStatus({ ids: selection.value.map((r) => r.id), status })
  ElMessage.success('操作成功')
  load()
}

async function remove(row) {
  await ElMessageBox.confirm('确认删除该题目吗？删除后不可恢复。', '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除'
  })
  await questionApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

async function downloadTemplate() {
  await downloadFile('/admin/questions/template', 'question_template.xlsx')
}

function onFileChange(file) {
  importFile = file.raw
  fileList.value = [file]
  importResult.value = null
}

async function submitImport() {
  if (!importFile) return ElMessage.warning('请选择导入文件')
  saving.value = true
  try {
    importResult.value = await questionApi.import(importFile)
    ElMessage.success('导入处理完成')
    load()
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  syllabi.value = await syllabusApi.options()
  load()
})
</script>

<style scoped>
.stem {
  cursor: pointer;
  color: var(--text);
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.stem:hover {
  color: var(--brand);
}

.stem-meta {
  margin-top: 4px;
  font-size: 11px;
}

.link-row {
  font-size: 12.5px;
  line-height: 1.7;
}

.tips {
  margin: 8px 0 0;
  padding-left: 18px;
  font-size: 12.5px;
  color: #6f6a86;
  line-height: 1.8;
}

.import-result {
  margin-top: 14px;
}

.fail-list {
  margin-top: 10px;
  max-height: 160px;
  overflow-y: auto;
  font-size: 12px;
  color: var(--danger);
  line-height: 1.8;
  background: #fff7f7;
  border-radius: 8px;
  padding: 10px 12px;
}
</style>
