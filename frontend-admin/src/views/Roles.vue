<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2>角色管理</h2>
        <p>维护角色的数据权限（机构范围）与菜单权限，账号通过绑定角色获得权限。</p>
      </div>
      <el-button type="primary" :icon="'Plus'" @click="openCreate">新增角色</el-button>
    </div>

    <div class="panel">
      <div class="filters">
        <el-input
          v-model="filters.keyword"
          placeholder="搜索角色名称"
          clearable
          maxlength="30"
          style="width: 220px"
          @keyup.enter="search"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 140px" @change="search">
          <el-option label="启用" value="enabled" />
          <el-option label="停用" value="disabled" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <el-button @click="reset">重置</el-button>
      </div>

      <el-table :data="items" v-loading="loading">
        <el-table-column prop="name" label="角色名称" min-width="160" show-overflow-tooltip />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <span :class="row.status === 'enabled' ? 'text-success' : 'muted'">
              {{ row.status === 'enabled' ? '启用' : '停用' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="org_scope_text" label="数据权限" min-width="200" show-overflow-tooltip />
        <el-table-column label="菜单权限" width="110">
          <template #default="{ row }">{{ row.menu_perms.length }} 项</template>
        </el-table-column>
        <el-table-column prop="account_count" label="关联账号" width="100" />
        <el-table-column prop="updated_at" label="更新时间" width="170" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <button class="link-btn" @click="openEdit(row)">编辑</button>
            <button class="link-btn danger" :disabled="row.account_count > 0" :title="row.account_count > 0 ? '该角色下存在关联账号，不可删除' : ''" @click="remove(row)">
              删除
            </button>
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

    <el-dialog v-model="formVisible" :title="editing ? '编辑角色' : '新增角色'" width="680px" top="5vh">
      <el-form :model="form" label-width="84px">
        <div class="form-grid">
          <el-form-item label="角色名称" required>
            <el-input v-model="form.name" maxlength="30" placeholder="请输入角色名称" show-word-limit />
          </el-form-item>
          <el-form-item label="状态" required>
            <el-radio-group v-model="form.status">
              <el-radio value="enabled">启用</el-radio>
              <el-radio value="disabled">停用</el-radio>
            </el-radio-group>
          </el-form-item>
        </div>

        <el-form-item label="数据权限" required>
          <div class="perm-box">
            <el-checkbox v-model="allOrgs" @change="toggleAllOrgs">全部机构</el-checkbox>
            <div v-if="!form.all_orgs" class="org-grid">
              <el-checkbox
                v-for="o in orgs"
                :key="o.id"
                :model-value="form.org_ids.includes(o.id)"
                :disabled="o.status === 'disabled' && !form.org_ids.includes(o.id)"
                @change="(val) => toggleOrg(o.id, val)"
              >
                {{ o.name }}<span v-if="o.status === 'disabled'" class="muted">（停用）</span>
              </el-checkbox>
            </div>
            <div v-if="!form.all_orgs && !orgs.length" class="muted">暂无可选机构，请先在机构管理中新增启用机构</div>
          </div>
        </el-form-item>

        <el-form-item label="权限配置" required>
          <div class="perm-box">
            <el-checkbox :model-value="allMenusChecked" :indeterminate="someMenusChecked && !allMenusChecked" @change="toggleAllMenus">
              全选
            </el-checkbox>
            <div v-for="g in menuGroups" :key="g.group" class="menu-group">
              <el-checkbox
                :model-value="groupChecked(g)"
                :indeterminate="groupIndeterminate(g)"
                @change="(val) => toggleGroup(g, val)"
              >
                {{ g.group }}
              </el-checkbox>
              <div class="menu-items">
                <el-checkbox
                  v-for="item in g.items"
                  :key="item.key"
                  :model-value="form.menu_perms.includes(item.key)"
                  @change="(val) => toggleMenu(item.key, val)"
                >
                  {{ item.name }}
                </el-checkbox>
              </div>
            </div>
          </div>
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
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { orgApi, roleApi } from '../api'

const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const saving = ref(false)
const filters = reactive({ keyword: '', status: '' })
const orgs = ref([])
const menuGroups = ref([])
const formVisible = ref(false)
const editing = ref(null)
const form = reactive({ name: '', status: 'enabled', all_orgs: true, org_ids: [], menu_perms: [] })

const allOrgs = computed({
  get: () => form.all_orgs,
  set: (v) => {
    form.all_orgs = v
    if (v) form.org_ids = orgs.value.filter((o) => o.status === 'enabled').map((o) => o.id)
  }
})

const allMenuKeys = computed(() => menuGroups.value.flatMap((g) => g.items.map((i) => i.key)))
const allMenusChecked = computed(() => allMenuKeys.value.length > 0 && allMenuKeys.value.every((k) => form.menu_perms.includes(k)))
const someMenusChecked = computed(() => form.menu_perms.length > 0)

function groupChecked(g) {
  return g.items.every((i) => form.menu_perms.includes(i.key))
}

function groupIndeterminate(g) {
  const count = g.items.filter((i) => form.menu_perms.includes(i.key)).length
  return count > 0 && count < g.items.length
}

function toggleAllOrgs() {
  if (form.all_orgs) form.org_ids = orgs.value.filter((o) => o.status === 'enabled').map((o) => o.id)
}

function toggleOrg(id, checked) {
  const set = new Set(form.org_ids)
  if (checked) set.add(id)
  else set.delete(id)
  form.org_ids = [...set]
  form.all_orgs = false
}

function toggleMenu(key, checked) {
  const set = new Set(form.menu_perms)
  if (checked) set.add(key)
  else set.delete(key)
  form.menu_perms = [...set]
}

function toggleGroup(g, checked) {
  const set = new Set(form.menu_perms)
  g.items.forEach((i) => (checked ? set.add(i.key) : set.delete(i.key)))
  form.menu_perms = [...set]
}

function toggleAllMenus(checked) {
  form.menu_perms = checked ? [...allMenuKeys.value] : []
}

async function load() {
  loading.value = true
  try {
    const data = await roleApi.list({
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
  Object.assign(form, {
    name: '',
    status: 'enabled',
    all_orgs: true,
    org_ids: orgs.value.filter((o) => o.status === 'enabled').map((o) => o.id),
    menu_perms: []
  })
  formVisible.value = true
}

async function openEdit(row) {
  const detail = await roleApi.detail(row.id)
  editing.value = row
  Object.assign(form, {
    name: detail.name,
    status: detail.status,
    all_orgs: detail.all_orgs,
    org_ids: [...detail.org_ids],
    menu_perms: [...detail.menu_perms]
  })
  formVisible.value = true
}

async function submitForm() {
  const name = form.name.trim()
  if (!name) return ElMessage.warning('请输入角色名称')
  if (name.length > 30) return ElMessage.warning('角色名称不能超过30个字符')
  if (!form.all_orgs && !form.org_ids.length) return ElMessage.warning('请选择数据权限')
  if (!form.menu_perms.length) return ElMessage.warning('请选择权限配置')
  saving.value = true
  try {
    const payload = {
      name,
      status: form.status,
      all_orgs: form.all_orgs,
      org_ids: form.all_orgs ? [] : form.org_ids,
      menu_perms: form.menu_perms
    }
    if (editing.value) {
      await roleApi.update(editing.value.id, payload)
      ElMessage.success('操作成功，权限变更对已登录账号重新登录后生效')
    } else {
      await roleApi.create(payload)
      ElMessage.success('操作成功')
    }
    formVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  await ElMessageBox.confirm('请确认是否删除当前角色，删除后不可恢复。', '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除'
  })
  await roleApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

onMounted(async () => {
  menuGroups.value = await roleApi.menus()
  orgs.value = await orgApi.options({ include_disabled: true })
  load()
})
</script>

<style scoped>
.perm-box {
  width: 100%;
  background: #faf9ff;
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 10px 14px;
}

.org-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 20px;
  margin-top: 4px;
}

.menu-group {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed var(--border);
}

.menu-items {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 20px;
  padding-left: 22px;
}
</style>
