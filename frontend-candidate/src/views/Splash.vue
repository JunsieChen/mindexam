<template>
  <div class="splash">
    <div class="brand">
      <div class="logo">M</div>
      <h1>MindExam</h1>
      <p>考试平台 · 考生端</p>
    </div>
    <div class="loader">
      <span></span><span></span><span></span>
    </div>
    <div class="version">MindExam 考生端 v1.0.0</div>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()

onMounted(() => {
  setTimeout(() => {
    router.replace(auth.token ? '/home' : '/login')
  }, 1500)
})
</script>

<style scoped>
.splash {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: linear-gradient(160deg, #6d4aff 0%, #8b5cf6 48%, #a78bfa 100%);
  color: #fff;
  position: relative;
}

.brand {
  text-align: center;
}

.logo {
  width: 76px;
  height: 76px;
  margin: 0 auto 18px;
  border-radius: 24px;
  background: rgba(255, 255, 255, 0.16);
  border: 1px solid rgba(255, 255, 255, 0.4);
  display: grid;
  place-items: center;
  font-size: 38px;
  font-weight: 700;
  backdrop-filter: blur(6px);
}

h1 {
  margin: 0;
  font-size: 28px;
  letter-spacing: 1px;
}

p {
  margin: 8px 0 0;
  font-size: 13px;
  opacity: 0.86;
  letter-spacing: 2px;
}

.loader {
  display: flex;
  gap: 7px;
  margin-top: 44px;
}

.loader span {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.9);
  animation: bounce 0.9s infinite ease-in-out;
}

.loader span:nth-child(2) {
  animation-delay: 0.15s;
}

.loader span:nth-child(3) {
  animation-delay: 0.3s;
}

.version {
  position: absolute;
  bottom: calc(28px + env(safe-area-inset-bottom));
  font-size: 11px;
  opacity: 0.7;
}

@keyframes bounce {
  0%,
  80%,
  100% {
    transform: scale(0.6);
    opacity: 0.5;
  }
  40% {
    transform: scale(1);
    opacity: 1;
  }
}
</style>
