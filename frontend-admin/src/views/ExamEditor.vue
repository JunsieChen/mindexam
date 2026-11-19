<template>
  <div class="page">
    <div class="page-head">
      <div>
        <div class="back" @click="router.push('/exams')"><el-icon><ArrowLeft /></el-icon> 返回考试列表</div>
        <h2>{{ isEdit ? '编辑考试' : '新建考试' }}</h2>
        <p>配置考试时间、名单范围和入场规则，发布后考生可扫码入场。</p>
      </div>
      <div class="toolbar-right">
        <el-button @click="router.push('/exams')">取消</el-button>
        <el-button :loading="saving" @click="save(false)">保存</el-button>
        <el-button type="primary" :loading="saving" @click="save(true)">保存并发布</el-button>
      </div>
    </div>

    <div class="layout">
      <div class="left">
        <div class="panel">
          <div class="section-title">基本信息</div>
          <div class="form-grid">
            <el-form-item label="考试名称" required>
              <el-input v-model="form.name" maxlength="30" show-word-limit placeholder="请输入考试名称" />
            </el-form-item>
            <el-form-item label="关联试卷" required>
              <el-select v-model="form.paper_id" placeholder="请选择已启用试卷" style="width: 100%">
                <el-option v-for="p in papers" :key="p.id" :label="`${p.name}（${p.question_count}题 / ${p.total_score}分）`" :value="p.id" />
              </el-select>
            </el-form-item>
          </div>
          <div class="form-grid">
            <el-form-item label="考试开始时间" required>
              <el-date-picker
                v-model="form.start_time"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                format="YYYY-MM-DD HH:mm"
                placeholder="选择开始时间"
                style="width: 100%"
              />
            </el-form-item>
            <el-form-item label="考试结束时间" required>
              <el-date-picker
                v-model="form.end_time"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                format="YYYY-MM-DD HH:mm"
                placeholder="选择结束时间"
                style="width: 100%"
              />
            </el-form-item>
          </div>
          <el-form-item label="考试说明">
            <el-input v-model="form.description" type="textarea" :rows="2" maxlength="200" show-word-limit placeholder="展示在考生端考试详情页" />
          </el-form-item>
        </div>

        <div class="panel">
          <div class="section-title">参考名单</div>
          <el-form-item label="名单范围">
            <el-radio-group v-model="form.org_scope_all">
              <el-radio :value="true">全部机构</el-radio>
              <el-radio :value="false">指定机构</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item v-if="!form.org_scope_all" label="适用机构" required>
            <el-select v-model="form.org_ids" multiple collapse-tags placeholder="请选择机构" style="width: 100%">
              <el-option v-for="o in orgs" :key="o.id" :label="o.name" :value="o.id" />
            </el-select>
          </el-form-item>
          <div class="scope-summary">
            当前名单范围预计 <strong>{{ scopeCount }}</strong> 人
            <span class="muted">（按机构下已建档学生统计）</span>
          </div>
        </div>

        <div class="panel">
          <div class="section-title">入场规则</div>
          <el-form-item label="入场方式">
            <div class="radio-cards">
              <div class="radio-card" :class="{ active: form.entry_type === 'roster' }" @click="form.entry_type = 'roster'">
                <strong>仅名单内考生</strong>
                <span>扫码后仅在名单内匹配，名单外需提交申请并由平台核实</span>
              </div>
              <div class="radio-card" :class="{ active: form.entry_type === 'open' }" @click="form.entry_type = 'open'">
                <strong>扫码开放入场</strong>
                <span>未在名单内也可入场，入场前需引导完善基本信息</span>
              </div>
            </div>
          </el-form-item>
          <div class="form-grid">
            <el-form-item label="允许入场时限">
              <el-select v-model="form.late_minutes" style="width: 100%">
                <el-option label="开考后 15 分钟内" :value="15" />
                <el-option label="开考后 30 分钟内" :value="30" />
                <el-option label="开考后 60 分钟内" :value="60" />
                <el-option label="整个考试期间" :value="9999" />
              </el-select>
            </el-form-item>
            <el-form-item label="成绩发布">
              <el-select v-model="form.score_publish" style="width: 100%">
                <el-option label="考试结束后发布" value="after_end" />
                <el-option label="交卷后立即显示" value="immediate" />
              </el-select>
            </el-form-item>
          </div>
        </div>

        <div class="panel">
          <div class="section-title">考试规则</div>
          <div class="switch-row">
            <div>
              <strong>防切屏监控</strong>
              <p>记录考生切屏次数，超过阈值按规则处理</p>
            </div>
            <el-switch v-model="form.anti_switch" />
          </div>
          <template v-if="form.anti_switch">
            <div class="form-grid">
              <el-form-item label="允许切屏次数">
                <el-input-number v-model="form.switch_threshold" :min="1" :max="20" style="width: 100%" />
              </el-form-item>
              <el-form-item label="超限处理">
                <el-select v-model="form.switch_rule" style="width: 100%">
                  <el-option label="自动交卷" value="auto_submit" />
                  <el-option label="仅警告提醒" value="warn" />
                </el-select>
              </el-form-item>
            </div>
          </template>
          <div class="switch-grid">
            <div class="switch-row compact">
              <div><strong>题目乱序</strong><p>每位考生题目顺序随机</p></div>
              <el-switch v-model="form.random_question" />
            </div>
            <div class="switch-row compact">
              <div><strong>选项乱序</strong><p>每位考生选项顺序随机</p></div>
              <el-switch v-model="form.random_option" />
            </div>
            <div class="switch-row compact">
              <div><strong>时间到自动交卷</strong><p>倒计时结束后自动交卷</p></div>
              <el-switch v-model="form.auto_submit" />
            </div>
            <div class="switch-row compact">
              <div><strong>允许提前交卷</strong><p>考生答完后可主动交卷</p></div>
              <el-switch v-model="form.allow_early_submit" />
            </div>
          </div>
        </div>
      </div>

      <div class="right">
        <div class="panel">
          <div class="section-title">考试摘要</div>
          <div class="sum-row"><span>考试名称</span><strong>{{ form.name || '-' }}</strong></div>
          <div class="sum-row"><span>关联试卷</span><strong>{{ selectedPaper?.name || '-' }}</strong></div>
          <div class="sum-row"><span>试卷题量</span><strong>{{ selectedPaper?.question_count ?? '-' }} 题</strong></div>
          <div class="sum-row"><span>试卷总分</span><strong>{{ selectedPaper?.total_score ?? '-' }} 分</strong></div>
          <div class="sum-row"><span>考试时长</span><strong>{{ durationText }}</strong></div>
          <div class="sum-row"><span>状态</span><strong>{{ statusText }}</strong></div>
          <div class="sum-tip">
            <template v-if="form.published">考试已发布，修改时间或规则后将立即生效，请谨慎操作。</template>
            <template v-else>保存后考试处于草稿状态，需发布后考生才可见。</template>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { examApi, orgApi, paperApi } from '../api'

const route = useRoute()
const router = useRouter()
const isEdit = computed(() => !!route.params.id)
const saving = ref(false)
const papers = ref([])
const orgs = ref([])
const form = reactive({
  name: '',
  paper_id: null,
  start_time: '',
  end_time: '',
  org_scope_all: true,
  org_ids: [],
  entry_type: 'roster',
  late_minutes: 15,
  score_publish: 'after_end',
  anti_switch: false,
  switch_threshold: 3,
  switch_rule: 'warn',
  random_question: false,
  random_option: false,
  auto_submit: true,
  allow_early_submit: true,
  description: '',
  published: false
})

const selectedPaper = computed(() => papers.value.find((p) => p.id === form.paper_id))
const scopeCount = computed(() => {
  if (form.org_scope_all) return orgs.value.reduce((s, o) => s + (o.student_count || 0), 0)
  return form.org_ids.reduce((s, id) => s + (orgs.value.find((o) => o.id === id)?.student_count || 0), 0)
})
const statusText = computed(() => (form.published ? '已发布' : '草稿'))
const durationText = computed(() => {
  if (!form.start_time || !form.end_time) return '-'
  const diff = (new Date(form.end_time.replace(/-/g, '/')) - new Date(form.start_time.replace(/-/g, '/'))) / 60000
  if (!Number.isFinite(diff) || diff <= 0) return '-'
  return `${Math.round(diff)} 分钟`
})

async function save(publishAfter) {
  if (!form.name.trim()) return ElMessage.warning('请输入考试名称')
  if (!form.paper_id) return ElMessage.warning('请选择关联试卷')
  if (!form.start_time || !form.end_time) return ElMessage.warning('请选择考试时间')
  if (!form.org_scope_all && !form.org_ids.length) return ElMessage.warning('请选择适用机构')
  saving.value = true
  try {
    const payload = { ...form, name: form.name.trim() }
    delete payload.published
    if (isEdit.value) {
      await examApi.update(route.params.id, payload)
      if (publishAfter && !form.published) await examApi.publish(route.params.id)
    } else {
      const data = await examApi.create(payload)
      if (publishAfter) await examApi.publish(data.id)
    }
    ElMessage.success(publishAfter ? '考试已保存并发布' : '保存成功')
    router.push('/exams')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  const [paperData, orgData] = await Promise.all([
    paperApi.list({ status: 'enabled', page: 1, page_size: 100 }),
    orgApi.list({ status: 'enabled', page: 1, page_size: 100 })
  ])
  papers.value = paperData.items
  orgs.value = orgData.items
  if (isEdit.value) {
    const data = await examApi.detail(route.params.id)
    Object.assign(form, {
      name: data.name,
      paper_id: data.paper_id,
      start_time: data.start_time,
      end_time: data.end_time,
      org_scope_all: data.org_scope_all,
      org_ids: data.org_ids || [],
      entry_type: data.entry_type,
      late_minutes: data.late_minutes,
      score_publish: data.score_publish,
      anti_switch: data.anti_switch,
      switch_threshold: data.switch_threshold,
      switch_rule: data.switch_rule,
      random_question: data.random_question,
      random_option: data.random_option,
      auto_submit: data.auto_submit,
      allow_early_submit: data.allow_early_submit,
      description: data.description,
      published: data.published
    })
  }
})
</script>

<style scoped>
.back {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12.5px;
  color: var(--muted);
  cursor: pointer;
  margin-bottom: 8px;
}

.layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 16px;
  align-items: start;
}

.left {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.right {
  position: sticky;
  top: 76px;
}

.scope-summary {
  font-size: 12.5px;
  color: #6f6a86;
  background: #faf9ff;
  border-radius: 10px;
  padding: 12px 14px;
}

.scope-summary strong {
  color: var(--brand);
  font-size: 16px;
  margin: 0 2px;
}

.radio-cards {
  display: flex;
  gap: 12px;
}

.radio-card {
  flex: 1;
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 14px 16px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 6px;
  transition: all 0.18s;
}

.radio-card strong {
  font-size: 13.5px;
}

.radio-card span {
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.7;
}

.radio-card.active {
  border-color: var(--brand);
  background: #f8f5ff;
  box-shadow: 0 0 0 2px rgba(109, 74, 255, 0.08);
}

.radio-card.active strong {
  color: var(--brand);
}

.switch-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 0;
  border-bottom: 1px dashed #f2eefb;
}

.switch-row strong {
  font-size: 13.5px;
}

.switch-row p {
  margin: 3px 0 0;
  font-size: 11.5px;
  color: var(--muted);
}

.switch-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 20px;
  margin-top: 6px;
}

.switch-row.compact {
  padding: 12px 0;
}

.sum-row {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
  padding: 9px 0;
  border-bottom: 1px dashed #f2eefb;
  color: #6f6a86;
}

.sum-row strong {
  color: var(--text);
  max-width: 175px;
  text-align: right;
}

.sum-tip {
  margin-top: 12px;
  font-size: 11.5px;
  color: var(--muted);
  line-height: 1.8;
  background: #faf9ff;
  border-radius: 8px;
  padding: 10px 12px;
}

:deep(.el-form-item) {
  display: block;
  margin-bottom: 16px;
}

:deep(.el-form-item__label) {
  display: block;
  text-align: left;
  font-size: 12.5px;
  color: #6f6a86;
  padding: 0 0 6px;
  line-height: 1.4;
}
</style>
