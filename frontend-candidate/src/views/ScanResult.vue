<template>
  <div class="result-page" v-if="result">
    <div class="result-body">
      <div class="result-icon" :class="tone">
        <van-icon :name="iconName" />
      </div>
      <h1>{{ result.title }}</h1>
      <p class="message">{{ result.message }}</p>

      <div v-if="result.exam_name" class="exam-chip">
        <div class="chip-name">{{ result.exam_name }}</div>
        <div class="chip-code">考场码 {{ result.exam_id_code }}</div>
      </div>
    </div>

    <div class="result-actions">
      <button class="btn" @click="primaryAction">{{ primaryText }}</button>
      <button class="btn plain" @click="secondaryAction">{{ secondaryText }}</button>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useScanStore } from '../stores/scan'

const router = useRouter()
const scanStore = useScanStore()
const result = computed(() => scanStore.result)

const iconName = computed(() => {
  const map = { success: 'checked', warning: 'warning-o', error: 'close', info: 'info-o' }
  return map[result.value?.result] || 'info-o'
})

const tone = computed(() => result.value?.result || 'info')

const primaryText = computed(() => {
  const r = result.value
  if (!r) return ''
  if (r.result === 'success') return '进入考试详情'
  if (r.next === 'supplement') return '补充个人信息'
  if (r.next === 'detail') return '查看考试详情'
  return '重新扫码'
})

const secondaryText = computed(() => {
  const r = result.value
  if (!r) return ''
  if (r.result === 'success') return '返回首页'
  if (r.next === 'supplement' || r.next === 'detail') return '重新扫码'
  return '返回首页'
})

function primaryAction() {
  const r = result.value
  if (r.result === 'success') {
    router.replace(`/exam/${r.exam_id}`)
    return
  }
  if (r.next === 'supplement') {
    router.replace(`/supplement/${r.exam_id}`)
    return
  }
  if (r.next === 'detail') {
    router.replace(`/exam/${r.exam_id}`)
    return
  }
  router.replace('/scan')
}

function secondaryAction() {
  const r = result.value
  if (r.result === 'success') {
    router.replace('/home')
    return
  }
  if (r.next === 'supplement' || r.next === 'detail') {
    router.replace('/scan')
    return
  }
  router.replace('/home')
}

onMounted(() => {
  if (!scanStore.result) router.replace('/scan')
})
</script>

<style scoped>
.result-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  padding: calc(40px + env(safe-area-inset-top)) 24px calc(24px + env(safe-area-inset-bottom));
  background: #fff;
}

.result-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding-top: 30px;
}

.result-icon {
  width: 92px;
  height: 92px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 46px;
  margin-bottom: 22px;
}

.result-icon.success {
  color: var(--success);
  background: #e9f9ef;
}

.result-icon.warning {
  color: #e08a00;
  background: #fff6e6;
}

.result-icon.error {
  color: var(--danger);
  background: #fdecec;
}

.result-icon.info {
  color: var(--blue);
  background: #eaf2ff;
}

h1 {
  margin: 0 0 12px;
  font-size: 21px;
  color: var(--text);
}

.message {
  margin: 0;
  font-size: 13.5px;
  color: var(--muted);
  line-height: 1.8;
  max-width: 300px;
}

.exam-chip {
  margin-top: 26px;
  width: 100%;
  border: 1px solid var(--border);
  background: #faf9ff;
  border-radius: 14px;
  padding: 14px 16px;
  text-align: left;
}

.chip-name {
  font-size: 14px;
  font-weight: 600;
}

.chip-code {
  margin-top: 5px;
  font-size: 11px;
  color: var(--muted);
  font-family: 'SFMono-Regular', Menlo, monospace;
}

.result-actions {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
</style>
