<template>
  <nav class="tabbar">
    <button class="tabbar-item" :class="{ active: active === 'home' }" @click="go('/home')">
      <van-icon :name="active === 'home' ? 'wap-home' : 'wap-home-o'" />
      <span>首页</span>
    </button>
    <button class="tabbar-item" :class="{ active: active === 'me' }" @click="go('/me')">
      <van-icon :name="active === 'me' ? 'user-circle' : 'user-circle-o'" />
      <span>我的</span>
    </button>
  </nav>
</template>

<script setup>
import { useRouter } from 'vue-router'

defineProps({ active: { type: String, default: 'home' } })
const router = useRouter()

function go(path) {
  router.replace(path)
}
</script>
