<template>
  <div class="page with-footer" v-if="detail">
    <div class="navbar ghost">
      <button class="icon-btn" @click="goBack"><van-icon name="arrow-left" /></button>
      <div class="nav-title">考试详情</div>
    </div>

    <div class="hero">
      <div class="hero-top">
        <span class="tag" :class="EXAM_STATUS_CLASS[detail.status]">{{ EXAM_STATUS_TEXT[detail.status] }}</span>
        <span v-if="detail.application_status_label" class="tag purple">{{ detail.application_status_label }}</span>
      </div>
      <h1>{{ detail.name }}</h1>
      <p class="paper">试卷：{{ detail.paper_name }}</p>
    </div>

    <div class="content">
      <div v-if="detail.record.submitted" class="card score-card">
        <template v-if="detail.record.score_available">
          <div class="score-left">
            <span class="muted small">考试成绩</span>
            <div class="score-value">
              {{ detail.record.score }}<span class="score-total"> / {{ detail.total_score }}</span>
            </div>
          </div>
          <button class="score-link" @click="router.push(`/exam/${detail.id}/result`)">
            查看成绩 <van-icon name="arrow" />
          </button>
        </template>
        <template v-else>
          <van-icon name="clock-o" class="score-icon" />
          <div>
            <div class="strong">已交卷</div>
            <div class="muted small">成绩将于考试结束后公布</div>
          </div>
        </template>
      </div>

      <div class="card overview">
        <div class="overview-cell">
          <strong>{{ detail.question_count }}</strong>
          <span>题量</span>
        </div>
        <div class="overview-cell">
          <strong>{{ detail.total_score }}</strong>
          <span>总分</span>
        </div>
        <div class="overview-cell">
          <strong>{{ detail.duration_minutes }}</strong>
          <span>时长（分钟）</span>
        </div>
      </div>

      <div class="card">
        <h2 class="section-title">考试信息</h2>
        <div class="info-row">
          <span class="info-label">考试时间</span>
          <span class="info-value">{{ formatTime(detail.start_time) }} 至 {{ formatTime(detail.end_time) }}</span>
        </div>
        <div class="info-row">
          <span class="info-label">答题时长</span>
          <span class="info-value">{{ detail.duration_minutes }} 分钟</span>
        </div>
        <div class="info-row">
          <span class="info-label">考生范围</span>
          <span class="info-value">{{ detail.org_scope_text }}</span>
        </div>
        <div class="info-row" v-if="detail.sections.length">
          <span class="info-label">题型分值</span>
          <div class="info-value sections">
            <span v-for="s in detail.sections" :key="s.type" class="section-chip">
              {{ s.label }} {{ s.count }}题 · {{ s.score }}分
            </span>
          </div>
        </div>
        <div class="info-row" v-if="detail.description">
          <span class="info-label">考试说明</span>
          <span class="info-value">{{ detail.description }}</span>
        </div>
      </div>

      <div class="card">
        <h2 class="section-title">考生须知</h2>
        <ol class="notice-list">
          <li v-for="(item, idx) in notices" :key="idx">{{ item }}</li>
        </ol>
      </div>
    </div>

    <div class="footer-bar">
      <div class="footer-hint">{{ footerHint }}</div>
      <button class="btn" :disabled="disabled" @click="onAction">{{ detail.action_text }}</button>
    </div>

    <ProfileSheet v-model="sheetVisible" @saved="onProfileSaved" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showConfirmDialog } from 'vant'
import { examApi } from '../api'
import { useAuthStore } from '../stores/auth'
import ProfileSheet from '../components/ProfileSheet.vue'
import { EXAM_STATUS_CLASS, EXAM_STATUS_TEXT, formatTime } from '../utils/format'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const examId = Number(route.params.id)
const detail = ref(null)
const sheetVisible = ref(false)
const gateShown = ref(false)

const disabled = computed(() => !['enter', 'resume', 'result', 'scan'].includes(detail.value?.action))

const footerHint = computed(() => {
  const d = detail.value
  if (!d) return ''
  if (d.action_hint) return d.action_hint
  if (d.action === 'waiting') return '开考后可在本页面进入考试'
  return ''
})

const notices = computed(() => {
  const d = detail.value
  if (!d) return []
  const list = []
  if (d.application_status === 'approved') {
    list.push('本场考试已通过入场核实，开考后可直接在本页进入考试，无需再次扫码。')
  } else if (d.entry_type === 'roster') {
    list.push(
      '请在首页点击右上角「扫码」按钮扫描考场码进入本场考试；扫码时将校验考生身份与考试名单，名单外人员无法入场。'
    )
  } else {
    list.push('本场考试不校验名单，扫码即可直接进场答题；暂无基本信息的考生需先完善基本信息。')
  }
  list.push(
    d.late_minutes > 0
      ? `开考后 ${d.late_minutes} 分钟内可进入考场，超过后无法再入场；考试结束时间到达后系统自动收卷。`
      : '本场考试开考后不允许入场；考试结束时间到达后系统自动收卷。'
  )
  if (d.anti_switch) {
    list.push(
      d.switch_rule === 'auto_submit'
        ? `答题期间切屏达到 ${d.switch_threshold} 次将自动交卷，请专注答题。`
        : `答题过程中切屏行为将被记录，累计达到 ${d.switch_threshold} 次将记为违纪。`
    )
  } else {
    list.push('答题过程中请勿退出，退出后计时仍将继续。')
  }
  list.push('单选题只有一个正确答案；多选题需全部选对才得分，少选、错选均不得分。')
  list.push('答题时可标记疑问题，通过答题卡快速定位并回看。')
  list.push(d.auto_submit ? '倒计时结束系统将自动交卷。' : '倒计时结束后请手动交卷。')
  return list
})

function goBack() {
  if (window.history.length > 1) router.back()
  else router.replace('/home')
}

function requireProfile(next) {
  if (auth.profile?.complete) {
    next()
    return
  }
  sheetVisible.value = true
  pendingAction = next
}

let pendingAction = null

function onProfileSaved() {
  if (pendingAction) {
    const next = pendingAction
    pendingAction = null
    setTimeout(next, 400)
  }
}

function onAction() {
  const action = detail.value?.action
  if (action === 'enter' || action === 'resume') {
    requireProfile(() => router.push(`/exam/${detail.value.id}/answer`))
    return
  }
  if (action === 'result') {
    router.push(`/exam/${detail.value.id}/result`)
    return
  }
  if (action === 'scan') {
    router.push('/scan')
  }
}

async function gate() {
  if (auth.profile?.complete || gateShown.value) return
  gateShown.value = true
  try {
    await showConfirmDialog({
      title: '请先完善基本信息',
      message: '参加考试前需先完善姓名与所属机构，完善后即可入场考试',
      confirmButtonText: '去完善',
      cancelButtonText: '暂不'
    })
    sheetVisible.value = true
  } catch (e) {
    router.replace('/home')
  }
}

onMounted(async () => {
  try {
    detail.value = await examApi.detail(examId)
    await gate()
  } catch (e) {
    router.replace('/home')
  }
})
</script>

<style scoped>
.navbar.ghost {
  background: transparent;
  border-bottom: none;
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
}

.hero {
  padding: calc(52px + env(safe-area-inset-top)) 20px 26px;
  background: linear-gradient(150deg, #6d4aff 0%, #8b5cf6 62%, #a78bfa 100%);
  color: #fff;
  border-radius: 0 0 24px 24px;
}

.hero-top {
  display: flex;
  gap: 6px;
  margin-bottom: 12px;
}

.hero .tag {
  background: rgba(255, 255, 255, 0.2);
  color: #fff;
}

.hero .tag.green {
  background: rgba(255, 255, 255, 0.24);
}

.hero h1 {
  margin: 0;
  font-size: 20px;
  line-height: 1.45;
}

.paper {
  margin: 9px 0 0;
  font-size: 12.5px;
  opacity: 0.85;
}

.content {
  padding: 14px 16px 0;
}

.score-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: linear-gradient(120deg, #fff7ea, #fff);
  border-color: #f3e5c8;
}

.score-value {
  font-size: 27px;
  font-weight: 700;
  color: #c47c00;
  line-height: 1.25;
}

.score-total {
  font-size: 13px;
  font-weight: 500;
  color: #b28f5c;
}

.score-link {
  border: none;
  background: transparent;
  color: #b26a00;
  font-size: 12.5px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 2px;
}

.score-icon {
  font-size: 26px;
  color: #c9962f;
  margin-right: 10px;
}

.score-card > div:last-child {
  flex: 1;
}

.overview {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  padding: 15px 0;
}

.overview-cell {
  text-align: center;
  position: relative;
}

.overview-cell + .overview-cell::before {
  content: '';
  position: absolute;
  left: 0;
  top: 7px;
  bottom: 7px;
  width: 1px;
  background: var(--border);
}

.overview-cell strong {
  display: block;
  font-size: 20px;
  color: var(--brand);
}

.overview-cell span {
  font-size: 11.5px;
  color: var(--muted);
}

.info-row {
  display: flex;
  gap: 14px;
  padding: 9px 0;
  border-bottom: 1px dashed var(--border);
}

.info-row:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.info-label {
  width: 66px;
  flex-shrink: 0;
  font-size: 12.5px;
  color: var(--muted);
}

.info-value {
  flex: 1;
  font-size: 12.5px;
  line-height: 1.7;
  text-align: right;
  word-break: break-word;
}

.sections {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  justify-content: flex-end;
}

.section-chip {
  background: var(--brand-soft);
  color: var(--brand);
  border-radius: 7px;
  padding: 2px 8px;
  font-size: 11px;
  font-weight: 600;
}

.notice-list {
  margin: 0;
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 9px;
}

.notice-list li {
  font-size: 12.5px;
  color: #5b566f;
  line-height: 1.75;
}
</style>
