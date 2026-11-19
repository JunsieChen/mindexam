<template>
  <div class="page with-tabbar">
    <header class="me-hero">
      <div class="avatar">{{ initial }}</div>
      <div class="me-info">
        <h1>{{ profile?.name || '未完善' }}</h1>
        <p v-if="profile?.org_name">{{ profile.org_name }}</p>
      </div>
    </header>

    <div class="content">
      <div class="card list-card">
        <button class="row" @click="sheetVisible = true">
          <span class="row-label">基本信息</span>
          <span class="row-value">{{ basicSummary }}</span>
          <van-icon name="arrow" color="#b3aec6" />
        </button>
        <div class="row">
          <span class="row-label">手机号</span>
          <span class="row-value">{{ maskPhone(profile?.phone) }}</span>
        </div>
      </div>

      <div class="card list-card">
        <button class="row danger" @click="logout">
          <span class="row-label">退出登录</span>
          <van-icon name="arrow" color="#d9b6b6" />
        </button>
      </div>

      <p class="version">MindExam 考生端 v1.0.0</p>
    </div>

    <AppTabbar active="me" />
    <ProfileSheet v-model="sheetVisible" @saved="onSaved" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { showConfirmDialog } from 'vant'
import { useAuthStore } from '../stores/auth'
import AppTabbar from '../components/AppTabbar.vue'
import ProfileSheet from '../components/ProfileSheet.vue'
import { maskPhone } from '../utils/format'

const router = useRouter()
const auth = useAuthStore()
const sheetVisible = ref(false)

const profile = computed(() => auth.profile)
const initial = computed(() => (profile.value?.name ? profile.value.name.slice(0, 1) : '?'))
const basicSummary = computed(() => {
  if (!profile.value?.complete) return '未完善'
  return `${profile.value.name} · ${profile.value.org_name || ''}`
})

function onSaved() {
  auth.loadProfile().catch(() => {})
}

async function logout() {
  await showConfirmDialog({
    title: '退出登录',
    message: '退出后需要重新使用手机号登录',
    confirmButtonText: '退出登录',
    cancelButtonText: '取消'
  })
  await auth.logout()
  router.replace('/login')
}

onMounted(() => {
  auth.loadProfile().catch(() => {})
})
</script>

<style scoped>
.me-hero {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: calc(40px + env(safe-area-inset-top)) 22px 46px;
  background: linear-gradient(150deg, #6d4aff 0%, #8b5cf6 62%, #a78bfa 100%);
  color: #fff;
  border-radius: 0 0 26px 26px;
}

.avatar {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.22);
  border: 1px solid rgba(255, 255, 255, 0.5);
  display: grid;
  place-items: center;
  font-size: 24px;
  font-weight: 650;
  flex-shrink: 0;
}

.me-info h1 {
  margin: 0;
  font-size: 21px;
}

.me-info p {
  margin: 5px 0 0;
  font-size: 12.5px;
  opacity: 0.86;
}

.content {
  padding: 16px;
}

.list-card {
  padding: 0 16px;
}

.row {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  min-height: 52px;
  padding: 0;
  border: none;
  background: transparent;
  border-bottom: 1px solid var(--border);
  font-size: 14px;
  color: var(--text);
  text-align: left;
}

.row:last-child {
  border-bottom: none;
}

.row-label {
  flex-shrink: 0;
}

.row-value {
  flex: 1;
  text-align: right;
  color: var(--muted);
  font-size: 13px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row.danger .row-label {
  color: var(--danger);
}

.version {
  margin: 26px 0 0;
  text-align: center;
  font-size: 11px;
  color: #b5b0c9;
}
</style>
