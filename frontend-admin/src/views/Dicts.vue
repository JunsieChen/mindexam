<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2>字典管理</h2>
        <p>集中维护系统中的枚举数据，左侧字典类型、右侧字典项。</p>
      </div>
      <el-button type="primary" :icon="'Plus'" @click="openTypeCreate">新建字典类型</el-button>
    </div>

    <div class="dict-layout">
      <div class="panel type-panel">
        <div class="type-head">
          <el-input v-model="typeKeyword" placeholder="搜索类型名称 / 编码" clearable size="small">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </div>
        <div class="type-list" v-loading="typeLoading">
          <div
            v-for="t in types"
            :key="t.id"
            class="type-card"
            :class="{ active: selected && selected.id === t.id }"
            @click="selectType(t)"
          >
            <div class="type-line">
              <span class="type-name">{{ t.name }}</span>
              <el-tag size="small" effect="plain" :type="t.category === 'system' ? 'info' : 'success'">
                {{ t.category === 'system' ? '内置' : '业务' }}
              </el-tag>
            </div>
            <div class="type-meta">
              <span class="code">{{ t.code }}</span>
              <span>{{ t.item_count }} 项</span>
            </div>
          </div>
          <div v-if="!types.length" class="empty-block">暂无数据</div>
        </div>
        <div class="type-pager">
          <button class="link-btn" :disabled="typePage <= 1" @click="typePageChange(typePage - 1)">‹</button>
          <span>{{ typePage }} / {{ typePages }}</span>
          <button class="link-btn" :disabled="typePage >= typePages" @click="typePageChange(typePage + 1)">›</button>
        </div>
      </div>

      <div class="panel item-panel">
        <div class="toolbar">
          <div class="toolbar-left">
            <span class="strong">{{ selected ? selected.name : '请选择字典类型' }}</span>
            <span v-if="selected" class="muted code">{{ selected.code }}</span>
          </div>
          <div class="toolbar-right">
            <el-button size="small" :disabled="!selected" @click="openTypeEdit">编辑字典类型</el-button>
            <el-button
              size="small"
              :disabled="!selected || selected.category === 'system'"
              :title="selected?.category === 'system' ? '系统字典不可删除' : ''"
              @click="removeType"
            >
              删除字典类型
            </el-button>
            <el-button type="primary" size="small" :disabled="!selected" @click="openItemCreate">新建字典项</el-button>
          </div>
        </div>

        <div class="filters">
          <el-input
            v-model="itemFilters.keyword"
            placeholder="搜索标签 / 键值"
            clearable
            maxlength="30"
            style="width: 200px"
            @keyup.enter="searchItems"
          >
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
          <el-select v-model="itemFilters.status" placeholder="全部状态" clearable style="width: 130px" @change="searchItems">
            <el-option label="启用" value="enabled" />
            <el-option label="停用" value="disabled" />
          </el-select>
          <el-button type="primary" plain size="small" @click="searchItems">查询</el-button>
          <el-button size="small" @click="resetItems">重置</el-button>
        </div>

        <el-table :data="dictItems" v-loading="itemLoading">
          <el-table-column prop="label" label="标签" min-width="140" show-overflow-tooltip />
          <el-table-column prop="value" label="键值" min-width="150" show-overflow-tooltip />
          <el-table-column prop="sort" label="排序" width="80" />
          <el-table-column label="状态" width="90">
            <template #default="{ row }">
              <span :class="row.status === 'enabled' ? 'text-success' : 'muted'">
                {{ row.status === 'enabled' ? '启用' : '停用' }}
              </span>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="110" fixed="right">
            <template #default="{ row }">
              <button class="link-btn" @click="openItemEdit(row)">编辑</button>
              <button class="link-btn danger" @click="removeItem(row)">删除</button>
            </template>
          </el-table-column>
        </el-table>
        <el-pagination
          v-model:current-page="itemPage"
          v-model:page-size="itemPageSize"
          :total="itemTotal"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next"
          @current-change="loadItems"
          @size-change="searchItems"
        />
      </div>
    </div>

    <el-dialog v-model="typeVisible" :title="typeEditing ? '编辑字典类型' : '新建字典类型'" width="500px">
      <el-form :model="typeForm" label-width="88px">
        <el-form-item label="类型名称" required>
          <el-input v-model="typeForm.name" maxlength="30" placeholder="请输入类型名称" show-word-limit />
        </el-form-item>
        <el-form-item label="类型编码" required>
          <el-input v-model="typeForm.code" :disabled="!!typeEditing" maxlength="50" placeholder="请输入类型编码" />
          <div v-if="typeEditing" class="form-tip">类型编码为程序引用标识，创建后不可修改</div>
        </el-form-item>
        <el-form-item label="字典分类" required>
          <el-radio-group v-model="typeForm.category">
            <el-radio value="business">业务</el-radio>
            <el-radio value="system">内置</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="状态" required>
          <el-radio-group v-model="typeForm.status">
            <el-radio value="enabled">启用</el-radio>
            <el-radio value="disabled">停用</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="typeVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitType">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="itemVisible" :title="itemEditing ? '编辑字典项' : '新建字典项'" width="500px">
      <el-form :model="itemForm" label-width="88px">
        <el-form-item label="标签" required>
          <el-input v-model="itemForm.label" maxlength="30" placeholder="请输入标签" show-word-limit />
        </el-form-item>
        <el-form-item label="键值" required>
          <el-input v-model="itemForm.value" :disabled="!!itemEditing" maxlength="50" placeholder="请输入键值" />
          <div v-if="itemEditing" class="form-tip">键值为程序取值，创建后不可修改</div>
        </el-form-item>
        <el-form-item label="排序" required>
          <el-input v-model.number="itemForm.sort" type="number" min="1" :max="sortMax" style="width: 140px">
            <template #append>
              <el-button @click="stepSort(-1)">−</el-button>
              <el-button @click="stepSort(1)">+</el-button>
            </template>
          </el-input>
          <div class="form-tip">当前共 {{ baseCount }} 项，排序号可选 1-{{ sortMax }}，数字越小越靠前</div>
        </el-form-item>
        <el-form-item label="状态" required>
          <el-radio-group v-model="itemForm.status">
            <el-radio value="enabled">启用</el-radio>
            <el-radio value="disabled">停用</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="itemVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitItem">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { dictApi } from '../api'

const types = ref([])
const typeTotal = ref(0)
const typePage = ref(1)
const typePageSize = 10
const typeKeyword = ref('')
const typeLoading = ref(false)
const selected = ref(null)

const dictItems = ref([])
const itemTotal = ref(0)
const itemPage = ref(1)
const itemPageSize = ref(10)
const itemLoading = ref(false)
const itemFilters = reactive({ keyword: '', status: '' })

const saving = ref(false)
const typeVisible = ref(false)
const typeEditing = ref(null)
const typeForm = reactive({ name: '', code: '', category: 'business', status: 'enabled' })
const itemVisible = ref(false)
const itemEditing = ref(null)
const itemForm = reactive({ label: '', value: '', sort: 1, status: 'enabled' })

const typePages = computed(() => Math.max(1, Math.ceil(typeTotal.value / typePageSize)))
const baseCount = computed(() => {
  if (!selected.value) return 0
  return itemEditing.value ? selected.value.item_count : selected.value.item_count
})
const sortMax = computed(() => (selected.value ? selected.value.item_count + (itemEditing.value ? 0 : 1) : 1))

watch(typeKeyword, () => {
  typePage.value = 1
  loadTypes(true)
})

async function loadTypes(keepSelection = false) {
  typeLoading.value = true
  try {
    const data = await dictApi.types({ keyword: typeKeyword.value.trim(), page: typePage.value, page_size: typePageSize })
    types.value = data.items
    typeTotal.value = data.total
    if (!types.value.length && typePage.value > 1) {
      typePage.value -= 1
      return loadTypes(keepSelection)
    }
    const still = selected.value && types.value.find((t) => t.id === selected.value.id)
    if (!still) {
      selectType(types.value[0] || null)
    } else {
      selected.value = still
    }
    if (keepSelection && selected.value) {
      const target = types.value.find((t) => t.id === selected.value.id)
      if (target) selected.value = target
    }
  } finally {
    typeLoading.value = false
  }
}

function typePageChange(page) {
  typePage.value = page
  loadTypes(true)
}

function selectType(t) {
  selected.value = t
  itemPage.value = 1
  itemFilters.keyword = ''
  itemFilters.status = ''
  loadItems()
}

async function loadItems() {
  if (!selected.value) {
    dictItems.value = []
    itemTotal.value = 0
    return
  }
  itemLoading.value = true
  try {
    const data = await dictApi.items(selected.value.id, {
      keyword: itemFilters.keyword.trim(),
      status: itemFilters.status,
      page: itemPage.value,
      page_size: itemPageSize.value
    })
    dictItems.value = data.items
    itemTotal.value = data.total
  } finally {
    itemLoading.value = false
  }
}

function searchItems() {
  itemPage.value = 1
  loadItems()
}

function resetItems() {
  itemFilters.keyword = ''
  itemFilters.status = ''
  searchItems()
}

function openTypeCreate() {
  typeEditing.value = null
  Object.assign(typeForm, { name: '', code: '', category: 'business', status: 'enabled' })
  typeVisible.value = true
}

function openTypeEdit() {
  if (!selected.value) return ElMessage.warning('请先选择字典类型')
  typeEditing.value = selected.value
  Object.assign(typeForm, {
    name: selected.value.name,
    code: selected.value.code,
    category: selected.value.category,
    status: selected.value.status
  })
  typeVisible.value = true
}

async function submitType() {
  const name = typeForm.name.trim()
  const code = typeForm.code.trim()
  if (!name) return ElMessage.warning('请输入类型名称')
  if (name.length > 30) return ElMessage.warning('类型名称不能超过30个字符')
  if (!typeEditing.value && !/^[A-Za-z0-9_]{1,50}$/.test(code)) {
    return ElMessage.warning('编码仅支持50位英文字母、数字和下划线')
  }
  saving.value = true
  const isNew = !typeEditing.value
  try {
    if (typeEditing.value) {
      await dictApi.updateType(typeEditing.value.id, { name, code, category: typeForm.category, status: typeForm.status })
      ElMessage.success('操作成功')
    } else {
      const res = await dictApi.createType({ name, code, category: typeForm.category, status: typeForm.status })
      ElMessage.success('操作成功')
      const data = await dictApi.types({ page: 1, page_size: 1 })
      typePage.value = Math.max(1, Math.ceil(data.total / typePageSize))
      selected.value = { id: res.id }
    }
    typeVisible.value = false
    typeEditing.value = null
    await loadTypes()
    if (isNew && selected.value) {
      const fresh = types.value.find((t) => t.id === selected.value.id)
      if (fresh) selectType(fresh)
    }
  } finally {
    saving.value = false
  }
}

async function removeType() {
  if (!selected.value) return
  await ElMessageBox.confirm('请确认是否删除当前字典类型，删除后不可恢复。', '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除'
  })
  await dictApi.removeType(selected.value.id)
  ElMessage.success('删除成功')
  selected.value = null
  typePage.value = 1
  await loadTypes()
}

function openItemCreate() {
  if (!selected.value) return ElMessage.warning('请先选择字典类型')
  itemEditing.value = null
  Object.assign(itemForm, {
    label: '',
    value: '',
    sort: selected.value.item_count + 1,
    status: 'enabled'
  })
  itemVisible.value = true
}

function openItemEdit(row) {
  itemEditing.value = row
  Object.assign(itemForm, { label: row.label, value: row.value, sort: row.sort, status: row.status })
  itemVisible.value = true
}

function stepSort(delta) {
  const next = Number(itemForm.sort || 1) + delta
  itemForm.sort = Math.max(1, Math.min(next, sortMax.value))
}

async function submitItem() {
  const label = itemForm.label.trim()
  const value = itemForm.value.trim()
  if (!label) return ElMessage.warning('请输入标签')
  if (!itemEditing.value && !/^[A-Za-z0-9_]{1,50}$/.test(value)) {
    return ElMessage.warning('键值仅支持50位英文字母、数字和下划线')
  }
  const sort = Math.max(1, Math.min(Number(itemForm.sort) || 1, sortMax.value))
  saving.value = true
  try {
    if (itemEditing.value) {
      await dictApi.updateItem(itemEditing.value.id, {
        label,
        value,
        sort,
        status: itemForm.status
      })
    } else {
      await dictApi.createItem(selected.value.id, { label, value, sort, status: itemForm.status })
    }
    ElMessage.success('操作成功')
    itemVisible.value = false
    itemEditing.value = null
    await loadTypes()
    loadItems()
  } finally {
    saving.value = false
  }
}

async function removeItem(row) {
  await ElMessageBox.confirm('请确认是否删除当前字典项，删除后不可恢复。', '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除'
  })
  await dictApi.removeItem(row.id)
  ElMessage.success('删除成功')
  await loadTypes()
  loadItems()
}

onMounted(() => {
  loadTypes()
})
</script>

<style scoped>
.dict-layout {
  display: grid;
  grid-template-columns: 300px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.type-panel {
  padding: 14px;
}

.type-head {
  margin-bottom: 10px;
}

.type-list {
  min-height: 200px;
}

.type-card {
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 9px 12px;
  margin-bottom: 8px;
  cursor: pointer;
  transition: all 0.15s;
}

.type-card:hover {
  border-color: #c9bbff;
}

.type-card.active {
  background: var(--brand-soft);
  border-color: var(--brand);
}

.type-line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.type-name {
  font-weight: 600;
  font-size: 13.5px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.type-meta {
  display: flex;
  justify-content: space-between;
  font-size: 11.5px;
  color: var(--muted);
  margin-top: 4px;
}

.code {
  font-family: 'SFMono-Regular', Menlo, monospace;
}

.type-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  font-size: 12px;
  color: var(--muted);
  padding-top: 6px;
}
</style>
