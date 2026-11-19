<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2>机构管理</h2>
        <p>维护平台组织机构，机构是学生与账号的归属单位，也是角色数据权限的分配单元。</p>
      </div>
      <div class="toolbar-right">
        <el-button :icon="'Download'" @click="templateVisible = true">下载模板</el-button>
        <el-button :icon="'Upload'" @click="importVisible = true">批量导入</el-button>
        <el-button type="primary" :icon="'Plus'" @click="openCreate">新建机构</el-button>
      </div>
    </div>

    <div class="panel">
      <div class="filters">
        <el-input
          v-model="filters.keyword"
          placeholder="搜索机构名称"
          clearable
          maxlength="30"
          style="width: 220px"
          @keyup.enter="search"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="filters.status" placeholder="请选择状态" clearable style="width: 140px" @change="search">
          <el-option label="启用" value="enabled" />
          <el-option label="停用" value="disabled" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <el-button @click="reset">重置</el-button>
      </div>

      <el-table :data="items" v-loading="loading">
        <el-table-column prop="name" label="机构名称" min-width="200" show-overflow-tooltip />
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <span :class="row.status === 'enabled' ? 'text-success' : 'muted'">
              {{ row.status === 'enabled' ? '启用' : '停用' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="student_count" label="关联学生数" width="110" />
        <el-table-column prop="updated_at" label="更新时间" width="170" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <button class="link-btn" @click="openEdit(row)">编辑</button>
            <button class="link-btn danger" @click="remove(row)">删除</button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        @current-change="load"
        @size-change="search"
      />
    </div>

    <el-dialog v-model="formVisible" :title="editing ? '编辑机构' : '新建机构'" width="480px">
      <el-form :model="form" label-width="84px">
        <el-form-item label="机构名称" required>
          <el-input v-model="form.name" maxlength="30" placeholder="请输入机构名称" show-word-limit />
        </el-form-item>
        <el-form-item label="状态" required>
          <el-radio-group v-model="form.status">
            <el-radio value="enabled">启用</el-radio>
            <el-radio value="disabled">停用</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="formVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitForm">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="templateVisible" title="下载模板" width="480px">
      <div class="soft-card template-card">
        <el-icon size="28"><Document /></el-icon>
        <div>
          <strong>机构导入模板.xlsx</strong>
          <div class="muted">包含「机构名称 / 状态」两列及示例行</div>
        </div>
      </div>
      <ul class="tips">
        <li>一行一个机构，名称不超过30个字符且不可重名。</li>
        <li>状态填写「启用 / 停用」，留空默认启用。</li>
      </ul>
      <template #footer>
        <el-button @click="templateVisible = false">取消</el-button>
        <el-button type="primary" :icon="'Download'" @click="downloadTemplate">下载 xlsx</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="importVisible" title="批量导入机构" width="560px">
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
import { ElMessage, ElMessageBox } from 'element-plus'
import { orgApi } from '../api'
import { downloadFile } from '../utils/download'

const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const saving = ref(false)
const filters = reactive({ keyword: '', status: '' })
const formVisible = ref(false)
const editing = ref(null)
const form = reactive({ name: '', status: 'enabled' })
const templateVisible = ref(false)
const importVisible = ref(false)
const fileList = ref([])
const importResult = ref(null)
let importFile = null

async function load() {
  loading.value = true
  try {
    const data = await orgApi.list({
      keyword: filters.keyword.trim(),
      status: filters.status,
      page: page.value,
      page_size: pageSize.value
    })
    items.value = data.items
    total.value = data.total
    if (!items.value.length && page.value > 1) {
      page.value = 1
      await load()
    }
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

function reset() {
  filters.keyword = ''
  filters.status = ''
  search()
}

function openCreate() {
  editing.value = null
  Object.assign(form, { name: '', status: 'enabled' })
  formVisible.value = true
}

function openEdit(row) {
  editing.value = row
  Object.assign(form, { name: row.name, status: row.status })
  formVisible.value = true
}

async function submitForm() {
  const name = form.name.trim()
  if (!name) return ElMessage.warning('请输入机构名称')
  if (name.length > 30) return ElMessage.warning('机构名称不能超过30个字符')
  saving.value = true
  try {
    if (editing.value) {
      await orgApi.update(editing.value.id, { name, status: form.status })
    } else {
      await orgApi.create({ name, status: form.status })
    }
    ElMessage.success('操作成功')
    formVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm('请确认是否删除当前机构，删除后不可恢复。', '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除'
  })
  await orgApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

function downloadTemplate() {
  downloadFile('/admin/orgs/template', '机构导入模板.xlsx')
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
    importResult.value = await orgApi.import(importFile)
    ElMessage.success('导入处理完成')
    load()
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.template-card {
  display: flex;
  align-items: center;
  gap: 12px;
  color: var(--brand);
}

.template-card strong {
  color: var(--text);
}

.tips {
  margin: 12px 0 0;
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
  padding: 8px 10px;
}
</style>
