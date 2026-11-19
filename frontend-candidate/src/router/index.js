import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  { path: '/', redirect: '/splash' },
  { path: '/splash', component: () => import('../views/Splash.vue'), meta: { public: true, title: '启动' } },
  { path: '/login', component: () => import('../views/Login.vue'), meta: { public: true, title: '登录' } },
  { path: '/home', component: () => import('../views/Home.vue'), meta: { title: '首页' } },
  { path: '/me', component: () => import('../views/Me.vue'), meta: { title: '我的' } },
  { path: '/scan', component: () => import('../views/Scan.vue'), meta: { title: '扫一扫' } },
  { path: '/scan/result', component: () => import('../views/ScanResult.vue'), meta: { title: '扫码结果' } },
  {
    path: '/supplement/:id',
    component: () => import('../views/Supplement.vue'),
    meta: { title: '补充个人信息' }
  },
  { path: '/exam/:id', component: () => import('../views/ExamDetail.vue'), meta: { title: '考试详情' } },
  { path: '/exam/:id/answer', component: () => import('../views/Answer.vue'), meta: { title: '答题' } },
  { path: '/exam/:id/result', component: () => import('../views/Result.vue'), meta: { title: '成绩' } },
  { path: '/exam/:id/analysis', component: () => import('../views/Analysis.vue'), meta: { title: '答题详情' } },
  { path: '/:pathMatch(.*)*', redirect: '/home' }
]

const router = createRouter({ history: createWebHistory(import.meta.env.BASE_URL), routes })

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (to.meta.public) return true
  if (!auth.token) return { path: '/login' }
  if (!auth.profile) {
    try {
      await auth.loadProfile()
    } catch (e) {
      auth.clear()
      return { path: '/login' }
    }
  }
  return true
})

export default router
