<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2>账号管理</h2>
        <p>维护系统登录账号，角色决定账号可见的菜单与数据范围。</p>
      </div>
      <el-button type="primary" :icon="'Plus'" @click="openCreate">新建账号</el-button>
    </div>

    <div class="panel">
      <div class="filters">
        <el-input
          v-model="filters.keyword"
          placeholder="搜索账号 / 姓名"
          clearable
          maxlength="30"
          style="width: 220px"
          @keyup.enter="search"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="filters.role_id" placeholder="全部角色" clearable style="width: 180px" @change="search">
          <el-option
            v-for="r in roles"
            :key="r.id"
            :label="r.status === 'disabled' ? `${r.name}（停用）` : r.name"
            :value="r.id"
          />
        </el-select>
        <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 140px" @change="search">
          <el-option label="启用" value="enabled" />
          <el-option label="停用" value="disabled" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <el-button @click="reset">重置</el-button>
      </div>

      <el-table :data="items" v-loading="loading">
        <el-table-column prop="username" label="账号" width="160" />
        <el-table-column prop="name" label="姓名" min-width="130" show-overflow-tooltip />
        <el-table-column prop="role_name" label="角色" min-width="150">
          <template #default="{ row }">{{ row.role_name || '-' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <span :class="row.status === 'enabled' ? 'text-success' : 'muted'">
              {{ row.status === 'enabled' ? '启用' : '停用' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="更新时间" width="170" />
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <button class="link-btn" @click="openEdit(row)">编辑</button>
            <button class="link-btn" @click="resetPassword(row)">重置密码</button>
            <button class="link-btn" @click="kick(row)">强制下线</button>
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

    <el-dialog v-model="formVisible" :title="editing ? '编辑账号' : '新建账号'" width="520px">
      <el-form :model="form" label-width="84px">
        <el-form-item label="账号" required>
          <el-input
            v-model="form.username"
            :disabled="!!editing"
            maxlength="20"
            placeholder="请输入6-20位字母、数字或下划线"
          />
          <div v-if="!editing" class="form-tip">账号创建后不可修改，初始密码为 12345678</div>
        </el-form-item>
        <el-form-item label="姓名" required>
          <el-input v-model="form.name" maxlength="20" placeholder="请输入姓名" show-word-limit />
        </el-form-item>
        <el-form-item label="角色" required>
          <el-select v-model="form.role_id" placeholder="请选择角色" style="width: 100%">
            <el-option
              v-for="r in roles"
              :key="r.id"
              :label="r.status === 'disabled' ? `${r.name}（停用）` : r.name"
              :value="r.id"
              :disabled="r.status === 'disabled' && r.id !== form.role_id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="状态" required>
          <el-radio-group v-model="form.status" :disabled="isSelf(editing)">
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
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { accountApi, roleApi } from '../api'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const saving = ref(false)
const roles = ref([])
const filters = reactive({ keyword: '', role_id: null, status: '' })
const formVisible = ref(false)
const editing = ref(null)
const form = reactive({ username: '', name: '', role_id: null, status: 'enabled' })

const isSelf = (row) => !!row && row.username === auth.user?.username

async function load() {
  loading.value = true
  try {
    const data = await accountApi.list({
      keyword: filters.keyword.trim(),
      role_id: filters.role_id || undefined,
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
  filters.role_id = null
  filters.status = ''
  search()
}

function openCreate() {
  editing.value = null
  Object.assign(form, { username: '', name: '', role_id: null, status: 'enabled' })
  formVisible.value = true
}

function openEdit(row) {
  editing.value = row
  Object.assign(form, {
    username: row.username,
    name: row.name,
    role_id: row.role_id,
    status: row.status
  })
  formVisible.value = true
}

async function submitForm() {
  const name = form.name.trim()
  if (!editing.value && !/^[A-Za-z0-9_]{6,20}$/.test(form.username.trim())) {
    return ElMessage.warning('账号为6-20位字母、数字或下划线')
  }
  if (!name) return ElMessage.warning('请输入姓名')
  if (!form.role_id) return ElMessage.warning('请选择角色')
  saving.value = true
  try {
    if (editing.value) {
      await accountApi.update(editing.value.id, { name, role_id: form.role_id, status: form.status })
    } else {
      const res = await accountApi.create({
        username: form.username.trim(),
        name,
        role_id: form.role_id,
        status: form.status
      })
      ElMessage.success(res.message || '账号创建成功')
    }
    if (editing.value) ElMessage.success('操作成功')
    formVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function resetPassword(row) {
  const self = isSelf(row)
  await ElMessageBox.confirm(
    `请确认是否重置「${row.username}（${row.name}）」的登录密码？重置后密码恢复为初始密码 12345678，该账号所有已登录会话立即失效，需使用初始密码重新登录。`,
    '重置密码',
    { type: 'warning', confirmButtonText: '确认重置' }
  )
  await accountApi.reset(row.id)
  if (self) {
    ElMessage.success('密码已重置，请重新登录')
    auth.clear()
    setTimeout(() => router.replace('/login'), 800)
    return
  }
  ElMessage.success('密码已重置，该账号需使用初始密码重新登录')
}

async function kick(row) {
  await ElMessageBox.confirm(`确认强制「${row.username}（${row.name}）」下线吗？`, '强制下线', {
    type: 'warning',
    confirmButtonText: '确认下线'
  })
  await accountApi.kick(row.id)
  ElMessage.success('该账号当前会话已强制下线')
}

async function remove(row) {
  const self = isSelf(row)
  await ElMessageBox.confirm('请确认是否删除当前账号，删除后不可恢复。', '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除'
  })
  await accountApi.remove(row.id)
  if (self) {
    ElMessage.success('删除成功，已退出登录')
    auth.clear()
    setTimeout(() => router.replace('/login'), 800)
    return
  }
  ElMessage.success('删除成功')
  load()
}

onMounted(async () => {
  const data = await roleApi.list({ page: 1, page_size: 100 })
  roles.value = data.items
  load()
})
</script>
