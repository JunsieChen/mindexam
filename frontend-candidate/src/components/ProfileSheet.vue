<template>
  <van-popup
    :show="modelValue"
    position="bottom"
    round
    :close-on-click-overlay="false"
    @update:show="(v) => emit('update:modelValue', v)"
  >
    <div class="sheet-body">
      <button class="icon-btn sheet-close" @click="close">
        <van-icon name="cross" />
      </button>
      <div class="sheet-title">编辑基本信息</div>
      <p class="sheet-sub">姓名与所属机构保存后同步至平台端（以最新保存为准）</p>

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
          @click="openOrgPicker"
        >
          <span>{{ selectedOrgName || '请选择所属机构' }}</span>
          <van-icon name="arrow" color="#b3aec6" />
        </div>
        <div v-if="errors.org" class="error-text">{{ errors.org }}</div>
      </div>

      <button class="btn" :disabled="saving" @click="save">
        {{ saving ? '保存中…' : '保存' }}
      </button>
    </div>
  </van-popup>

  <van-popup v-model:show="orgPopup" position="bottom" round teleport="body">
    <van-picker
      title="选择所属机构"
      :columns="orgColumns"
      @cancel="orgPopup = false"
      @confirm="onOrgConfirm"
    />
  </van-popup>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { showToast } from 'vant'
import { profileApi } from '../api'
import { useAuthStore } from '../stores/auth'

const props = defineProps({ modelValue: { type: Boolean, default: false } })
const emit = defineEmits(['update:modelValue', 'saved'])

const auth = useAuthStore()
const orgs = ref([])
const orgPopup = ref(false)
const saving = ref(false)
const form = reactive({ name: '', org_id: null })
const errors = reactive({ name: '', org: '' })

const orgColumns = computed(() =>
  orgs.value.filter((o) => o.status === 'enabled').map((o) => ({ text: o.name, value: o.id }))
)
const selectedOrgName = computed(() => orgs.value.find((o) => o.id === form.org_id)?.name || '')

watch(
  () => props.modelValue,
  async (open) => {
    if (!open) return
    errors.name = ''
    errors.org = ''
    form.name = auth.profile?.name || ''
    form.org_id = auth.profile?.org_id || null
    if (!orgs.value.length) {
      orgs.value = await profileApi.orgs()
    }
  }
)

function openOrgPicker() {
  if (!orgColumns.value.length) {
    showToast('暂无可选机构，请联系管理员')
    return
  }
  orgPopup.value = true
}

function onOrgConfirm({ selectedOptions }) {
  form.org_id = selectedOptions[0]?.value || null
  errors.org = ''
  orgPopup.value = false
}

function close() {
  emit('update:modelValue', false)
}

async function save() {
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
  const wasComplete = !!auth.profile?.complete
  saving.value = true
  try {
    const res = await profileApi.update({ name, org_id: form.org_id })
    auth.setProfile(res.profile)
    showToast(wasComplete ? '已保存' : '信息已提交，请等待监考老师核实')
    emit('saved', res.profile)
    close()
  } finally {
    saving.value = false
  }
}
</script>
