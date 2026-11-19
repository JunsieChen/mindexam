<template>
  <div class="page with-footer">
    <div class="navbar">
      <button class="icon-btn" @click="goBack"><van-icon name="arrow-left" /></button>
      <div class="nav-title">补充个人信息</div>
    </div>

    <div class="page-body">
      <div class="notice">
        <van-icon name="info-o" />
        <span>请补充以下个人信息并提交，监考老师将在管理端核实后为您授权入场。</span>
      </div>

      <div v-if="examName" class="exam-line">
        <span class="muted small">考试</span>
        <span class="strong">{{ examName }}</span>
      </div>

      <div class="card">
        <div class="field">
          <div class="field-label">姓名 <span class="req">*</span></div>
          <input
            v-model="form.name"
            class="input"
            :class="{ shake: !!errors.name }"
            maxlength="20"
            placeholder="请输入姓名"
          />
          <div v-if="errors.name" class="error-text">{{ errors.name }}</div>
        </div>

        <div class="field">
          <div class="field-label">所属机构 <span class="req">*</span></div>
          <div
            class="select-like"
            :class="{ placeholder: !form.org_id, shake: !!errors.org }"
            @click="orgPopup = true"
          >
            <span>{{ selectedOrgName || '请选择所属机构' }}</span>
            <van-icon name="arrow" color="#b3aec6" />
          </div>
          <div v-if="errors.org" class="error-text">{{ errors.org }}</div>
        </div>

        <div class="field" style="margin-bottom: 0">
          <div class="field-label">手机号</div>
          <div class="select-like disabled">{{ auth.profile?.masked_phone || auth.profile?.phone }}</div>
          <div class="form-tip">手机号为考生端登录账号，自动带入</div>
        </div>
      </div>
    </div>

    <div class="footer-bar">
      <button class="btn" :disabled="saving" @click="submit">
        {{ saving ? '提交中…' : '提交' }}
      </button>
    </div>

    <van-popup v-model:show="orgPopup" position="bottom" round teleport="body">
      <van-picker
        title="选择所属机构"
        :columns="orgColumns"
        @cancel="orgPopup = false"
        @confirm="onOrgConfirm"
      />
    </van-popup>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showToast } from 'vant'
import { examApi, profileApi } from '../api'
import { useAuthStore } from '../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const examId = Number(route.params.id)
const examName = ref('')
const orgs = ref([])
const orgPopup = ref(false)
const saving = ref(false)
const form = reactive({ name: '', org_id: null })
const errors = reactive({ name: '', org: '' })

const orgColumns = computed(() =>
  orgs.value.filter((o) => o.status === 'enabled').map((o) => ({ text: o.name, value: o.id }))
)
const selectedOrgName = computed(() => orgs.value.find((o) => o.id === form.org_id)?.name || '')

function onOrgConfirm({ selectedOptions }) {
  form.org_id = selectedOptions[0]?.value || null
  errors.org = ''
  orgPopup.value = false
}

function goBack() {
  router.replace(`/scan`)
}

async function submit() {
  errors.name = ''
  errors.org = ''
  const name = form.name.trim()
  if (!name) {
    errors.name = '请输入姓名'
    return
  }
  if (name.length > 20) {
    errors.name = '姓名不能超过20个字符'
    return
  }
  if (!form.org_id) {
    errors.org = '请选择所属机构'
    return
  }
  saving.value = true
  try {
    const res = await examApi.supplement(examId, { name, org_id: form.org_id })
    await auth.loadProfile().catch(() => {})
    if (res.state === 'verified') {
      showToast(res.message || '信息已完善，可以进入考试')
      router.replace(`/exam/${examId}`)
      return
    }
    showToast('信息已提交，请等待监考老师核实')
    router.replace({ path: '/home', query: { focus: examId } })
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  if (!auth.profile?.complete) {
    form.name = ''
    form.org_id = null
  } else {
    form.name = auth.profile.name
    form.org_id = auth.profile.org_id
  }
  try {
    const [exam, orgList] = await Promise.all([examApi.detail(examId), profileApi.orgs()])
    examName.value = exam.name
    orgs.value = orgList
  } catch (e) {
    // 请求异常由拦截器提示
  }
})
</script>

<style scoped>
.notice {
  display: flex;
  gap: 8px;
  background: var(--brand-soft);
  color: #5b45c9;
  border-radius: 12px;
  padding: 12px 14px;
  font-size: 12.5px;
  line-height: 1.7;
}

.notice .van-icon {
  font-size: 16px;
  margin-top: 1px;
  flex-shrink: 0;
}

.exam-line {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 14px 2px 12px;
  font-size: 13.5px;
}

.select-like.disabled {
  background: #f4f2fa;
  color: var(--muted);
}
</style>
