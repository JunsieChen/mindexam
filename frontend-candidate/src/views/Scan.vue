<template>
  <div class="scan-page">
    <div class="scan-nav">
      <button class="icon-btn light" @click="goBack"><van-icon name="arrow-left" /></button>
      <span>扫一扫</span>
      <span class="nav-holder"></span>
    </div>

    <div class="scan-stage">
      <div class="scan-frame">
        <video ref="video" class="scan-video" playsinline muted></video>
        <div v-if="cameraState !== 'on'" class="camera-mask">
          <van-icon :name="cameraState === 'starting' ? 'clock-o' : 'video-o'" />
          <p v-if="cameraState === 'starting'">正在开启摄像头…</p>
          <template v-else>
            <p>无法使用摄像头</p>
            <button class="retry-btn" @click="startCamera">重新授权</button>
          </template>
        </div>
        <template v-else>
          <span class="corner tl"></span>
          <span class="corner tr"></span>
          <span class="corner bl"></span>
          <span class="corner br"></span>
          <span class="scan-line"></span>
        </template>
      </div>
      <p class="stage-tip">将考场二维码放入框内，即可自动识别</p>
    </div>

    <div class="manual">
      <p class="manual-title">无法扫码？手动输入考场码</p>
      <div class="manual-row">
        <input
          v-model="manualCode"
          class="manual-input"
          placeholder="请输入考场码，如 MINDEXAM:1"
          maxlength="120"
          @keyup.enter="submitCode(manualCode)"
        />
        <button class="manual-btn" :disabled="submitting || !manualCode.trim()" @click="submitCode(manualCode)">
          确定
        </button>
      </div>
    </div>

    <p class="scan-foot">扫码即代表同意考试规则，请诚信参加考试</p>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { showToast } from 'vant'
import jsQR from 'jsqr'
import { examApi } from '../api'
import { useScanStore } from '../stores/scan'

const router = useRouter()
const scanStore = useScanStore()
const video = ref(null)
const cameraState = ref('idle')
const manualCode = ref('')
const submitting = ref(false)

let stream = null
let timer = null
let decoding = false

async function startCamera() {
  if (timer) clearInterval(timer)
  timer = null
  cameraState.value = 'starting'
  try {
    if (!navigator.mediaDevices?.getUserMedia) throw new Error('unsupported')
    stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: 'environment' } },
      audio: false
    })
    if (!video.value) return
    video.value.srcObject = stream
    await video.value.play()
    cameraState.value = 'on'
    timer = setInterval(decodeFrame, 280)
  } catch (e) {
    cameraState.value = 'error'
  }
}

function decodeFrame() {
  const el = video.value
  if (!el || decoding || !el.videoWidth || submitting.value) return
  decoding = true
  try {
    const canvas = document.createElement('canvas')
    canvas.width = el.videoWidth
    canvas.height = el.videoHeight
    const ctx = canvas.getContext('2d', { willReadFrequently: true })
    ctx.drawImage(el, 0, 0, canvas.width, canvas.height)
    const image = ctx.getImageData(0, 0, canvas.width, canvas.height)
    const code = jsQR(image.data, image.width, image.height, { inversionAttempts: 'dontInvert' })
    if (code?.data) submitCode(code.data)
  } catch (e) {
    // 单帧识别失败不打断扫描
  } finally {
    decoding = false
  }
}

function stopCamera() {
  if (timer) clearInterval(timer)
  timer = null
  if (stream) {
    stream.getTracks().forEach((t) => t.stop())
    stream = null
  }
}

async function submitCode(raw) {
  const code = String(raw || '').trim()
  if (!code || submitting.value) return
  submitting.value = true
  try {
    const result = await examApi.scan(code)
    scanStore.setResult(result)
    stopCamera()
    router.replace('/scan/result')
  } catch (e) {
    // 错误提示由请求拦截器统一处理
  } finally {
    submitting.value = false
  }
}

function goBack() {
  if (window.history.length > 1) router.back()
  else router.replace('/home')
}

onMounted(startCamera)
onBeforeUnmount(stopCamera)
</script>

<style scoped>
.scan-page {
  min-height: 100vh;
  background: #17131f;
  color: #fff;
  display: flex;
  flex-direction: column;
}

.scan-nav {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 52px;
  padding: env(safe-area-inset-top) 12px 0;
  font-size: 16px;
  font-weight: 600;
}

.icon-btn.light {
  color: #fff;
}

.nav-holder {
  width: 34px;
}

.scan-stage {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 12px 30px 0;
}

.scan-frame {
  position: relative;
  width: 100%;
  max-width: 300px;
  aspect-ratio: 1;
  border-radius: 18px;
  overflow: hidden;
  background: #241e30;
}

.scan-video {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.camera-mask {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: #c9c1e0;
  font-size: 13px;
}

.camera-mask .van-icon {
  font-size: 38px;
  opacity: 0.7;
}

.retry-btn {
  border: 1px solid rgba(255, 255, 255, 0.35);
  background: transparent;
  color: #fff;
  border-radius: 16px;
  padding: 5px 16px;
  font-size: 12px;
}

.corner {
  position: absolute;
  width: 26px;
  height: 26px;
  border: 3px solid #9f80ff;
}

.corner.tl {
  top: 14px;
  left: 14px;
  border-right: none;
  border-bottom: none;
  border-radius: 8px 0 0 0;
}

.corner.tr {
  top: 14px;
  right: 14px;
  border-left: none;
  border-bottom: none;
  border-radius: 0 8px 0 0;
}

.corner.bl {
  bottom: 14px;
  left: 14px;
  border-right: none;
  border-top: none;
  border-radius: 0 0 0 8px;
}

.corner.br {
  bottom: 14px;
  right: 14px;
  border-left: none;
  border-top: none;
  border-radius: 0 0 8px 0;
}

.scan-line {
  position: absolute;
  left: 16px;
  right: 16px;
  height: 2px;
  background: linear-gradient(90deg, transparent, #a78bfa, transparent);
  box-shadow: 0 0 12px rgba(167, 139, 250, 0.9);
  animation: scan 2s ease-in-out infinite;
}

@keyframes scan {
  0%,
  100% {
    top: 12%;
  }
  50% {
    top: 86%;
  }
}

.stage-tip {
  margin: 18px 0 0;
  font-size: 12px;
  color: #9b93b3;
}

.manual {
  padding: 18px 22px 0;
}

.manual-title {
  font-size: 12px;
  color: #8f87a8;
  margin: 0 0 9px;
  text-align: center;
}

.manual-row {
  display: flex;
  gap: 8px;
}

.manual-input {
  flex: 1;
  height: 42px;
  border-radius: 11px;
  border: 1px solid #38304a;
  background: #221d2e;
  color: #fff;
  padding: 0 12px;
  font-size: 13px;
  outline: none;
}

.manual-input::placeholder {
  color: #6f6788;
}

.manual-btn {
  width: 74px;
  border: none;
  border-radius: 11px;
  background: var(--brand);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
}

.manual-btn:disabled {
  background: #3a3350;
  color: #7d7594;
}

.scan-foot {
  margin: 20px 0 calc(22px + env(safe-area-inset-bottom));
  text-align: center;
  font-size: 10.5px;
  color: #6d6586;
}
</style>
