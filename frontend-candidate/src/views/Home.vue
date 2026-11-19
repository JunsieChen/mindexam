<template>
  <div class="page with-tabbar">
    <header class="hero">
      <div class="hero-text">
        <p class="hello">你好，欢迎参加考试</p>
        <h1>{{ auth.profile?.name || '未完善' }}</h1>
        <p class="org" v-if="auth.profile?.org_name">{{ auth.profile.org_name }}</p>
      </div>
      <button class="scan-btn" @click="router.push('/scan')">
        <van-icon name="scan" />
        <span>扫码</span>
      </button>
    </header>

    <div class="stats">
      <div class="stat">
        <strong>{{ counts.not_started }}</strong>
        <span>未开始</span>
      </div>
      <div class="stat">
        <strong class="brand-number">{{ counts.ongoing }}</strong>
        <span>进行中</span>
      </div>
      <div class="stat">
        <strong>{{ counts.ended }}</strong>
        <span>已结束</span>
      </div>
    </div>

    <div class="content">
      <div v-if="strips.length" class="strips">
        <div v-for="s in strips" :key="`app-${s.id}`" class="strip" @click="focusExam(s)">
          <span class="tag" :class="stripTagClass(s)">{{ stripLabel(s) }}</span>
          <div class="strip-main">
            <div class="strip-name">{{ s.name }}</div>
            <div class="strip-desc">{{ stripDesc(s) }}</div>
          </div>
          <van-icon name="arrow" color="#b3aec6" />
        </div>
      </div>

      <div class="tabs">
        <button
          v-for="t in tabs"
          :key="t.key"
          class="tab"
          :class="{ active: tab === t.key }"
          @click="tab = t.key"
        >
          {{ t.label }}
          <span class="tab-count" v-if="counts[t.key] !== undefined">{{ counts[t.key] }}</span>
        </button>
      </div>

      <div v-if="loading" class="loading-block">
        <van-loading size="22" /> 正在加载考试安排…
      </div>

      <template v-else>
        <div v-if="!tabList.length" class="empty">
          <div class="empty-art"><van-icon name="notes-o" /></div>
          <div class="empty-title">{{ emptyText.title }}</div>
          <div>{{ emptyText.desc }}</div>
        </div>

        <div
          v-for="e in tabList"
          :id="`exam-card-${e.id}`"
          :key="e.id"
          class="exam-card"
          :class="{ highlight: highlightId === e.id }"
          @click="router.push(`/exam/${e.id}`)"
        >
          <div class="exam-top">
            <span class="tag" :class="EXAM_STATUS_CLASS[e.status]">{{ EXAM_STATUS_TEXT[e.status] }}</span>
            <span class="exam-score">{{ e.question_count }} 题 · {{ e.total_score }} 分</span>
          </div>
          <h3>{{ e.name }}</h3>
          <p class="meta">
            <van-icon name="clock-o" />
            {{ formatTime(e.start_time) }} 至 {{ formatTime(e.end_time) }} · 时长
            {{ durationMinutes(e.start_at, e.end_at) }} 分钟
          </p>
          <p class="meta">
            <van-icon name="friends-o" />
            考生范围：{{ e.org_scope_text }}
          </p>
          <div class="exam-foot">
            <span class="exam-hint">{{ e.entry_hint }}</span>
            <span class="chip" :class="entryClass(e.entry_action)">{{ e.entry_text }}</span>
          </div>
        </div>
      </template>
    </div>

    <AppTabbar active="home" />
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { examApi } from '../api'
import { useAuthStore } from '../stores/auth'
import AppTabbar from '../components/AppTabbar.vue'
import {
  EXAM_STATUS_CLASS,
  EXAM_STATUS_TEXT,
  durationMinutes,
  formatTime
} from '../utils/format'

const router = useRouter()
const route = useRoute()
const auth = useAuthStore()
const items = ref([])
const loading = ref(true)
const tab = ref('ongoing')
const highlightId = ref(null)

const tabs = [
  { key: 'ongoing', label: '进行中' },
  { key: 'not_started', label: '未开始' },
  { key: 'ended', label: '已结束' }
]

const counts = computed(() => {
  const result = { ongoing: 0, not_started: 0, ended: 0 }
  items.value.forEach((e) => {
    if (result[e.status] !== undefined) result[e.status] += 1
  })
  return result
})

const tabList = computed(() =>
  items.value
    .filter((e) => e.status === tab.value)
    .slice()
    .sort((a, b) => (a.start_time < b.start_time ? 1 : -1))
)

const emptyText = computed(() => {
  if (tab.value === 'ongoing') {
    return { title: '暂无进行中的考试', desc: '进行中的考试可在这里进入' }
  }
  if (tab.value === 'not_started') {
    return { title: '暂未安排考试', desc: '有新的考试安排时会第一时间通知您' }
  }
  return { title: '暂无已结束的考试', desc: '完成考试后可在这里查看成绩' }
})

const strips = computed(() =>
  items.value
    .filter((e) => e.application_status && e.status !== 'ended')
    .slice()
    .sort((a, b) => {
      const order = { pending: 0, approved: 1, rejected: 2 }
      return (order[a.application_status] ?? 9) - (order[b.application_status] ?? 9)
    })
)

function stripLabel(e) {
  return { pending: '待核实', approved: '已授权', rejected: '未通过' }[e.application_status] || ''
}

function stripTagClass(e) {
  return { pending: 'orange', approved: 'green', rejected: 'red' }[e.application_status] || 'gray'
}

function stripDesc(e) {
  if (e.application_status === 'pending') {
    return `入场申请已提交${e.application_time ? `（${e.application_time}）` : ''}· 等待监考老师核实`
  }
  if (e.application_status === 'approved') {
    return e.status === 'ongoing'
      ? '已通过核实 · 可直接进入本场考试，无需再次扫码'
      : '已通过核实 · 开考后可直接进入本场考试，无需再次扫码'
  }
  if (e.application_status === 'rejected') return '申请未通过核实 · 无法参加本场考试'
  return ''
}

const ENTRY_CLASS = {
  result: 'purple',
  enter: 'purple',
  resume: 'purple',
  scan: 'blue',
  waiting: 'gray',
  pending: 'gray',
  rejected: 'gray',
  late: 'gray',
  ended: 'gray',
  submitted: 'gray'
}

function entryClass(action) {
  return ENTRY_CLASS[action] || 'gray'
}

function focusExam(exam) {
  tab.value = exam.status
  highlightId.value = exam.id
  nextTick(() => {
    document.getElementById(`exam-card-${exam.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  })
  setTimeout(() => (highlightId.value = null), 2600)
}

async function load() {
  loading.value = true
  try {
    const data = await examApi.list()
    items.value = data.items
    const focusId = Number(route.query.focus)
    const focused = focusId && items.value.find((e) => e.id === focusId)
    if (focused) {
      tab.value = focused.status
      highlightId.value = focused.id
      nextTick(() => {
        document.getElementById(`exam-card-${focused.id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' })
      })
      setTimeout(() => (highlightId.value = null), 3000)
    } else if (!items.value.some((e) => e.status === tab.value)) {
      if (counts.value.not_started) tab.value = 'not_started'
      else if (counts.value.ended) tab.value = 'ended'
    }
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  load()
  auth.loadProfile().catch(() => {})
})
</script>

<style scoped>
.hero {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: calc(28px + env(safe-area-inset-top)) 20px 58px;
  background: linear-gradient(150deg, #6d4aff 0%, #8b5cf6 60%, #a78bfa 100%);
  color: #fff;
  border-radius: 0 0 26px 26px;
}

.hello {
  margin: 0 0 6px;
  font-size: 12px;
  opacity: 0.82;
}

.hero h1 {
  margin: 0;
  font-size: 23px;
  letter-spacing: 0.5px;
}

.org {
  margin: 5px 0 0;
  font-size: 12px;
  opacity: 0.85;
}

.scan-btn {
  display: flex;
  align-items: center;
  gap: 5px;
  height: 34px;
  padding: 0 13px;
  border-radius: 17px;
  border: 1px solid rgba(255, 255, 255, 0.45);
  background: rgba(255, 255, 255, 0.16);
  color: #fff;
  font-size: 12.5px;
  font-weight: 600;
  backdrop-filter: blur(6px);
}

.scan-btn .van-icon {
  font-size: 16px;
}

.stats {
  position: relative;
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  margin: -40px 16px 0;
  background: #fff;
  border-radius: 18px;
  box-shadow: 0 10px 30px rgba(63, 40, 140, 0.1);
  padding: 14px 0;
  z-index: 2;
}

.stat {
  text-align: center;
  position: relative;
}

.stat + .stat::before {
  content: '';
  position: absolute;
  left: 0;
  top: 6px;
  bottom: 6px;
  width: 1px;
  background: var(--border);
}

.stat strong {
  display: block;
  font-size: 22px;
  line-height: 1.2;
  font-weight: 700;
}

.brand-number {
  color: var(--brand);
}

.stat span {
  font-size: 11.5px;
  color: var(--muted);
}

.content {
  padding: 14px 16px 0;
}

.strips {
  margin-bottom: 12px;
}

.strip {
  display: flex;
  align-items: center;
  gap: 10px;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 13px;
  padding: 10px 12px;
  margin-bottom: 8px;
}

.strip-main {
  flex: 1;
  min-width: 0;
}

.strip-name {
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.strip-desc {
  font-size: 11px;
  color: var(--muted);
  margin-top: 2px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tabs {
  display: flex;
  gap: 6px;
  padding: 4px;
  background: #efecf9;
  border-radius: 12px;
  margin-bottom: 14px;
}

.tab {
  flex: 1;
  height: 34px;
  border: none;
  background: transparent;
  border-radius: 9px;
  font-size: 13px;
  color: #6f6a86;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.tab.active {
  background: #fff;
  color: var(--brand);
  font-weight: 650;
  box-shadow: 0 2px 8px rgba(80, 60, 160, 0.1);
}

.tab-count {
  font-size: 10.5px;
  background: rgba(109, 74, 255, 0.1);
  color: var(--brand);
  border-radius: 999px;
  padding: 0 5px;
  line-height: 15px;
}

.exam-card {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 14px 15px 12px;
  margin-bottom: 12px;
  transition: box-shadow 0.2s, border-color 0.2s;
}

.exam-card:active {
  border-color: #cabaff;
}

.exam-card.highlight {
  border-color: var(--brand);
  box-shadow: 0 0 0 3px rgba(109, 74, 255, 0.14);
}

.exam-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.exam-score {
  font-size: 11.5px;
  color: var(--muted);
}

.exam-card h3 {
  margin: 9px 0 8px;
  font-size: 15.5px;
  line-height: 1.45;
}

.meta {
  margin: 0 0 5px;
  font-size: 11.5px;
  color: var(--muted);
  display: flex;
  align-items: center;
  gap: 4px;
}

.exam-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed var(--border);
}

.exam-hint {
  flex: 1;
  font-size: 11px;
  color: #9a95b0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
