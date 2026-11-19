<template>
  <div class="page">
    <div class="page-head">
      <div>
        <h2>数据看板</h2>
        <p>平台运行概况与考务数据总览，数据实时统计。</p>
      </div>
      <div class="head-right">
        <span class="muted" v-if="data">数据更新于 {{ data.generated_at }}</span>
        <el-button :icon="'Refresh'" @click="load">刷新</el-button>
      </div>
    </div>

    <div v-if="pending > 0" class="pending-banner" @click="router.push('/exams?tab=pending')">
      <span class="bell">!</span>
      <div>
        <strong>{{ pending }} 条入场申请待核实</strong>
        <p>名单外考生提交了入场申请，请及时处理，避免影响考生入场。</p>
      </div>
      <el-icon><ArrowRight /></el-icon>
    </div>

    <div class="stat-grid">
      <div class="stat-card" @click="router.push('/exams')">
        <div class="stat-top"><span>进行中考试</span><span class="stat-icon purple"><el-icon><Calendar /></el-icon></span></div>
        <div class="stat-num">{{ cards.exams?.ongoing ?? 0 }}</div>
        <div class="stat-sub">
          <span>未开始 {{ cards.exams?.not_started ?? 0 }}</span>
          <span>已结束 {{ cards.exams?.ended ?? 0 }}</span>
        </div>
      </div>
      <div class="stat-card" @click="router.push('/questions')">
        <div class="stat-top"><span>题库总量</span><span class="stat-icon blue"><el-icon><EditPen /></el-icon></span></div>
        <div class="stat-num">{{ cards.questions?.total ?? 0 }}</div>
        <div class="stat-sub">
          <span class="text-success">启用 {{ cards.questions?.enabled ?? 0 }}</span>
          <span class="text-danger">停用 {{ cards.questions?.disabled ?? 0 }}</span>
        </div>
      </div>
      <div class="stat-card" @click="router.push('/papers')">
        <div class="stat-top"><span>试卷总数</span><span class="stat-icon violet"><el-icon><Document /></el-icon></span></div>
        <div class="stat-num">{{ cards.papers?.total ?? 0 }}</div>
        <div class="stat-sub">
          <span>已启用 {{ cards.papers?.enabled ?? 0 }}</span>
          <span>被引用 {{ cards.papers?.ref ?? 0 }}</span>
        </div>
      </div>
      <div class="stat-card" @click="router.push('/syllabus')">
        <div class="stat-top"><span>考核大纲</span><span class="stat-icon green"><el-icon><Files /></el-icon></span></div>
        <div class="stat-num">{{ cards.syllabi?.total ?? 0 }}</div>
        <div class="stat-sub">
          <span>已发布 {{ (cards.syllabi?.enabled ?? 0) + (cards.syllabi?.disabled ?? 0) }}</span>
          <span>草稿 {{ cards.syllabi?.draft ?? 0 }}</span>
        </div>
      </div>
      <div class="stat-card" @click="router.push('/students')">
        <div class="stat-top"><span>学生总数</span><span class="stat-icon orange"><el-icon><User /></el-icon></span></div>
        <div class="stat-num">{{ cards.students?.total ?? 0 }}</div>
        <div class="stat-sub"><span>覆盖 {{ cards.students?.org_count ?? 0 }} 个机构</span></div>
      </div>
    </div>

    <div class="chart-row">
      <div class="panel">
        <div class="section-title">题库题型分布</div>
        <div class="donut-wrap">
          <div class="donut" :style="{ background: donutBg }">
            <div class="donut-hole">
              <strong>{{ cards.questions?.enabled ?? 0 }}</strong>
              <span>启用题目</span>
            </div>
          </div>
          <div class="legend">
            <div v-for="(t, i) in data?.type_distribution || []" :key="t.type" class="legend-item">
              <span class="legend-dot" :style="{ background: colors[i] }"></span>
              <div class="legend-text">
                <span>{{ t.label }}</span>
                <em>启用 {{ t.enabled }} · 停用 {{ t.disabled }}</em>
              </div>
              <strong>{{ t.count }}</strong>
            </div>
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="section-title">机构学生分布</div>
        <div v-if="data?.org_distribution?.length" class="bars">
          <div v-for="(o, i) in data.org_distribution.slice(0, 6)" :key="o.name" class="bar-row">
            <span class="bar-name" :title="o.name">{{ o.name }}</span>
            <div class="bar-track">
              <div class="bar-fill" :style="{ width: Math.max(o.percent, 3) + '%', background: barColors[i % barColors.length] }"></div>
            </div>
            <span class="bar-value">{{ o.count }}</span>
          </div>
        </div>
        <div v-else class="empty-block">暂无机构数据</div>
      </div>
    </div>

    <div class="chart-row">
      <div class="panel">
        <div class="section-title">大纲题库储备</div>
        <el-table :data="data?.syllabus_reserve || []" size="small">
          <el-table-column prop="name" label="大纲名称" min-width="160" />
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="row.status === 'enabled' ? 'success' : 'info'" effect="plain" size="small">
                {{ row.status === 'enabled' ? '启用' : '停用' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="count" label="关联题目" width="100" />
          <el-table-column label="分类覆盖率" min-width="180">
            <template #default="{ row }">
              <div class="cover">
                <div class="cover-track"><div class="cover-fill" :style="{ width: row.coverage + '%' }"></div></div>
                <span>{{ row.coverage }}%</span>
              </div>
            </template>
          </el-table-column>
        </el-table>
        <div v-if="!data?.syllabus_reserve?.length" class="empty-block">暂无已发布的大纲</div>
      </div>

      <div class="panel quick">
        <div class="section-title">快捷操作</div>
        <div class="quick-grid">
          <button @click="router.push('/syllabus')"><el-icon><Files /></el-icon><span>新建大纲</span></button>
          <button @click="router.push('/questions/new')"><el-icon><EditPen /></el-icon><span>新增题目</span></button>
          <button @click="router.push('/papers/new')"><el-icon><Document /></el-icon><span>组卷</span></button>
          <button @click="router.push('/exams/new')"><el-icon><Calendar /></el-icon><span>安排考试</span></button>
        </div>
        <div class="quick-tip">
          考试发布后，考生可扫码入场。名单外考生提交的入场申请需要在本平台核实后方可入场。
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { dashboardApi } from '../api'

const router = useRouter()
const data = ref(null)
const colors = ['#6d4aff', '#a78bfa', '#ddd2ff']
const barColors = ['#6d4aff', '#8b5cf6', '#a78bfa', '#c4b5fd', '#e0d7ff']

const cards = computed(() => data.value?.cards || {})
const pending = computed(() => data.value?.pending_applications || 0)

const donutBg = computed(() => {
  const list = (data.value?.type_distribution || []).filter((t) => t.enabled > 0)
  const total = list.reduce((s, t) => s + t.enabled, 0)
  if (!total) return '#f0edf8'
  let cursor = 0
  const parts = list.map((t, i) => {
    const start = (cursor / total) * 360
    cursor += t.enabled
    const end = (cursor / total) * 360
    return `${colors[i % colors.length]} ${start}deg ${end}deg`
  })
  return `conic-gradient(${parts.join(',')})`
})

async function load() {
  data.value = await dashboardApi.get()
}

onMounted(load)
</script>

<style scoped>
.head-right {
  display: flex;
  align-items: center;
  gap: 14px;
  font-size: 12px;
}

.pending-banner {
  display: flex;
  align-items: center;
  gap: 14px;
  background: linear-gradient(100deg, #fff8e6, #fffdf7);
  border: 1px solid #f6e4b8;
  border-radius: var(--radius);
  padding: 14px 20px;
  margin-bottom: 18px;
  cursor: pointer;
}

.pending-banner .bell {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: #f59e0b;
  color: #fff;
  display: grid;
  place-items: center;
  font-weight: 700;
}

.pending-banner strong {
  font-size: 14px;
  color: #8a5b00;
}

.pending-banner p {
  margin: 3px 0 0;
  font-size: 12px;
  color: #a88647;
}

.pending-banner > .el-icon {
  margin-left: auto;
  color: #c79c48;
}

.stat-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 14px;
  margin-bottom: 16px;
}

.stat-card {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 16px 18px;
  cursor: pointer;
  transition: all 0.2s;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 10px 24px rgba(88, 63, 180, 0.08);
  border-color: #ded4ff;
}

.stat-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12.5px;
  color: #77718d;
}

.stat-icon {
  width: 30px;
  height: 30px;
  border-radius: 9px;
  display: grid;
  place-items: center;
  font-size: 15px;
}

.stat-icon.purple {
  background: #f1edff;
  color: #6d4aff;
}
.stat-icon.blue {
  background: #e8f0ff;
  color: #3b82f6;
}
.stat-icon.violet {
  background: #f5eaff;
  color: #a855f7;
}
.stat-icon.green {
  background: #e8f8ef;
  color: #16a34a;
}
.stat-icon.orange {
  background: #fff3e6;
  color: #f59e0b;
}

.stat-num {
  font-size: 30px;
  font-weight: 650;
  margin: 10px 0 8px;
  letter-spacing: 0.5px;
}

.stat-sub {
  display: flex;
  gap: 12px;
  font-size: 11.5px;
  color: var(--muted);
}

.chart-row {
  display: grid;
  grid-template-columns: 1.15fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}

.donut-wrap {
  display: flex;
  align-items: center;
  gap: 36px;
  padding: 10px 6px 4px;
}

.donut {
  width: 168px;
  height: 168px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  position: relative;
  flex-shrink: 0;
}

.donut-hole {
  width: 118px;
  height: 118px;
  border-radius: 50%;
  background: #fff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
}

.donut-hole strong {
  font-size: 26px;
}

.donut-hole span {
  font-size: 11px;
  color: var(--muted);
}

.legend {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 10px;
}

.legend-dot {
  width: 9px;
  height: 9px;
  border-radius: 3px;
}

.legend-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
}

.legend-text span {
  font-size: 13px;
}

.legend-text em {
  font-style: normal;
  font-size: 11px;
  color: var(--muted);
}

.legend-item strong {
  font-size: 15px;
}

.bars {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 8px 2px;
}

.bar-row {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 12.5px;
}

.bar-name {
  width: 76px;
  color: #5f5a75;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.bar-track {
  flex: 1;
  height: 8px;
  border-radius: 6px;
  background: #f3f0fa;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: 6px;
  transition: width 0.5s ease;
}

.bar-value {
  width: 34px;
  text-align: right;
  font-weight: 600;
}

.cover {
  display: flex;
  align-items: center;
  gap: 8px;
}

.cover-track {
  flex: 1;
  height: 6px;
  background: #f3f0fa;
  border-radius: 4px;
  overflow: hidden;
}

.cover-fill {
  height: 100%;
  background: linear-gradient(90deg, #8b5cf6, #6d4aff);
}

.cover span {
  color: var(--muted);
  font-size: 11px;
  width: 34px;
}

.quick-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.quick-grid button {
  border: 1px dashed #ddd5f5;
  background: #fbfaff;
  border-radius: 10px;
  padding: 18px 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #5f5a75;
  cursor: pointer;
  transition: all 0.2s;
}

.quick-grid button:hover {
  border-color: var(--brand);
  color: var(--brand);
  background: #f6f2ff;
}

.quick-tip {
  margin-top: 14px;
  font-size: 12px;
  color: var(--muted);
  line-height: 1.8;
  background: #faf9ff;
  border-radius: 10px;
  padding: 12px 14px;
}

@media (max-width: 1400px) {
  .stat-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}
</style>
