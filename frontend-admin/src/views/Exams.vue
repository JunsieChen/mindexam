<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2>考试管理</h2>
        <p>安排考试、发布考场码、核实入场申请并查看成绩。</p>
      </div>
      <el-button type="primary" :icon="'Plus'" @click="router.push('/exams/new')">新建考试</el-button>
    </div>

    <div class="panel">
      <div class="filters">
        <el-input v-model="filters.name" placeholder="搜索考试名称" clearable style="width: 220px" @keyup.enter="search">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-select v-model="filters.status" placeholder="全部状态" clearable style="width: 140px" @change="search">
          <el-option label="草稿" value="draft" />
          <el-option label="未开始" value="not_started" />
          <el-option label="进行中" value="ongoing" />
          <el-option label="已结束" value="ended" />
        </el-select>
        <el-select v-model="filters.org_id" placeholder="全部机构" clearable style="width: 170px" @change="search">
          <el-option v-for="o in orgs" :key="o.id" :label="o.name" :value="o.id" />
        </el-select>
        <el-button type="primary" plain @click="search">查询</el-button>
        <el-button @click="reset">重置</el-button>
      </div>

      <el-table :data="items" v-loading="loading">
        <el-table-column label="考试名称" min-width="200">
          <template #default="{ row }">
            <span class="link-name" @click="router.push(`/exams/${row.id}`)">{{ row.name }}</span>
            <div class="sub-line">{{ row.paper_name }}</div>
          </template>
        </el-table-column>
        <el-table-column label="名单范围" min-width="130">
          <template #default="{ row }">
            <span class="ellipsis" :title="row.org_scope_text">{{ row.org_scope_text }}</span>
          </template>
        </el-table-column>
        <el-table-column label="考试时间" min-width="180">
          <template #default="{ row }">
            <div>{{ row.start_time?.slice(5, 16) }}</div>
            <div class="sub-line">至 {{ row.end_time?.slice(5, 16) }}</div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="95">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)" effect="plain" size="small">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="应考 / 实考" width="120">
          <template #default="{ row }">
            <span>{{ row.expected }} / {{ row.submitted }}</span>
            <div v-if="row.absent" class="sub-line">缺考 {{ row.absent }}</div>
          </template>
        </el-table-column>
        <el-table-column label="待核实" width="96">
          <template #default="{ row }">
            <span v-if="row.pending_applications" class="pending-num">{{ row.pending_applications }}</span>
            <span v-else class="muted">0</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="230" fixed="right">
          <template #default="{ row }">
            <button class="link-btn" @click="router.push(`/exams/${row.id}`)">详情</button>
            <button class="link-btn" @click="router.push(`/exams/${row.id}/edit`)">编辑</button>
            <button v-if="!row.published" class="link-btn" @click="publish(row)">发布</button>
            <button v-if="row.status === 'ongoing' || row.status === 'not_started'" class="link-btn" @click="end(row)">结束</button>
            <button
              class="link-btn danger"
              :disabled="row.status === 'ongoing' || (row.status === 'ended' && !row.manual_end)"
              @click="remove(row)"
            >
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
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { examApi, orgApi } from '../api'

const router = useRouter()
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const loading = ref(false)
const orgs = ref([])
const filters = reactive({ name: '', status: '', org_id: null })

const statusText = (s) => ({ draft: '草稿', not_started: '未开始', ongoing: '进行中', ended: '已结束' }[s] || s)
const statusType = (s) => ({ draft: 'info', not_started: 'warning', ongoing: 'success', ended: 'info' }[s] || 'info')

async function load() {
  loading.value = true
  try {
    const data = await examApi.list({
      name: filters.name,
      status: filters.status,
      org_id: filters.org_id,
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
  filters.name = ''
  filters.status = ''
  filters.org_id = null
  search()
}

async function publish(row) {
  if (row.status === 'ended') return ElMessage.warning('考试已结束，无法发布')
  await ElMessageBox.confirm(`发布后考生即可看到考试「${row.name}」并扫码入场，确认发布？`, '发布考试', {
    type: 'warning',
    confirmButtonText: '确认发布'
  })
  await examApi.publish(row.id)
  ElMessage.success('考试已发布')
  load()
}

async function end(row) {
  await ElMessageBox.confirm('结束后该场考试不可再入场，未提交的考生按缺考记录，确认结束？', '结束考试', {
    type: 'warning',
    confirmButtonText: '确认结束'
  })
  await examApi.end(row.id)
  ElMessage.success('考试已结束')
  load()
}

async function remove(row) {
  await ElMessageBox.confirm(`确认删除考试「${row.name}」吗？相关考试记录将一并删除。`, '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除'
  })
  await examApi.remove(row.id)
  ElMessage.success('删除成功')
  load()
}

onMounted(async () => {
  orgs.value = await orgApi.options()
  load()
})
</script>

<style scoped>
.link-name {
  color: var(--brand);
  cursor: pointer;
  font-weight: 500;
}

.sub-line {
  font-size: 11.5px;
  color: var(--muted);
  margin-top: 3px;
}

.ellipsis {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 130px;
}

.pending-num {
  display: inline-grid;
  place-items: center;
  min-width: 22px;
  height: 22px;
  padding: 0 6px;
  border-radius: 11px;
  background: #fff4e5;
  color: #d97706;
  font-size: 12px;
  font-weight: 600;
}
</style>
