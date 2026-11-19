<template>
  <div class="login-page">
    <div class="hero">
      <div class="hero-logo">M</div>
      <h1>MindExam</h1>
      <p>考试平台 · 考生端</p>
    </div>

    <div class="panel">
      <h2>手机号登录</h2>
      <p class="muted sub">使用报名手机号登录，验证码 5 分钟内有效</p>

      <div class="field">
        <div class="field-label">手机号 <span class="req">*</span></div>
        <div class="phone-row" :class="{ error: errors.phone }">
          <span class="prefix">+86</span>
          <input
            v-model="phone"
            class="phone-input"
            type="tel"
            inputmode="numeric"
            maxlength="11"
            placeholder="请输入11位手机号"
            @input="onPhoneInput"
          />
        </div>
      </div>

      <div class="field">
        <div class="field-label">验证码 <span class="req">*</span></div>
        <div class="code-row" :class="{ error: errors.code }">
          <input
            v-model="code"
            class="code-input"
            type="tel"
            inputmode="numeric"
            maxlength="6"
            placeholder="请输入6位验证码"
            @input="onCodeInput"
          />
          <button class="code-btn" :disabled="counting > 0 || sending" @click="sendCode">
            {{ counting > 0 ? `${counting}s 后重发` : sending ? '发送中…' : '获取验证码' }}
          </button>
        </div>
      </div>

      <p v-if="errorText" class="error-text">{{ errorText }}</p>

      <button class="btn login-btn" :disabled="loading" @click="submit">
        {{ loading ? '登录中…' : '登录' }}
      </button>

      <p class="agreement">登录即表示同意平台考试规则，请诚信参加考试</p>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { showDialog, showToast } from 'vant'
import { authApi } from '../api'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()

const phone = ref('')
const code = ref('')
const counting = ref(0)
const sending = ref(false)
const loading = ref(false)
const errors = reactive({ phone: '', code: '' })
const errorText = ref('')
let timer = null

const invalidPhone = computed(() => !/^1[3-9]\d{9}$/.test(phone.value))

function onPhoneInput(e) {
  phone.value = e.target.value.replace(/\D/g, '').slice(0, 11)
  errors.phone = ''
  errorText.value = ''
}

function onCodeInput(e) {
  code.value = e.target.value.replace(/\D/g, '').slice(0, 6)
  errors.code = ''
  errorText.value = ''
}

function startCountdown(seconds) {
  counting.value = seconds
  clearInterval(timer)
  timer = setInterval(() => {
    counting.value -= 1
    if (counting.value <= 0) clearInterval(timer)
  }, 1000)
}

async function sendCode() {
  errors.phone = ''
  errorText.value = ''
  if (invalidPhone.value) {
    errors.phone = 'phone'
    errorText.value = '请输入正确的 11 位手机号'
    return
  }
  sending.value = true
  try {
    const res = await authApi.sendCode(phone.value)
    startCountdown(60)
    showToast({
      message: res.demo_code ? `验证码已发送，演示验证码 ${res.demo_code}` : '验证码已发送',
      position: 'middle',
      duration: 2600
    })
  } finally {
    sending.value = false
  }
}

async function submit() {
  errors.phone = ''
  errors.code = ''
  errorText.value = ''
  if (invalidPhone.value) {
    errors.phone = 'phone'
    errorText.value = '请输入正确的 11 位手机号'
    return
  }
  if (code.value.length !== 6) {
    errors.code = 'code'
    errorText.value = '请输入 6 位数字验证码'
    return
  }
  loading.value = true
  try {
    await auth.login({ phone: phone.value, code: code.value })
    if (!localStorage.getItem('cand_guide_seen')) {
      localStorage.setItem('cand_guide_seen', '1')
      await showDialog({
        title: '欢迎使用 MindExam 考生端',
        message:
          '三步完成一场考试：\n① 查看考试安排：首页查看未开始 / 进行中 / 已结束考试及考试须知\n② 扫码入场：开考前点击右上角「扫码」扫描考场码，核验通过后进入考试\n③ 答题与查分：交卷后按公布方式查看成绩与答题详情',
        messageAlign: 'left',
        confirmButtonText: '开始使用'
      })
    }
    router.replace('/home')
  } finally {
    loading.value = false
  }
}

onBeforeUnmount(() => clearInterval(timer))
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  background: linear-gradient(160deg, #6d4aff 0%, #8b5cf6 52%, #b49bfa 100%);
  padding-bottom: 40px;
}

.hero {
  padding: calc(56px + env(safe-area-inset-top)) 28px 42px;
  color: #fff;
}

.hero-logo {
  width: 54px;
  height: 54px;
  border-radius: 17px;
  background: rgba(255, 255, 255, 0.18);
  border: 1px solid rgba(255, 255, 255, 0.45);
  display: grid;
  place-items: center;
  font-size: 27px;
  font-weight: 700;
  margin-bottom: 16px;
}

.hero h1 {
  margin: 0;
  font-size: 25px;
  letter-spacing: 1px;
}

.hero p {
  margin: 6px 0 0;
  font-size: 12px;
  opacity: 0.85;
  letter-spacing: 1.5px;
}

.panel {
  margin: 0 16px;
  background: #fff;
  border-radius: 22px;
  padding: 26px 20px 22px;
  box-shadow: 0 18px 40px rgba(52, 30, 120, 0.18);
}

.panel h2 {
  margin: 0;
  font-size: 20px;
}

.sub {
  margin: 6px 0 22px;
  font-size: 12.5px;
}

.phone-row,
.code-row {
  display: flex;
  align-items: center;
  height: 50px;
  border-radius: 13px;
  border: 1px solid var(--border);
  background: #fbfaff;
  padding: 0 12px;
  gap: 10px;
}

.phone-row:focus-within,
.code-row:focus-within {
  border-color: var(--brand);
  background: #fff;
}

.phone-row.error,
.code-row.error {
  border-color: var(--danger);
  animation: shake 0.3s;
}

.prefix {
  color: var(--muted);
  font-size: 14px;
  padding-right: 10px;
  border-right: 1px solid var(--border);
}

.phone-input,
.code-input {
  flex: 1;
  border: none;
  outline: none;
  background: transparent;
  font-size: 15px;
  color: var(--text);
  letter-spacing: 0.5px;
  min-width: 0;
}

.code-btn {
  border: none;
  background: transparent;
  color: var(--brand);
  font-size: 12.5px;
  font-weight: 600;
  white-space: nowrap;
  padding-left: 10px;
  border-left: 1px solid var(--border);
}

.code-btn:disabled {
  color: #b3aec6;
}

.login-btn {
  margin-top: 8px;
}

.agreement {
  margin: 14px 0 0;
  text-align: center;
  font-size: 11px;
  color: #b0abc4;
}

@keyframes shake {
  0%,
  100% {
    transform: translateX(0);
  }
  25% {
    transform: translateX(-5px);
  }
  75% {
    transform: translateX(5px);
  }
}
</style>
