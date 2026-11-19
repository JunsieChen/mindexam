<template>
  <div class="login">
    <section class="visual">
      <div class="orb o1"></div>
      <div class="orb o2"></div>
      <div class="visual-inner">
        <div class="logo-row">
          <span class="logo-mark">考</span>
          <span class="logo-text">考务管理平台</span>
        </div>
        <h1>让每一场考试<br />都有据可依</h1>
        <p class="slogan">大纲 · 题库 · 组卷 · 考务 · 数据，一套系统完成全流程考核管理。</p>
        <div class="chips">
          <div class="chip"><strong>5 级</strong><span>大纲层级</span></div>
          <div class="chip"><strong>3 类</strong><span>题型支持</span></div>
          <div class="chip"><strong>全流程</strong><span>考务闭环</span></div>
        </div>
        <div class="mock-card">
          <div class="mock-head">
            <span>今日考务概况</span>
            <span class="dot"></span>
          </div>
          <div class="mock-row">
            <div><i style="height: 46%"></i><em>周一</em></div>
            <div><i style="height: 62%"></i><em>周二</em></div>
            <div><i style="height: 38%"></i><em>周三</em></div>
            <div><i style="height: 78%"></i><em>周四</em></div>
            <div class="hot"><i style="height: 96%"></i><em>周五</em></div>
            <div><i style="height: 58%"></i><em>周六</em></div>
          </div>
        </div>
      </div>
    </section>

    <section class="form-side">
      <div class="card">
        <h2>账号登录</h2>
        <p class="sub">请使用平台分配的账号登录，账号由管理员统一创建。</p>
        <el-form :model="form" @submit.prevent="submit" label-position="top">
          <el-form-item label="登录账号">
            <el-input v-model="form.username" size="large" placeholder="请输入登录账号" autocomplete="username" />
          </el-form-item>
          <el-form-item label="登录密码">
            <el-input
              v-model="form.password"
              size="large"
              type="password"
              show-password
              placeholder="请输入登录密码"
              autocomplete="current-password"
              @keyup.enter="submit"
            />
          </el-form-item>
          <el-button type="primary" size="large" class="submit" :loading="loading" @click="submit">
            登录平台
          </el-button>
        </el-form>
        <div class="demo">
          <span>演示账号</span>
          <button @click="fill('admin', '12345678')">admin / 全权限</button>
          <button @click="fill('shuju01', '12345678')">shuju01 / 运营</button>
          <button @click="fill('guest', '12345678')">guest / 已停用</button>
        </div>
      </div>
      <div class="copyright">© 2026 考务管理平台 · 建议使用 Chrome 最新版本访问</div>
    </section>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()
const loading = ref(false)
const form = reactive({ username: '', password: '' })

function fill(u, p) {
  form.username = u
  form.password = p
}

async function submit() {
  if (!form.username.trim()) return ElMessage.warning('请输入登录账号')
  if (!form.password) return ElMessage.warning('请输入登录密码')
  loading.value = true
  try {
    const user = await auth.login({ username: form.username.trim(), password: form.password })
    ElMessage.success(`欢迎回来，${user.name}`)
    const target = route.query.redirect || user.landing_path || '/dashboard'
    router.replace(target)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login {
  min-height: 100vh;
  display: flex;
  background: #fff;
}

.visual {
  width: 52%;
  background: radial-gradient(circle at 15% 20%, #7c5cff 0%, #3c2a8f 45%, #221852 100%);
  color: #fff;
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}

.orb {
  position: absolute;
  border-radius: 50%;
  filter: blur(10px);
  opacity: 0.55;
}

.o1 {
  width: 420px;
  height: 420px;
  background: radial-gradient(circle, rgba(167, 139, 250, 0.75), transparent 65%);
  top: -120px;
  right: -100px;
}

.o2 {
  width: 360px;
  height: 360px;
  background: radial-gradient(circle, rgba(96, 165, 250, 0.45), transparent 65%);
  bottom: -140px;
  left: -60px;
}

.visual-inner {
  position: relative;
  z-index: 2;
  padding: 0 72px;
  max-width: 620px;
}

.logo-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 48px;
}

.logo-mark {
  width: 42px;
  height: 42px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.16);
  border: 1px solid rgba(255, 255, 255, 0.28);
  display: grid;
  place-items: center;
  font-weight: 700;
  font-size: 20px;
}

.logo-text {
  font-size: 16px;
  letter-spacing: 1px;
}

.visual h1 {
  font-size: 42px;
  line-height: 1.3;
  margin: 0 0 18px;
  font-weight: 650;
  letter-spacing: 1px;
}

.slogan {
  color: rgba(255, 255, 255, 0.7);
  font-size: 14px;
  line-height: 1.9;
  margin: 0 0 36px;
  max-width: 420px;
}

.chips {
  display: flex;
  gap: 18px;
  margin-bottom: 42px;
}

.chip {
  background: rgba(255, 255, 255, 0.08);
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 12px;
  padding: 12px 18px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  backdrop-filter: blur(6px);
}

.chip strong {
  font-size: 20px;
  color: #e9e1ff;
}

.chip span {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.55);
}

.mock-card {
  background: rgba(255, 255, 255, 0.09);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 16px;
  padding: 16px 20px 12px;
  max-width: 420px;
  backdrop-filter: blur(8px);
}

.mock-head {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.7);
  margin-bottom: 14px;
}

.dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #5eead4;
  box-shadow: 0 0 0 4px rgba(94, 234, 212, 0.18);
}

.mock-row {
  display: flex;
  gap: 14px;
  align-items: flex-end;
  height: 96px;
}

.mock-row > div {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  height: 100%;
  justify-content: flex-end;
}

.mock-row i {
  display: block;
  width: 100%;
  border-radius: 5px 5px 2px 2px;
  background: rgba(255, 255, 255, 0.22);
}

.mock-row .hot i {
  background: linear-gradient(180deg, #c4b5fd, #8b5cf6);
  box-shadow: 0 0 18px rgba(167, 139, 250, 0.45);
}

.mock-row em {
  font-style: normal;
  font-size: 10px;
  color: rgba(255, 255, 255, 0.5);
}

.form-side {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
  background: #fdfcff;
}

.card {
  width: 100%;
  max-width: 380px;
}

.card h2 {
  font-size: 26px;
  margin: 0 0 8px;
}

.sub {
  color: var(--muted);
  font-size: 13px;
  margin: 0 0 30px;
  line-height: 1.7;
}

.submit {
  width: 100%;
  height: 44px;
  margin-top: 6px;
  font-size: 15px;
  background: linear-gradient(135deg, #7c5cff, #6d4aff);
  border: none;
  box-shadow: 0 8px 18px rgba(109, 74, 255, 0.28);
}

.demo {
  margin-top: 24px;
  border-top: 1px dashed var(--border);
  padding-top: 16px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.demo span {
  font-size: 12px;
  color: var(--muted);
}

.demo button {
  border: 1px solid var(--border);
  background: #fff;
  color: #6f6a86;
  font-size: 11px;
  border-radius: 6px;
  padding: 5px 8px;
  cursor: pointer;
}

.demo button:hover {
  border-color: #d6cbff;
  color: var(--brand);
  background: #faf8ff;
}

.copyright {
  margin-top: 48px;
  font-size: 11px;
  color: #b6b1c6;
}

@media (max-width: 900px) {
  .visual {
    display: none;
  }
}
</style>
