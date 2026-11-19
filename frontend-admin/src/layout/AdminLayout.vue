<template>
  <div class="shell">
    <aside class="sidebar">
      <div class="brand">
        <span class="mark">考</span>
        <div>
          <div class="brand-name">考务管理平台</div>
          <div class="brand-sub">MIND EXAM ADMIN</div>
        </div>
      </div>
      <nav class="menu">
        <div v-for="group in auth.menus" :key="group.group" class="menu-group">
          <div class="menu-group-title">{{ group.group }}</div>
          <button
            v-for="item in group.items"
            :key="item.key"
            class="menu-item"
            :class="{ active: activeKey === item.key }"
            @click="openMenu(item)"
          >
            <el-icon><component :is="iconMap[item.key] || 'Menu'" /></el-icon>
            <span>{{ item.name }}</span>
          </button>
        </div>
      </nav>
      <div class="side-foot">
        <div class="side-user">
          <span class="avatar">{{ auth.user?.name?.slice(0, 1) }}</span>
          <div>
            <div class="u-name">{{ auth.user?.name }}</div>
            <div class="u-role">{{ auth.user?.role_name || '未分配角色' }}</div>
          </div>
        </div>
      </div>
    </aside>

    <div class="main">
      <header class="topbar">
        <div class="tabs">
          <button
            v-for="tab in tabs"
            :key="tab.path"
            class="tab"
            :class="{ active: route.path === tab.path }"
            @click="router.push(tab.path)"
          >
            <span>{{ tab.title }}</span>
            <el-icon v-if="!tab.fixed" class="tab-close" @click.stop="closeTab(tab)"><Close /></el-icon>
          </button>
        </div>
        <el-dropdown trigger="click" @command="onCommand">
          <span class="user-trigger">
            <el-icon><UserFilled /></el-icon>
            {{ auth.user?.name }}
            <el-icon><ArrowDown /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="password">修改密码</el-dropdown-item>
              <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </header>

      <main class="content">
        <router-view v-slot="{ Component }">
          <component :is="Component" :key="route.fullPath" />
        </router-view>
      </main>
    </div>

    <el-dialog v-model="pwdVisible" title="修改密码" width="420px">
      <el-form :model="pwdForm" label-width="86px">
        <el-form-item label="旧密码" required>
          <el-input v-model="pwdForm.old_password" type="password" show-password placeholder="请输入旧密码" />
        </el-form-item>
        <el-form-item label="新密码" required>
          <el-input v-model="pwdForm.new_password" type="password" show-password placeholder="8-30位，含字母和数字" />
        </el-form-item>
        <el-form-item label="确认密码" required>
          <el-input v-model="pwdForm.confirm" type="password" show-password placeholder="再次输入新密码" />
        </el-form-item>
      </el-form>
      <div class="form-tip">修改密码后当前登录状态将失效，需要重新登录。</div>
      <template #footer>
        <el-button @click="pwdVisible = false">取消</el-button>
        <el-button type="primary" @click="submitPassword">确认修改</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import { authApi } from '../api'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const iconMap = {
  dashboard: 'Odometer',
  syllabus: 'Files',
  questions: 'EditPen',
  papers: 'Document',
  exams: 'Calendar',
  students: 'User',
  orgs: 'OfficeBuilding',
  accounts: 'Avatar',
  roles: 'Key',
  dicts: 'Collection'
}

const landing = computed(
  () => auth.user?.menus?.flatMap((g) => g.items)[0] || { path: '/dashboard', name: '数据看板', key: 'dashboard' }
)
const tabs = ref([{ path: landing.value.path, title: landing.value.name, fixed: true }])

watch(
  () => route.fullPath,
  () => {
    if (!route.meta?.title || route.meta.public) return
    const path = route.meta.parent || route.path
    if (!tabs.value.find((t) => t.path === path)) {
      tabs.value.push({ path, title: route.meta.parent ? parentTitle(path) : route.meta.title })
    }
  },
  { immediate: true }
)

const activeKey = computed(() => route.meta?.menuKey || '')

function parentTitle(path) {
  const map = {
    '/syllabus': '考核大纲',
    '/questions': '题库管理',
    '/papers': '试卷管理',
    '/exams': '考试管理'
  }
  return map[path] || '详情'
}

function openMenu(item) {
  if (!tabs.value.find((t) => t.path === item.path)) {
    tabs.value.push({ path: item.path, title: item.name })
  }
  router.push(item.path)
}

function closeTab(tab) {
  const index = tabs.value.findIndex((t) => t.path === tab.path)
  tabs.value = tabs.value.filter((t) => t.path !== tab.path)
  if (route.path.startsWith(tab.path)) {
    const next = tabs.value[Math.max(index - 1, 0)]
    router.push(next?.path || landing.value.path)
  }
}

const pwdVisible = ref(false)
const pwdForm = reactive({ old_password: '', new_password: '', confirm: '' })

async function onCommand(cmd) {
  if (cmd === 'password') {
    pwdForm.old_password = ''
    pwdForm.new_password = ''
    pwdForm.confirm = ''
    pwdVisible.value = true
  }
  if (cmd === 'logout') {
    await ElMessageBox.confirm('确认退出当前账号吗？', '退出登录', { type: 'warning' })
    await auth.logout()
    router.replace('/login')
  }
}

async function submitPassword() {
  if (!pwdForm.old_password) return ElMessage.warning('请输入旧密码')
  if (pwdForm.new_password.length < 8 || pwdForm.new_password.length > 30) {
    return ElMessage.warning('新密码需为8-30位')
  }
  if (!/[A-Za-z]/.test(pwdForm.new_password) || !/\d/.test(pwdForm.new_password)) {
    return ElMessage.warning('新密码需同时包含字母和数字')
  }
  if (pwdForm.new_password !== pwdForm.confirm) return ElMessage.warning('两次输入的密码不一致')
  await authApi.password({ old_password: pwdForm.old_password, new_password: pwdForm.new_password })
  ElMessage.success('密码修改成功，请重新登录')
  pwdVisible.value = false
  auth.clear()
  router.replace('/login')
}
</script>

<style scoped>
.shell {
  display: flex;
  min-height: 100vh;
}

.sidebar {
  width: 218px;
  background: #fff;
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  position: sticky;
  top: 0;
  height: 100vh;
}

.brand {
  display: flex;
  gap: 10px;
  align-items: center;
  padding: 22px 18px 18px;
}

.mark {
  width: 38px;
  height: 38px;
  border-radius: 11px;
  background: linear-gradient(135deg, #7c5cff, #a78bfa);
  color: #fff;
  font-weight: 700;
  display: grid;
  place-items: center;
  font-size: 18px;
  box-shadow: 0 6px 14px rgba(109, 74, 255, 0.28);
}

.brand-name {
  font-weight: 650;
  font-size: 15px;
}

.brand-sub {
  font-size: 9px;
  letter-spacing: 1.4px;
  color: #b0aac5;
  margin-top: 2px;
}

.menu {
  flex: 1;
  overflow-y: auto;
  padding: 4px 10px 12px;
}

.menu-group-title {
  font-size: 11px;
  color: #b3adc7;
  padding: 14px 10px 8px;
  letter-spacing: 0.5px;
}

.menu-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  border: none;
  background: transparent;
  color: #5f5a75;
  padding: 10px 12px;
  border-radius: 9px;
  cursor: pointer;
  font-size: 13.5px;
  transition: all 0.18s;
  margin-bottom: 2px;
}

.menu-item:hover {
  background: #f7f5ff;
  color: var(--brand);
}

.menu-item.active {
  background: linear-gradient(135deg, #f0ebff, #f7f4ff);
  color: var(--brand);
  font-weight: 600;
}

.side-foot {
  border-top: 1px solid var(--border);
  padding: 14px 16px;
}

.side-user {
  display: flex;
  gap: 10px;
  align-items: center;
}

.avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: var(--brand-soft);
  color: var(--brand);
  display: grid;
  place-items: center;
  font-weight: 600;
}

.u-name {
  font-size: 13px;
  font-weight: 600;
}

.u-role {
  font-size: 11px;
  color: var(--muted);
  margin-top: 2px;
}

.main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.topbar {
  height: 56px;
  background: #fff;
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 0 20px;
  position: sticky;
  top: 0;
  z-index: 10;
}

.tabs {
  display: flex;
  gap: 6px;
  overflow-x: auto;
  flex: 1;
}

.tab {
  border: 1px solid transparent;
  background: transparent;
  color: #6f6a86;
  font-size: 13px;
  padding: 5px 10px;
  border-radius: 7px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  white-space: nowrap;
}

.tab:hover {
  color: var(--brand);
  background: #f8f6ff;
}

.tab.active {
  color: var(--brand);
  background: var(--brand-soft);
  border-color: #e3dbff;
  font-weight: 600;
}

.tab-close {
  font-size: 11px;
}

.tab-close:hover {
  color: var(--danger);
}

.user-trigger {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  color: #4b4560;
  font-size: 13px;
  outline: none;
}

.content {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}
</style>
