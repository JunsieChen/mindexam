<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2>考核大纲</h2>
        <p>维护考核大纲及分类结构，大纲是题库、组卷的关联基础。</p>
      </div>
      <div class="toolbar-right">
        <el-button :icon="'Download'" @click="downloadTemplate">下载模板</el-button>
        <el-button :icon="'Upload'" @click="importVisible = true">导入大纲</el-button>
        <el-button type="primary" :icon="'Plus'" @click="openCreate">新增大纲</el-button>
      </div>
    </div>

    <div class="panel">
      <div class="filters">
        <el-input v-model="filters.name" placeholder="搜索大纲名称" clearable @keyup.enter="search">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 150px" @change="search">
          <el-option label="草稿" value="draft" />
          <el-option label="启用" value="enabled" />
          <el-option label="停用" value="disabled" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <el-button @click="reset">重置</el-button>
      </div>

      <el-table :data="items" v-loading="loading">
        <el-table-column label="大纲名称" min-width="200">
          <template #default="{ row }">
            <span class="link-name" @click="router.push(`/syllabus/${row.id}`)">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column label="层级" width="90">
          <template #default="{ row }">{{ row.level }} 级</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" effect="plain" size="small">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="关联题目" width="110">
          <template #default="{ row }">{{ row.question_count }} 题</template>
        </el-table-column>
        <el-table-column label="分类覆盖率" width="130">
          <template #default="{ row }">
            <span :class="row.coverage > 0 ? 'strong' : 'muted'">{{ row.coverage }}%</span>
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="最后更新" width="170" />
        <el-table-column label="操作" width="230" fixed="right">
          <template #default="{ row }">
            <button class="link-btn" @click="router.push(`/syllabus/${row.id}`)">编辑结构</button>
            <button class="link-btn" @click="openRename(row)">重命名</button>
            <button class="link-btn" @click="openPublish(row)">发布</button>
            <button class="link-btn danger" @click="remove(row)">删除</button>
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

    <el-dialog v-model="createVisible" title="新增大纲" width="460px">
      <el-form :model="createForm" label-width="90px">
        <el-form-item label="大纲名称" required>
          <el-input v-model="createForm.name" maxlength="30" show-word-limit placeholder="最多30个字符" />
        </el-form-item>
        <el-form-item label="大纲层级" required>
          <el-select v-model="createForm.level" style="width: 100%">
            <el-option v-for="n in 5" :key="n" :label="`${n} 级`" :value="n" />
          </el-select>
        </el-form-item>
      </el-form>
      <div class="form-tip">创建后为草稿状态，需配置分类结构并发布后才可被题库关联。</div>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitCreate">创建并配置</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="renameVisible" title="重命名大纲" width="420px">
      <el-input v-model="renameForm.name" maxlength="30" show-word-limit placeholder="请输入新名称" />
      <template #footer>
        <el-button @click="renameVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitRename">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="publishVisible" title="发布大纲" width="440px">
      <p class="muted" style="margin-top: 0">发布后大纲可用于题目关联；停用后不可新增关联，已关联题目不受影响。</p>
      <el-radio-group v-model="publishStatus">
        <el-radio value="enabled">发布并启用</el-radio>
        <el-radio value="disabled">发布并停用</el-radio>
      </el-radio-group>
      <template #footer>
        <el-button @click="publishVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitPublish">确认发布</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="importVisible" title="导入考核大纲" width="480px">
      <div class="soft-card import-tip">
        <strong>导入说明</strong>
        <ul>
          <li>模板文件对应一份完整大纲，文件名作为大纲名称。</li>
          <li>支持 1-5 级分类，导入后为草稿状态。</li>
          <li>存在任意错误数据时整份文件不导入。</li>
        </ul>
      </div>
      <el-upload
        drag
        :auto-upload="false"
        :show-file-list="true"
        :limit="1"
        accept=".xlsx,.xlsm,.csv"
        :on-change="onFileChange"
        :file-list="fileList"
      >
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">将文件拖到此处，或 <em>点击上传</em></div>
        <template #tip><div class="el-upload__tip">仅支持 xlsx / csv，单个文件不超过 5MB</div></template>
      </el-upload>
      <template #footer>
        <el-button @click="importVisible = false">取消</el-button>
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
import { syllabusApi } from '../api'
import { downloadFile } from '../utils/download'

const router = useRouter()
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const saving = ref(false)
const filters = reactive({ name: '', status: '' })

const createVisible = ref(false)
const createForm = reactive({ name: '', level: 3 })
const renameVisible = ref(false)
const renameForm = reactive({ id: null, name: '' })
const publishVisible = ref(false)
const publishStatus = ref('enabled')
const publishId = ref(null)
const importVisible = ref(false)
const fileList = ref([])
let importFile = null

const statusText = (s) => ({ draft: '草稿', enabled: '启用', disabled: '停用' }[s] || s)
const statusType = (s) => ({ draft: 'info', enabled: 'success', disabled: 'warning' }[s] || 'info')

async function load() {
  loading.value = true
  try {
    const data = await syllabusApi.list({ name: filters.name, status: filters.status, page: page.value, page_size: pageSize.value })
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
  search()
}

function openCreate() {
  createForm.name = ''
  createForm.level = 3
  createVisible.value = true
}

async function submitCreate() {
  if (!createForm.name.trim()) return ElMessage.warning('请输入大纲名称')
  saving.value = true
  try {
    const data = await syllabusApi.create({ name: createForm.name.trim(), level: createForm.level })
    ElMessage.success('创建成功，请配置大纲结构')
    createVisible.value = false
    router.push(`/syllabus/${data.id}`)
  } finally {
    saving.value = false
  }
}

function openRename(row) {
  renameForm.id = row.id
  renameForm.name = row.name
  renameVisible.value = true
}

async function submitRename() {
  if (!renameForm.name.trim()) return ElMessage.warning('请输入大纲名称')
  saving.value = true
  try {
    await syllabusApi.rename(renameForm.id, { name: renameForm.name.trim() })
    ElMessage.success('修改成功')
    renameVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

function openPublish(row) {
  publishId.value = row.id
  publishStatus.value = row.status === 'disabled' ? 'disabled' : 'enabled'
  publishVisible.value = true
}

async function submitPublish() {
  saving.value = true
  try {
    await syllabusApi.publish(publishId.value, { status: publishStatus.value })
    ElMessage.success('发布成功')
    publishVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(`确认删除大纲「${row.name}」吗？删除后不可恢复。`, '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除'
  })
  await syllabusApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

async function downloadTemplate() {
  await downloadFile('/admin/syllabi/template', 'syllabus_template.xlsx')
}

function onFileChange(file) {
  importFile = file.raw
  fileList.value = [file]
}

async function submitImport() {
  if (!importFile) return ElMessage.warning('请选择导入文件')
  saving.value = true
  try {
    const data = await syllabusApi.import(importFile)
    ElMessage.success(data.message)
    importVisible.value = false
    fileList.value = []
    importFile = null
    load()
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.link-name {
  color: var(--brand);
  cursor: pointer;
  font-weight: 500;
}

.import-tip {
  margin-bottom: 14px;
  font-size: 12.5px;
  color: #6f6a86;
  line-height: 1.8;
}

.import-tip ul {
  margin: 8px 0 0;
  padding-left: 18px;
}
</style>
