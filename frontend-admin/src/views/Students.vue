<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2>学生管理</h2>
        <p>维护考生档案，手机号即考生端登录账号，全平台唯一。</p>
      </div>
      <div class="toolbar-right">
        <el-button :icon="'Download'" @click="templateVisible = true">下载模板</el-button>
        <el-button :icon="'Upload'" @click="importVisible = true">批量导入</el-button>
        <el-button type="primary" :icon="'Plus'" @click="openCreate">新建学生</el-button>
      </div>
    </div>

    <div class="panel">
      <div class="filters">
        <el-input
          v-model="filters.keyword"
          placeholder="搜索姓名 / 手机号"
          clearable
          maxlength="30"
          style="width: 220px"
          @keyup.enter="search"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="filters.org_id" placeholder="全部机构" clearable style="width: 200px" @change="search">
          <el-option v-for="o in allOrgs" :key="o.id" :label="o.status === 'disabled' ? `${o.name}（停用）` : o.name" :value="o.id" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <el-button @click="reset">重置</el-button>
      </div>

      <el-table :data="items" v-loading="loading">
        <el-table-column label="学生姓名" min-width="140" show-overflow-tooltip>
          <template #default="{ row }">{{ row.name }}</template>
        </el-table-column>
        <el-table-column label="手机号" width="190">
          <template #header>
            <div class="phone-head">
              <span>手机号</span>
              <button class="mask-btn" @click="toggleMask">{{ phoneMask ? '明文' : '密文' }}</button>
            </div>
          </template>
          <template #default="{ row }">{{ phoneMask ? maskPhone(row.phone) : row.phone }}</template>
        </el-table-column>
        <el-table-column prop="org_name" label="所属机构" min-width="160" show-overflow-tooltip>
          <template #default="{ row }">{{ row.org_name || '-' }}</template>
        </el-table-column>
        <el-table-column prop="created_at" label="更新时间" width="170" />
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

    <el-dialog v-model="formVisible" :title="editing ? '编辑学生' : '新建学生'" width="520px">
      <el-form :model="form" label-width="88px">
        <el-form-item label="姓名" required>
          <el-input v-model="form.name" maxlength="20" placeholder="请输入姓名" show-word-limit />
        </el-form-item>
        <el-form-item label="手机号" required>
          <el-input v-model="form.phone" :disabled="!!editing" maxlength="11" placeholder="请输入11位手机号" @input="onPhoneInput" />
          <div class="form-tip">手机号即考生登录账号，全平台唯一，创建后不可修改</div>
        </el-form-item>
        <el-form-item label="所属机构" required>
          <el-select v-model="form.org_id" placeholder="请选择所属机构" style="width: 100%">
            <el-option
              v-for="o in formOrgs"
              :key="o.id"
              :label="o.status === 'disabled' ? `${o.name}（停用）` : o.name"
              :value="o.id"
              :disabled="o.status === 'disabled'"
            />
          </el-select>
          <div class="form-tip">仅可选择「启用」状态的机构</div>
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
          <strong>学生导入模板.xlsx</strong>
          <div class="muted">包含「姓名 / 手机号 / 所属机构」三列及示例行</div>
        </div>
      </div>
      <ul class="tips">
        <li>一行一名考生，姓名不超过20个字符。</li>
        <li>手机号为11位数字，全平台唯一。</li>
        <li>所属机构须与机构管理中已存在的机构名称完全一致。</li>
      </ul>
      <template #footer>
        <el-button @click="templateVisible = false">取消</el-button>
        <el-button type="primary" :icon="'Download'" @click="downloadTemplate">下载 xlsx</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="importVisible" title="批量导入学生" width="560px">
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
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { orgApi, studentApi } from '../api'
import { downloadFile } from '../utils/download'

const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const saving = ref(false)
const allOrgs = ref([])
const filters = reactive({ keyword: '', org_id: null })
const phoneMask = ref(localStorage.getItem('phone_mask') !== '0')

const formVisible = ref(false)
const editing = ref(null)
const form = reactive({ name: '', phone: '', org_id: null })

const templateVisible = ref(false)
const importVisible = ref(false)
const fileList = ref([])
const importResult = ref(null)
let importFile = null

const formOrgs = computed(() => allOrgs.value)

function maskPhone(phone) {
  return phone ? phone.replace(/(\d{3})\d{4}(\d{4})/, '$1****$2') : ''
}

function toggleMask() {
  phoneMask.value = !phoneMask.value
  localStorage.setItem('phone_mask', phoneMask.value ? '1' : '0')
}

async function load() {
  loading.value = true
  try {
    const data = await studentApi.list({
      keyword: filters.keyword.trim(),
      org_id: filters.org_id || undefined,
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
  filters.org_id = null
  search()
}

function openCreate() {
  editing.value = null
  Object.assign(form, { name: '', phone: '', org_id: null })
  formVisible.value = true
}

function openEdit(row) {
  editing.value = row
  Object.assign(form, { name: row.name, phone: row.phone, org_id: row.org_id })
  formVisible.value = true
}

function onPhoneInput(value) {
  form.phone = value.replace(/\D/g, '').slice(0, 11)
}

async function submitForm() {
  if (!form.name.trim()) return ElMessage.warning('请输入姓名')
  if (form.name.trim().length > 20) return ElMessage.warning('姓名不能超过20个字符')
  if (!editing.value && !/^1[3-9]\d{9}$/.test(form.phone)) return ElMessage.warning('请输入正确的11位手机号')
  if (!form.org_id) return ElMessage.warning('请选择所属机构')
  saving.value = true
  try {
    const payload = { name: form.name.trim(), phone: form.phone, org_id: form.org_id }
    if (editing.value) {
      await studentApi.update(editing.value.id, payload)
    } else {
      await studentApi.create(payload)
    }
    ElMessage.success('操作成功')
    formVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm(
    '请确认是否删除当前学生，删除后不可恢复；该学生已产生的考试成绩与入场记录将保留（含姓名、手机号、所属机构）。',
    '删除确认',
    { type: 'warning', confirmButtonText: '确认删除' }
  )
  await studentApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

function downloadTemplate() {
  downloadFile('/admin/students/template', '学生导入模板.xlsx')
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
    importResult.value = await studentApi.import(importFile)
    ElMessage.success('导入处理完成')
    load()
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  allOrgs.value = await orgApi.options({ include_disabled: true })
  load()
})
</script>

<style scoped>
.phone-head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.mask-btn {
  border: none;
  background: var(--brand-soft);
  color: var(--brand);
  font-size: 11px;
  border-radius: 6px;
  padding: 1px 6px;
  cursor: pointer;
}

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
