<template>
  <div class="page" v-if="data">
    <div class="navbar">
      <button class="icon-btn" @click="router.replace(`/exam/${examId}/result`)">
        <van-icon name="arrow-left" />
      </button>
      <div class="nav-title">答题详情</div>
    </div>

    <div class="body">
      <div class="summary">
        共 <strong>{{ data.total_count }}</strong> 题，答对
        <strong class="text-success">{{ data.correct_count }}</strong> 题，答错
        <strong class="text-danger">{{ data.total_count - data.correct_count }}</strong> 题
      </div>

      <div v-for="q in data.questions" :key="q.id" class="q-card">
        <div class="q-head">
          <span class="q-no">{{ q.no }}</span>
          <span class="tag purple">{{ q.type_label }}</span>
          <span class="tag" :class="q.correct ? 'green' : 'red'" style="margin-left: auto">
            {{ q.correct ? '答对' : '答错' }}
          </span>
        </div>

        <h3 class="stem">{{ q.stem }}</h3>
        <div v-if="q.images && q.images.length" class="stem-images">
          <img v-for="(img, i) in q.images" :key="i" :src="img" alt="题目图片" />
        </div>

        <div class="options">
          <div
            v-for="opt in q.options"
            :key="opt.key"
            class="option"
            :class="optionClass(q, opt.key)"
          >
            <span class="option-key">{{ opt.key }}</span>
            <span class="option-text">{{ opt.content }}</span>
            <span v-if="optionBadge(q, opt.key)" class="option-badge">
              {{ optionBadge(q, opt.key) }}
            </span>
          </div>
        </div>

        <div v-if="q.analysis" class="analysis">
          <span class="analysis-label">解析</span>
          <p>{{ q.analysis }}</p>
        </div>
      </div>

      <button class="btn plain" style="margin-top: 6px" @click="router.replace('/home')">返回首页</button>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { examApi } from '../api'

const route = useRoute()
const router = useRouter()
const examId = Number(route.params.id)
const data = ref(null)

function isCorrectOption(q, key) {
  return (q.answer || []).map(String).includes(String(key))
}

function isUserOption(q, key) {
  return (q.user_answer || []).map(String).includes(String(key))
}

function optionClass(q, key) {
  const right = isCorrectOption(q, key)
  const picked = isUserOption(q, key)
  if (right && picked) return 'right picked'
  if (right) return 'right'
  if (picked) return 'wrong'
  return ''
}

function optionBadge(q, key) {
  const right = isCorrectOption(q, key)
  const picked = isUserOption(q, key)
  if (right && picked) return '已选 · 正确'
  if (right) return '正确答案'
  if (picked) return '你的答案'
  return ''
}

onMounted(async () => {
  try {
    const res = await examApi.result(examId)
    if (!res.available) {
      router.replace(`/exam/${examId}/result`)
      return
    }
    data.value = res
  } catch (e) {
    router.replace(`/exam/${examId}`)
  }
})
</script>

<style scoped>
.body {
  padding: 14px 16px 40px;
}

.summary {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 12px 14px;
  font-size: 12.5px;
  color: #5b566f;
  margin-bottom: 12px;
}

.q-card {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 15px;
  margin-bottom: 12px;
}

.q-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.q-no {
  width: 24px;
  height: 24px;
  border-radius: 8px;
  background: var(--brand-soft);
  color: var(--brand);
  font-size: 12px;
  font-weight: 650;
  display: grid;
  place-items: center;
}

.stem {
  margin: 0 0 12px;
  font-size: 14.5px;
  line-height: 1.7;
  font-weight: 600;
  word-break: break-word;
}

.stem-images {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.stem-images img {
  width: 100%;
  border-radius: 10px;
  border: 1px solid var(--border);
}

.options {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.option {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 11px;
  border: 1px solid var(--border);
  background: #fbfaff;
  font-size: 13px;
  line-height: 1.6;
}

.option-key {
  flex-shrink: 0;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #eeeafa;
  color: #6f6a86;
  display: grid;
  place-items: center;
  font-size: 11.5px;
  font-weight: 650;
}

.option-text {
  flex: 1;
  word-break: break-word;
}

.option-badge {
  flex-shrink: 0;
  font-size: 10.5px;
  font-weight: 600;
  border-radius: 6px;
  padding: 1px 6px;
  white-space: nowrap;
  align-self: center;
}

.option.right {
  border-color: #b7e4c7;
  background: #f2fbf5;
}

.option.right .option-key {
  background: var(--success);
  color: #fff;
}

.option.right .option-badge {
  background: #e1f6e9;
  color: var(--success);
}

.option.wrong {
  border-color: #f5c2c2;
  background: #fff7f7;
}

.option.wrong .option-key {
  background: var(--danger);
  color: #fff;
}

.option.wrong .option-badge {
  background: #fde3e3;
  color: var(--danger);
}

.option.right.picked .option-badge {
  background: #d5f1df;
}

.analysis {
  margin-top: 13px;
  background: #faf8ff;
  border-radius: 11px;
  padding: 11px 13px;
}

.analysis-label {
  display: inline-block;
  font-size: 11px;
  font-weight: 650;
  color: var(--brand);
  background: var(--brand-soft);
  border-radius: 6px;
  padding: 1px 7px;
  margin-bottom: 6px;
}

.analysis p {
  margin: 0;
  font-size: 12.5px;
  color: #5b566f;
  line-height: 1.75;
}
</style>
