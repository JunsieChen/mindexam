<template>
  <div class="page" v-if="detail">
    <div class="page-head">
      <div>
        <div class="back" @click="router.push('/exams')"><el-icon><ArrowLeft /></el-icon> 返回考试列表</div>
        <h2>
          {{ detail.name }}
          <el-tag :type="statusType(detail.status)" effect="plain" size="small" style="margin-left: 8px">
            {{ statusText(detail.status) }}
          </el-tag>
        </h2>
        <p>{{ detail.paper_name }} · {{ detail.question_count }} 题 / {{ detail.total_score }} 分 · {{ detail.org_scope_text }}</p>
      </div>
      <div class="toolbar-right">
        <el-button @click="router.push(`/exams/${detail.id}/edit`)">编辑</el-button>
        <el-button v-if="!detail.published" type="primary" @click="publish">发布考试</el-button>
        <el-button v-if="detail.status === 'ongoing' || detail.status === 'not_started'" @click="end">结束考试</el-button>
        <el-button :disabled="detail.status === 'ongoing'" @click="remove">删除</el-button>
      </div>
    </div>

    <div class="quick-info">
      <div class="info-item"><span>考试时间</span><strong>{{ detail.start_time }} ~ {{ detail.end_time }}</strong></div>
      <div class="info-item"><span>入场方式</span><strong>{{ detail.entry_type === 'open' ? '扫码开放入场' : '仅名单内考生' }}</strong></div>
      <div class="info-item"><span>允许入场</span><strong>开考后 {{ detail.late_minutes >= 9999 ? '全程' : detail.late_minutes + ' 分钟' }}内</strong></div>
      <div class="info-item"><span>成绩发布</span><strong>{{ detail.score_publish === 'immediate' ? '交卷后立即' : '考试结束后' }}</strong></div>
    </div>

    <div class="panel tabs-panel">
      <el-tabs v-model="activeTab">
        <el-tab-pane label="概览" name="overview">
          <div class="overview">
            <div class="stat-mini-grid">
              <div><span>应考人数</span><strong>{{ detail.expected }}</strong></div>
              <div><span>已交卷</span><strong>{{ detail.submitted }}</strong></div>
              <div><span>缺考</span><strong>{{ detail.absent }}</strong></div>
              <div><span>待核实申请</span><strong class="text-warning">{{ detail.pending_applications }}</strong></div>
            </div>
            <div class="overview-cols">
              <div>
                <div class="section-title">考试说明</div>
                <p class="desc">{{ detail.description || '暂无考试说明' }}</p>
                <div class="section-title" style="margin-top: 20px">考试规则</div>
                <ul class="rule-list">
                  <li>题目乱序：{{ detail.random_question ? '开启' : '关闭' }}</li>
                  <li>选项乱序：{{ detail.random_option ? '开启' : '关闭' }}</li>
                  <li>防切屏：{{ detail.anti_switch ? `开启，允许 ${detail.switch_threshold} 次，超限${detail.switch_rule === 'auto_submit' ? '自动交卷' : '仅警告'}` : '关闭' }}</li>
                  <li>时间到自动交卷：{{ detail.auto_submit ? '开启' : '关闭' }}</li>
                  <li>允许提前交卷：{{ detail.allow_early_submit ? '允许' : '不允许' }}</li>
                </ul>
              </div>
              <div>
                <div class="section-title">快捷入口</div>
                <div class="quick-links">
                  <button @click="activeTab = 'applications'">入场申请<span>{{ applications.length }} 条</span></button>
                  <button @click="activeTab = 'results'">考试成绩<span>{{ resultStats.submitted || 0 }} 人交卷</span></button>
                  <button @click="activeTab = 'qr'">入场二维码<span>扫码入场</span></button>
                  <button @click="activeTab = 'sheet'">答题卡<span>预览</span></button>
                </div>
              </div>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane :label="`入场申请（${applications.length}）`" name="applications">
          <div class="filters">
            <el-input v-model="appFilters.keyword" placeholder="搜索姓名 / 手机号 / 机构" clearable style="width: 240px" @keyup.enter="loadApplications">
              <template #prefix><el-icon><Search /></el-icon></template>
            </el-input>
            <el-select v-model="appFilters.status" placeholder="全部状态" clearable style="width: 140px" @change="loadApplications">
              <el-option label="待核实" value="pending" />
              <el-option label="已授权" value="approved" />
              <el-option label="未通过" value="rejected" />
              <el-option label="已失效" value="expired" />
            </el-select>
            <el-button type="primary" plain @click="loadApplications">查询</el-button>
            <div class="grow"></div>
            <span class="form-tip">考试结束后未处理的申请自动失效</span>
          </div>
          <el-table :data="applications" v-loading="appLoading">
            <el-table-column prop="name" label="姓名" width="120" />
            <el-table-column prop="masked_phone" label="手机号" width="140" />
            <el-table-column prop="org_name" label="所属机构" min-width="140" />
            <el-table-column label="是否在名单" width="120">
              <template #default="{ row }">
                <el-tag :type="row.in_roster ? 'success' : 'warning'" effect="plain" size="small">
                  {{ row.in_roster ? '名单内' : '名单外' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="申请时间" width="170" />
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="appStatusType(row.status)" effect="plain" size="small">{{ row.status_label }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="210" fixed="right">
              <template #default="{ row }">
                <template v-if="row.status === 'pending'">
                  <button class="link-btn" @click="approve(row)">核实通过</button>
                  <button class="link-btn danger" @click="reject(row)">拒绝</button>
                  <button class="link-btn" @click="createStudent(row)">创建档案</button>
                </template>
                <span v-else class="muted">已处理</span>
              </template>
            </el-table-column>
          </el-table>
          <div v-if="!applications.length" class="empty-block">暂无入场申请</div>
        </el-tab-pane>

        <el-tab-pane label="考试成绩" name="results">
          <div class="result-stats">
            <div><span>应考</span><strong>{{ resultStats.expected }}</strong></div>
            <div><span>实考</span><strong>{{ resultStats.submitted }}</strong></div>
            <div><span>缺考</span><strong>{{ resultStats.absent }}</strong></div>
            <div><span>平均分</span><strong>{{ resultStats.average ?? '-' }}</strong></div>
            <div><span>最高分</span><strong>{{ resultStats.highest ?? '-' }}</strong></div>
            <div><span>最低分</span><strong>{{ resultStats.lowest ?? '-' }}</strong></div>
          </div>
          <div class="toolbar">
            <span class="muted">共 {{ results.length }} 条记录</span>
            <el-button size="small" :icon="'Download'" @click="exportResults">导出成绩</el-button>
          </div>
          <el-table :data="results" v-loading="resultLoading" @row-click="openRecord">
            <el-table-column prop="rank" label="排名" width="70" />
            <el-table-column prop="name" label="姓名" width="120" />
            <el-table-column prop="masked_phone" label="手机号" width="140" />
            <el-table-column prop="org_name" label="机构" min-width="130" />
            <el-table-column label="得分" width="100">
              <template #default="{ row }">
                <strong :class="row.score === null ? 'muted' : 'text-brand'">{{ row.score ?? '-' }}</strong>
                <span v-if="row.score !== null" class="muted"> / {{ detail.total_score }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="correct_count" label="答对" width="80">
              <template #default="{ row }">{{ row.correct_count ?? '-' }}</template>
            </el-table-column>
            <el-table-column label="用时" width="100">
              <template #default="{ row }">{{ formatDuration(row.duration_seconds) }}</template>
            </el-table-column>
            <el-table-column label="交卷状态" width="110">
              <template #default="{ row }">
                <el-tag :type="row.status === 'absent' ? 'info' : row.status === 'violation' ? 'danger' : 'success'" effect="plain" size="small">
                  {{ row.status_label }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="submitted_at" label="交卷时间" width="170" />
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="答题卡" name="sheet">
          <div v-if="sheet" class="sheet">
            <div class="sheet-head">
              <div>
                <strong>{{ sheet.exam_name }}</strong>
                <p class="muted">{{ sheet.start_time }} ~ {{ sheet.end_time }} · {{ sheet.count }} 题 / {{ sheet.total_score }} 分</p>
              </div>
              <el-button size="small" @click="printSheet">打印答题卡</el-button>
            </div>
            <div v-for="sec in sheet.sections" :key="sec.type" class="sheet-section">
              <div class="sheet-sec-title">{{ sec.label }}（{{ sec.questions.length }} 题）</div>
              <div class="sheet-grid">
                <div v-for="q in sec.questions" :key="q.id" class="sheet-item">
                  <span class="no">{{ q.no }}</span>
                  <span class="blank"></span>
                  <span class="score">{{ q.score }}分</span>
                </div>
              </div>
            </div>
          </div>
        </el-tab-pane>

        <el-tab-pane label="入场二维码" name="qr">
          <div v-if="entryCode" class="qr-wrap">
            <div class="qr-card">
              <img v-if="qrImage" :src="qrImage" alt="考试二维码" class="qr-img" />
              <div class="qr-title">{{ detail.name }}</div>
              <div class="qr-sub">考生扫码进入考试 · 请投放或展示给考生</div>
              <div class="qr-code">{{ entryCode.code }}</div>
            </div>
            <div class="qr-info">
              <div class="section-title">使用说明</div>
              <ol class="qr-steps">
                <li>将二维码投屏或打印张贴，考生使用考生端「扫码入场」识别。</li>
                <li>名单内考生扫码后直接核验通过；名单外考生需完善信息并提交入场申请。</li>
                <li>申请将在「入场申请」页签中展示，请及时核实。</li>
                <li>开考后超过允许入场时限的考生将无法入场。</li>
              </ol>
              <div class="soft-card link-box">
                <span>{{ entryUrl }}</span>
                <el-button size="small" @click="copyLink">复制链接</el-button>
              </div>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <el-dialog v-model="recordVisible" title="答卷详情" width="780px" top="6vh">
      <div v-if="record" class="record">
        <div class="record-head">
          <div>
            <strong>{{ record.name }}</strong>
            <span class="muted"> · {{ record.org_name }} · {{ record.phone }}</span>
          </div>
          <div class="record-score">
            <strong>{{ record.score }}</strong> / {{ record.total_score }} 分
          </div>
        </div>
        <div class="record-meta">
          <span>答对 {{ record.correct_count }}/{{ record.total_count }}</span>
          <span>用时 {{ formatDuration(record.duration_seconds) }}</span>
          <span>交卷时间 {{ record.submitted_at }}</span>
        </div>
        <div v-for="q in record.questions" :key="q.id" class="record-q">
          <div class="q-title">
            <span class="q-no">{{ q.no }}</span>
            <el-tag size="small" effect="plain">{{ q.type_label }}</el-tag>
            <el-tag size="small" :type="q.correct ? 'success' : 'danger'" effect="plain">
              {{ q.correct ? '正确' : '错误' }}
            </el-tag>
            <span class="muted">{{ q.score }} 分</span>
          </div>
          <div class="q-stem">{{ q.stem }}</div>
          <div class="ans-line">
            考生答案：<span :class="q.correct ? 'text-success' : 'text-danger'">{{ q.user_answer.join('、') || '未作答' }}</span>
            <span class="split">|</span>
            正确答案：<span class="text-success">{{ q.answer.join('、') }}</span>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import QRCode from 'qrcode'
import { examApi } from '../api'
import { downloadFile } from '../utils/download'

const route = useRoute()
const router = useRouter()
const detail = ref(null)
const activeTab = ref('overview')
const applications = ref([])
const appLoading = ref(false)
const appFilters = reactive({ keyword: '', status: '' })
const results = ref([])
const resultStats = ref({})
const resultLoading = ref(false)
const sheet = ref(null)
const entryCode = ref(null)
const entryUrl = ref('')
const qrImage = ref('')
const record = ref(null)
const recordVisible = ref(false)

const STUDENT_BASE =
  import.meta.env.VITE_STUDENT_BASE ||
  (import.meta.env.PROD ? `${window.location.origin}/student` : 'http://localhost:5174')

const statusText = (s) => ({ draft: '草稿', not_started: '未开始', ongoing: '进行中', ended: '已结束' }[s] || s)
const statusType = (s) => ({ draft: 'info', not_started: 'warning', ongoing: 'success', ended: 'info' }[s] || 'info')
const appStatusType = (s) => ({ pending: 'warning', approved: 'success', rejected: 'danger', expired: 'info' }[s] || 'info')

function formatDuration(sec) {
  if (sec === null || sec === undefined) return '-'
  const m = Math.floor(sec / 60)
  const s = sec % 60
  return `${m}分${s}秒`
}

async function loadDetail() {
  detail.value = await examApi.detail(route.params.id)
}

async function loadApplications() {
  appLoading.value = true
  try {
    const data = await examApi.applications(route.params.id, { ...appFilters, page: 1, page_size: 100 })
    applications.value = data.items
  } finally {
    appLoading.value = false
  }
}

async function loadResults() {
  resultLoading.value = true
  try {
    const data = await examApi.results(route.params.id)
    results.value = data.items
    resultStats.value = data.stats
  } finally {
    resultLoading.value = false
  }
}

async function loadSheet() {
  sheet.value = await examApi.answerSheet(route.params.id)
}

async function loadQr() {
  entryCode.value = await examApi.entryCode(route.params.id)
  entryUrl.value = `${STUDENT_BASE}/scan?code=${entryCode.value.code}`
  qrImage.value = await QRCode.toDataURL(entryUrl.value, {
    width: 260,
    margin: 1,
    color: { dark: '#2c2050', light: '#ffffff' }
  })
}

async function approve(row) {
  await ElMessageBox.confirm(`确认核实通过「${row.name}」的入场申请？通过后该考生可直接进入考试。`, '核实通过', {
    type: 'warning',
    confirmButtonText: '确认通过'
  })
  await examApi.approve(route.params.id, row.id)
  ElMessage.success('已核实通过')
  await Promise.all([loadApplications(), loadDetail()])
}

async function reject(row) {
  await ElMessageBox.confirm(`确认拒绝「${row.name}」的入场申请？`, '拒绝申请', {
    type: 'warning',
    confirmButtonText: '确认拒绝'
  })
  await examApi.reject(route.params.id, row.id)
  ElMessage.success('已拒绝该申请')
  await loadApplications()
}

async function createStudent(row) {
  await ElMessageBox.confirm(
    `将为「${row.name}」创建学生档案，默认账号为手机号，初始密码 123456。确认创建？`,
    '创建学生档案',
    { type: 'warning', confirmButtonText: '确认创建' }
  )
  const data = await examApi.createStudent(route.params.id, row.id)
  ElMessage.success(data.message)
  await Promise.all([loadApplications(), loadDetail()])
}

async function publish() {
  await ElMessageBox.confirm('发布后考生可看到该考试并扫码入场，确认发布？', '发布考试', { type: 'warning' })
  await examApi.publish(route.params.id)
  ElMessage.success('已发布')
  loadDetail()
}

async function end() {
  await ElMessageBox.confirm('结束后不可再入场，未提交的考生将记录为缺考，确认结束？', '结束考试', { type: 'warning' })
  await examApi.end(route.params.id)
  ElMessage.success('考试已结束')
  await Promise.all([loadDetail(), loadApplications(), loadResults()])
}

async function remove() {
  await ElMessageBox.confirm('确认删除该考试？相关成绩记录将一并删除。', '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除'
  })
  await examApi.remove(route.params.id)
  ElMessage.success('删除成功')
  router.push('/exams')
}

async function openRecord(row) {
  if (!row.record_id) return
  record.value = await examApi.record(route.params.id, row.record_id)
  recordVisible.value = true
}

async function exportResults() {
  await downloadFile(`/admin/exams/${route.params.id}/results/export`, `${detail.value.name}_成绩.csv`)
}

function printSheet() {
  window.print()
}

function copyLink() {
  navigator.clipboard?.writeText(entryUrl.value)
  ElMessage.success('链接已复制')
}

onMounted(async () => {
  await loadDetail()
  await Promise.all([loadApplications(), loadResults(), loadSheet(), loadQr()])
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

.quick-info {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
  margin-bottom: 16px;
}

.info-item {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12px;
  color: var(--muted);
}

.info-item strong {
  color: var(--text);
  font-size: 13px;
  font-weight: 600;
}

.tabs-panel {
  min-height: 420px;
}

.stat-mini-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin: 4px 0 20px;
}

.stat-mini-grid > div {
  background: #faf9ff;
  border-radius: 10px;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12px;
  color: var(--muted);
}

.stat-mini-grid strong {
  font-size: 22px;
  color: var(--text);
}

.overview-cols {
  display: grid;
  grid-template-columns: 1.3fr 1fr;
  gap: 28px;
}

.desc {
  margin: 0;
  font-size: 13px;
  line-height: 1.8;
  color: #5f5a75;
  background: #faf9ff;
  border-radius: 10px;
  padding: 12px 14px;
}

.rule-list {
  margin: 0;
  padding-left: 18px;
  font-size: 13px;
  color: #5f5a75;
  line-height: 2;
}

.quick-links {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.quick-links button {
  border: 1px solid var(--border);
  background: #fff;
  border-radius: 10px;
  padding: 12px 14px;
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  color: #4b4560;
  cursor: pointer;
}

.quick-links button span {
  color: var(--muted);
  font-size: 12px;
}

.quick-links button:hover {
  border-color: #d9ccff;
  color: var(--brand);
}

.result-stats {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 12px;
  margin: 4px 0 16px;
}

.result-stats > div {
  background: #faf9ff;
  border-radius: 10px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 11.5px;
  color: var(--muted);
}

.result-stats strong {
  font-size: 19px;
  color: var(--text);
}

.record-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid var(--border);
  padding-bottom: 12px;
}

.record-score strong {
  font-size: 24px;
  color: var(--brand);
}

.record-meta {
  display: flex;
  gap: 18px;
  font-size: 12px;
  color: var(--muted);
  padding: 10px 0;
}

.record-q {
  padding: 12px 0;
  border-bottom: 1px dashed #f0ecfa;
}

.record-q .q-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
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

.q-stem {
  line-height: 1.7;
}

.ans-line {
  font-size: 12.5px;
  color: #6f6a86;
  margin-top: 6px;
}

.split {
  margin: 0 10px;
  color: #ddd6ee;
}

.sheet-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border);
}

.sheet-section {
  margin-top: 18px;
}

.sheet-sec-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--brand);
  margin-bottom: 10px;
}

.sheet-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 10px;
}

.sheet-item {
  display: flex;
  align-items: center;
  gap: 8px;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 8px 10px;
  font-size: 12px;
}

.sheet-item .no {
  color: var(--muted);
}

.sheet-item .blank {
  flex: 1;
  border-bottom: 1px solid #ddd6ee;
  height: 12px;
}

.sheet-item .score {
  color: #b3adc7;
  font-size: 11px;
}

.qr-wrap {
  display: flex;
  gap: 40px;
  padding: 10px 4px 20px;
}

.qr-card {
  width: 320px;
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 24px;
  text-align: center;
  box-shadow: 0 12px 30px rgba(80, 60, 160, 0.08);
}

.qr-img {
  width: 240px;
  height: 240px;
}

.qr-title {
  font-size: 15px;
  font-weight: 600;
  margin-top: 10px;
}

.qr-sub {
  font-size: 11.5px;
  color: var(--muted);
  margin-top: 4px;
}

.qr-code {
  margin-top: 10px;
  font-family: monospace;
  font-size: 12px;
  color: var(--brand);
  background: var(--brand-soft);
  display: inline-block;
  padding: 4px 10px;
  border-radius: 6px;
}

.qr-info {
  flex: 1;
}

.qr-steps {
  font-size: 13px;
  color: #5f5a75;
  line-height: 2;
  padding-left: 18px;
}

.link-box {
  margin-top: 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-size: 12px;
  color: #6f6a86;
  word-break: break-all;
}
</style>
