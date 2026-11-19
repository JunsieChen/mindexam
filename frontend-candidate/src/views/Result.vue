<template>
  <div class="page" v-if="data">
    <div class="navbar">
      <button class="icon-btn" @click="router.replace('/home')"><van-icon name="arrow-left" /></button>
      <div class="nav-title">考试成绩</div>
    </div>

    <template v-if="data.available">
      <div class="body">
        <div class="ring-card">
          <p class="ring-title">{{ title }}</p>
          <div class="ring" :style="ringStyle">
            <div class="ring-inner">
              <span class="ring-score">{{ animatedScore }}</span>
              <span class="ring-total">满分 {{ data.total_score }}</span>
            </div>
          </div>
        </div>

        <div class="card stats">
          <div class="stat-cell">
            <strong>{{ data.correct_count }}/{{ data.total_count }}</strong>
            <span>答对题数</span>
          </div>
          <div class="stat-cell">
            <strong>{{ durationText(data.duration_seconds) }}</strong>
            <span>答题用时</span>
          </div>
          <div class="stat-cell">
            <strong>{{ accuracy }}%</strong>
            <span>正确率</span>
          </div>
        </div>

        <div class="card">
          <h2 class="section-title">题型得分</h2>
          <div v-for="g in groups" :key="g.type" class="type-row">
            <div class="type-head">
              <span class="type-name">{{ g.label }}（{{ g.total }} 题）</span>
              <span class="type-count">{{ g.correct }}/{{ g.total }}</span>
            </div>
            <div class="type-bar">
              <div class="type-bar-inner" :style="{ width: `${g.percent}%` }"></div>
            </div>
          </div>
          <div v-if="!groups.length" class="muted small">暂无题型数据</div>
        </div>
      </div>

      <div class="footer-bar">
        <button class="btn" @click="router.push(`/exam/${examId}/analysis`)">查看答题详情</button>
        <button class="btn plain" style="margin-top: 10px" @click="router.replace('/home')">返回首页</button>
      </div>
    </template>

    <div v-else class="unavailable">
      <div class="unavailable-icon"><van-icon name="clock-o" /></div>
      <h2>{{ data.exam_name }}</h2>
      <p>{{ data.message }}</p>
      <button class="btn" style="margin-top: 24px" @click="router.replace('/home')">返回首页</button>
      <button class="btn plain" style="margin-top: 10px" @click="router.replace(`/exam/${examId}`)">查看考试详情</button>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { examApi } from '../api'
import { durationText, TYPE_LABEL } from '../utils/format'

const route = useRoute()
const router = useRouter()
const examId = Number(route.params.id)
const data = ref(null)
const animatedScore = ref(0)
const animatedPercent = ref(0)

const title = computed(() =>
  route.query.from === 'submit' ? '本次考试得分' : data.value?.exam_name || '本次考试得分'
)

const accuracy = computed(() => {
  if (!data.value?.total_count) return 0
  return Math.round((data.value.correct_count / data.value.total_count) * 100)
})

const groups = computed(() => {
  if (!data.value?.questions) return []
  const order = ['single', 'multiple', 'judge']
  const map = {}
  data.value.questions.forEach((q) => {
    if (!map[q.type]) {
      map[q.type] = { type: q.type, label: TYPE_LABEL[q.type] || q.type_label, total: 0, correct: 0 }
    }
    map[q.type].total += 1
    if (q.correct) map[q.type].correct += 1
  })
  return order
    .filter((t) => map[t])
    .map((t) => ({
      ...map[t],
      percent: map[t].total ? Math.round((map[t].correct / map[t].total) * 100) : 0
    }))
})

const ringStyle = computed(() => {
  const percent = Math.min(100, Math.max(0, animatedPercent.value))
  return {
    background: `conic-gradient(#6d4aff 0 ${percent}%, #efecf9 ${percent}% 100%)`
  }
})

function animate() {
  const score = data.value?.score || 0
  const total = data.value?.total_score || 0
  const targetPercent = total ? (score / total) * 100 : 0
  const duration = 700
  const start = performance.now()
  const step = (now) => {
    const p = Math.min(1, (now - start) / duration)
    const eased = 1 - Math.pow(1 - p, 3)
    animatedScore.value = Math.round(score * eased)
    animatedPercent.value = targetPercent * eased
    if (p < 1) requestAnimationFrame(step)
  }
  requestAnimationFrame(step)
}

onMounted(async () => {
  try {
    data.value = await examApi.result(examId)
    if (data.value.available) animate()
  } catch (e) {
    router.replace(`/exam/${examId}`)
  }
})
</script>

<style scoped>
.body {
  padding: 16px 16px 120px;
}

.ring-card {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 20px 16px 24px;
  text-align: center;
}

.ring-title {
  margin: 0 0 16px;
  font-size: 13px;
  color: var(--muted);
}

.ring {
  width: 178px;
  height: 178px;
  border-radius: 50%;
  margin: 0 auto;
  display: grid;
  place-items: center;
  position: relative;
}

.ring-inner {
  width: 142px;
  height: 142px;
  border-radius: 50%;
  background: #fff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  box-shadow: inset 0 0 12px rgba(109, 74, 255, 0.06);
}

.ring-score {
  font-size: 44px;
  font-weight: 700;
  color: var(--brand);
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}

.ring-total {
  font-size: 11.5px;
  color: var(--muted);
  margin-top: 3px;
}

.stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  padding: 16px 0;
}

.stat-cell {
  text-align: center;
  position: relative;
  padding: 0 4px;
}

.stat-cell + .stat-cell::before {
  content: '';
  position: absolute;
  left: 0;
  top: 4px;
  bottom: 4px;
  width: 1px;
  background: var(--border);
}

.stat-cell strong {
  display: block;
  font-size: 15px;
  margin-bottom: 4px;
}

.stat-cell span {
  font-size: 11px;
  color: var(--muted);
}

.type-row + .type-row {
  margin-top: 14px;
}

.type-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12.5px;
  margin-bottom: 6px;
}

.type-name {
  color: var(--text);
}

.type-count {
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}

.type-bar {
  height: 7px;
  border-radius: 4px;
  background: #f0edfa;
  overflow: hidden;
}

.type-bar-inner {
  height: 100%;
  border-radius: 4px;
  background: linear-gradient(90deg, #8b5cf6, #6d4aff);
  transition: width 0.6s ease;
}

.unavailable {
  padding: 70px 28px 40px;
  text-align: center;
}

.unavailable-icon {
  width: 84px;
  height: 84px;
  margin: 0 auto 18px;
  border-radius: 50%;
  background: var(--brand-soft);
  color: var(--brand);
  display: grid;
  place-items: center;
  font-size: 36px;
}

.unavailable h2 {
  margin: 0 0 10px;
  font-size: 17px;
}

.unavailable p {
  margin: 0;
  color: var(--muted);
  font-size: 13px;
  line-height: 1.7;
}
</style>
