<template>
  <div class="answer-page">
    <template v-if="exam">
      <header class="answer-head">
        <button class="head-btn" @click="tryExit">退出</button>
        <div class="countdown" :class="{ warning: remaining <= 300 }">
          <van-icon name="clock-o" />
          <span>{{ formatSeconds(remaining) }}</span>
        </div>
        <button class="head-btn strong" @click="manualSubmit">交卷</button>
      </header>

      <div class="progress">
        <div class="progress-bar" :style="{ width: `${progress}%` }"></div>
      </div>

      <main class="question-wrap" v-if="current">
        <div class="question-head">
          <span class="qno">第 {{ index + 1 }} / {{ questions.length }} 题</span>
          <span class="tag purple">{{ current.type_label }}</span>
          <span class="qscore">本题 {{ current.score }} 分</span>
        </div>

        <h2 class="stem">{{ current.stem }}</h2>
        <div v-if="current.images && current.images.length" class="stem-images">
          <img v-for="(img, i) in current.images" :key="i" :src="img" alt="题目图片" />
        </div>

        <div class="options">
          <button
            v-for="opt in current.options"
            :key="opt.key"
            class="option"
            :class="{ selected: isSelected(opt.key) }"
            @click="choose(opt.key)"
          >
            <span class="option-key">{{ opt.key }}</span>
            <span class="option-text">{{ opt.content }}</span>
            <span class="option-mark">
              <van-icon v-if="isSelected(opt.key)" name="success" />
            </span>
          </button>
        </div>

        <div class="tools">
          <button class="mark-btn" :class="{ active: marked.includes(current.id) }" @click="toggleMark">
            <van-icon :name="marked.includes(current.id) ? 'bookmark' : 'bookmark-o'" />
            {{ marked.includes(current.id) ? '已标记' : '标记本题' }}
          </button>
          <span class="multi-tip" v-if="current.type === 'multiple'">多选题 · 需全部选对才得分</span>
        </div>
      </main>

      <div v-else class="loading-block">
        <van-loading size="22" /> 正在加载题目…
      </div>

      <footer class="answer-foot">
        <button class="foot-btn" :disabled="index === 0" @click="prev">上一题</button>
        <button class="foot-btn sheet" @click="sheetVisible = true">答题卡 {{ answeredCount }}/{{ questions.length }}</button>
        <button v-if="index < questions.length - 1" class="foot-btn primary" @click="next">下一题</button>
        <button v-else class="foot-btn primary" @click="manualSubmit">交卷</button>
      </footer>

      <van-popup v-model:show="sheetVisible" position="bottom" round>
        <div class="sheet-body">
          <div class="sheet-title">答题卡</div>
          <div class="legend">
            <span><i class="dot answered"></i>已答</span>
            <span><i class="dot current"></i>当前</span>
            <span><i class="dot marked"></i>已标记</span>
            <span><i class="dot"></i>未答</span>
          </div>
          <div class="sheet-grid">
            <button
              v-for="(q, i) in questions"
              :key="q.id"
              class="sheet-cell"
              :class="{
                answered: hasAnswer(q),
                marked: marked.includes(q.id),
                current: i === index
              }"
              @click="jump(i)"
            >
              {{ i + 1 }}
            </button>
          </div>
          <button class="btn ghost" style="margin-top: 16px" @click="sheetVisible = false">关闭</button>
        </div>
      </van-popup>
    </template>

    <div v-else class="loading-block">
      <van-loading size="22" /> 正在进入考试…
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showConfirmDialog, showDialog, showToast } from 'vant'
import { examApi } from '../api'
import { formatSeconds } from '../utils/format'

const route = useRoute()
const router = useRouter()
const examId = Number(route.params.id)

const exam = ref(null)
const questions = ref([])
const answers = ref({})
const marked = ref([])
const index = ref(0)
const remaining = ref(0)
const sheetVisible = ref(false)
const submitting = ref(false)
const finished = ref(false)

let tickTimer = null
let saveTimer = null
let hiddenFlag = false

const current = computed(() => questions.value[index.value])
const answeredCount = computed(() => questions.value.filter((q) => hasAnswer(q)).length)
const progress = computed(() =>
  questions.value.length ? Math.round((answeredCount.value / questions.value.length) * 100) : 0
)

function hasAnswer(q) {
  return (answers.value[String(q.id)] || []).length > 0
}

function isSelected(key) {
  if (!current.value) return false
  return (answers.value[String(current.value.id)] || []).includes(key)
}

function choose(key) {
  const q = current.value
  if (!q || finished.value) return
  const qid = String(q.id)
  const picked = answers.value[qid] || []
  if (q.type === 'multiple') {
    const next = picked.includes(key) ? picked.filter((k) => k !== key) : [...picked, key]
    answers.value = { ...answers.value, [qid]: next.sort() }
  } else {
    answers.value = { ...answers.value, [qid]: [key] }
  }
  scheduleSave()
}

function toggleMark() {
  const q = current.value
  if (!q) return
  marked.value = marked.value.includes(q.id)
    ? marked.value.filter((id) => id !== q.id)
    : [...marked.value, q.id]
  scheduleSave()
}

function prev() {
  if (index.value > 0) index.value -= 1
}

function next() {
  if (index.value < questions.value.length - 1) index.value += 1
}

function jump(i) {
  index.value = i
  sheetVisible.value = false
}

function scheduleSave() {
  clearTimeout(saveTimer)
  saveTimer = setTimeout(saveNow, 1000)
}

async function saveNow() {
  if (!exam.value || finished.value) return
  try {
    await examApi.save(examId, { answers: answers.value, marked: marked.value })
  } catch (e) {
    // 自动保存失败不打断答题，交卷时会再次提交
  }
}

function startTimer(seconds) {
  remaining.value = seconds
  clearInterval(tickTimer)
  tickTimer = setInterval(() => {
    if (finished.value) return
    remaining.value -= 1
    if (remaining.value <= 0) {
      remaining.value = 0
      clearInterval(tickTimer)
      doSubmit('timeout', '考试时间已结束，系统已自动交卷')
    }
  }, 1000)
}

function stopTimer() {
  clearInterval(tickTimer)
  tickTimer = null
}

async function goAfterSubmit() {
  try {
    const res = await examApi.result(examId)
    router.replace(res.available ? `/exam/${examId}/result?from=submit` : '/home')
  } catch (e) {
    router.replace('/home')
  }
}

async function doSubmit(type, tip) {
  if (submitting.value || finished.value) return
  submitting.value = true
  stopTimer()
  finished.value = true
  try {
    const res = await examApi.submit(examId, {
      answers: answers.value,
      marked: marked.value,
      submit_type: type
    })
    if (tip) showToast({ message: tip, position: 'middle', duration: 2400 })
    if (res.score_available) {
      router.replace(`/exam/${examId}/result?from=submit`)
    } else {
      showToast({ message: '交卷成功，成绩将于考试结束后公布', position: 'middle', duration: 2400 })
      router.replace('/home')
    }
  } catch (e) {
    finished.value = false
    submitting.value = false
    startTimer(remaining.value)
  }
}

async function manualSubmit() {
  if (finished.value || submitting.value) return
  const earlyBlocked =
    !exam.value.allow_early_submit && exam.value.end_at && new Date(exam.value.end_at) > new Date()
  if (earlyBlocked) {
    showToast('本场考试不允许提前交卷')
    return
  }
  const unanswered = questions.value.length - answeredCount.value
  try {
    await showConfirmDialog({
      title: '确认交卷',
      message: unanswered
        ? `还有 ${unanswered} 题未作答，交卷后不可修改答案。`
        : '已全部作答，确定提交试卷吗？',
      confirmButtonText: '确认交卷',
      cancelButtonText: '取消'
    })
  } catch (e) {
    return
  }
  doSubmit('normal')
}

async function tryExit() {
  try {
    await showConfirmDialog({
      title: '退出答题',
      message: '退出后本次答题进度将保留，计时仍会继续',
      confirmButtonText: '退出',
      cancelButtonText: '取消'
    })
  } catch (e) {
    return
  }
  await saveNow()
  router.replace(`/exam/${examId}`)
}

async function reportSwitch() {
  if (!exam.value?.anti_switch || finished.value) return
  try {
    const res = await examApi.reportSwitch(examId, { answers: answers.value, marked: marked.value })
    if (res.auto_submitted) {
      finished.value = true
      stopTimer()
      await showDialog({
        title: '已自动交卷',
        message: `检测到切屏 ${res.switch_count} 次，已达到上限（${res.threshold} 次），系统已自动交卷`,
        confirmButtonText: '查看结果'
      })
      goAfterSubmit()
      return
    }
    const left = Math.max(0, res.threshold - res.switch_count + 1)
    showDialog({
      title: '切屏提醒',
      message:
        res.rule === 'auto_submit'
          ? `检测到您离开了答题页面。\n再切屏 ${left} 次将自动交卷，请专注答题。`
          : `检测到您离开了答题页面。\n切屏行为已被记录（${res.switch_count} 次），累计达到 ${res.threshold} 次将记为违纪。`,
      confirmButtonText: '知道了'
    })
  } catch (e) {
    // 忽略上报失败
  }
}

function onVisibilityChange() {
  if (document.visibilityState === 'hidden') {
    hiddenFlag = true
    scheduleSave()
  } else if (hiddenFlag) {
    hiddenFlag = false
    reportSwitch()
  }
}

onMounted(async () => {
  try {
    const data = await examApi.start(examId)
    exam.value = data.exam
    questions.value = data.questions
    answers.value = { ...(data.record.answers || {}) }
    marked.value = [...(data.record.marked || [])]
    startTimer(data.record.remaining_seconds)
    document.addEventListener('visibilitychange', onVisibilityChange)
  } catch (e) {
    router.replace(`/exam/${examId}`)
  }
})

onBeforeUnmount(() => {
  stopTimer()
  clearTimeout(saveTimer)
  document.removeEventListener('visibilitychange', onVisibilityChange)
  saveNow()
})
</script>

<style scoped>
.answer-page {
  min-height: 100vh;
  background: var(--bg);
  padding-bottom: calc(82px + env(safe-area-inset-bottom));
}

.answer-head {
  position: sticky;
  top: 0;
  z-index: 30;
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  padding: env(safe-area-inset-top) 16px 0;
  background: #fff;
  border-bottom: 1px solid var(--border);
}

.head-btn {
  border: none;
  background: transparent;
  font-size: 13.5px;
  color: var(--muted);
  padding: 6px 0;
}

.head-btn.strong {
  color: var(--brand);
  font-weight: 650;
}

.countdown {
  display: flex;
  align-items: center;
  gap: 5px;
  height: 32px;
  padding: 0 14px;
  border-radius: 16px;
  background: var(--brand-soft);
  color: var(--brand);
  font-size: 14px;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
}

.countdown.warning {
  background: #fdecec;
  color: var(--danger);
}

.progress {
  height: 3px;
  background: #ece8f7;
}

.progress-bar {
  height: 100%;
  background: linear-gradient(90deg, #8b5cf6, #6d4aff);
  transition: width 0.25s ease;
}

.question-wrap {
  padding: 18px 16px 0;
}

.question-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.qno {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--muted);
}

.qscore {
  margin-left: auto;
  font-size: 11.5px;
  color: var(--muted);
}

.stem {
  margin: 0 0 14px;
  font-size: 16px;
  line-height: 1.75;
  font-weight: 600;
  word-break: break-word;
}

.stem-images {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 14px;
}

.stem-images img {
  width: 100%;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: #fff;
}

.options {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.option {
  display: flex;
  align-items: flex-start;
  gap: 11px;
  width: 100%;
  text-align: left;
  padding: 13px 14px;
  border-radius: 14px;
  border: 1px solid var(--border);
  background: #fff;
  font-size: 14px;
  line-height: 1.6;
  color: var(--text);
  transition: border-color 0.15s, background 0.15s;
}

.option.selected {
  border-color: var(--brand);
  background: var(--brand-soft);
}

.option-key {
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #f2f0fa;
  color: #6f6a86;
  display: grid;
  place-items: center;
  font-size: 12px;
  font-weight: 650;
  margin-top: 1px;
}

.option.selected .option-key {
  background: var(--brand);
  color: #fff;
}

.option-text {
  flex: 1;
  word-break: break-word;
}

.option-mark {
  color: var(--brand);
  font-size: 16px;
  width: 16px;
  flex-shrink: 0;
}

.tools {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 20px;
}

.mark-btn {
  display: flex;
  align-items: center;
  gap: 5px;
  height: 32px;
  padding: 0 13px;
  border-radius: 16px;
  border: 1px solid var(--border);
  background: #fff;
  color: var(--muted);
  font-size: 12px;
}

.mark-btn.active {
  border-color: #f2c94c;
  background: #fff8e1;
  color: #b8860b;
}

.multi-tip {
  font-size: 11px;
  color: var(--muted);
}

.answer-foot {
  position: fixed;
  left: 50%;
  bottom: 0;
  transform: translateX(-50%);
  width: 100%;
  max-width: 480px;
  display: flex;
  gap: 10px;
  padding: 12px 16px calc(12px + env(safe-area-inset-bottom));
  background: rgba(255, 255, 255, 0.98);
  border-top: 1px solid var(--border);
  z-index: 30;
}

.foot-btn {
  flex: 1;
  height: 44px;
  border-radius: 12px;
  border: 1px solid var(--border);
  background: #fff;
  font-size: 14px;
  color: var(--text);
}

.foot-btn:disabled {
  color: #c5c0d6;
}

.foot-btn.sheet {
  flex: 1.15;
  color: var(--brand);
  border-color: #ddd4ff;
  background: var(--brand-soft);
  font-weight: 600;
  font-size: 13px;
}

.foot-btn.primary {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
  font-weight: 650;
}

.legend {
  display: flex;
  justify-content: center;
  gap: 16px;
  font-size: 11.5px;
  color: var(--muted);
  margin-bottom: 14px;
}

.legend span {
  display: flex;
  align-items: center;
  gap: 5px;
}

.dot {
  width: 12px;
  height: 12px;
  border-radius: 4px;
  border: 1px solid var(--border);
  background: #fff;
  display: inline-block;
}

.dot.answered {
  background: var(--brand);
  border-color: var(--brand);
}

.dot.current {
  border: 2px solid var(--brand);
}

.dot.marked {
  background: #fff6dc;
  border-color: #eabc35;
}

.sheet-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 10px;
}

.sheet-cell {
  aspect-ratio: 1;
  border-radius: 10px;
  border: 1px solid var(--border);
  background: #fff;
  font-size: 13px;
  color: var(--text);
}

.sheet-cell.answered {
  background: var(--brand);
  border-color: var(--brand);
  color: #fff;
}

.sheet-cell.marked {
  background: #fff6dc;
  border-color: #eabc35;
  color: #a97c07;
}

.sheet-cell.current {
  box-shadow: 0 0 0 2px rgba(109, 74, 255, 0.45);
}
</style>
