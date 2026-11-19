import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  { path: '/login', component: () => import('../views/Login.vue'), meta: { public: true, title: '登录' } },
  {
    path: '/',
    component: () => import('../layout/AdminLayout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', component: () => import('../views/Dashboard.vue'), meta: { title: '数据看板', menuKey: 'dashboard' } },
      { path: 'syllabus', component: () => import('../views/SyllabusList.vue'), meta: { title: '考核大纲', menuKey: 'syllabus' } },
      { path: 'syllabus/:id', component: () => import('../views/SyllabusDetail.vue'), meta: { title: '大纲结构', menuKey: 'syllabus', parent: '/syllabus' } },
      { path: 'questions', component: () => import('../views/Questions.vue'), meta: { title: '题库管理', menuKey: 'questions' } },
      { path: 'questions/new', component: () => import('../views/QuestionEditor.vue'), meta: { title: '新增题目', menuKey: 'questions', parent: '/questions' } },
      { path: 'questions/:id/edit', component: () => import('../views/QuestionEditor.vue'), meta: { title: '编辑题目', menuKey: 'questions', parent: '/questions' } },
      { path: 'papers', component: () => import('../views/Papers.vue'), meta: { title: '试卷管理', menuKey: 'papers' } },
      { path: 'papers/new', component: () => import('../views/PaperEditor.vue'), meta: { title: '新建试卷', menuKey: 'papers', parent: '/papers' } },
      { path: 'papers/:id/edit', component: () => import('../views/PaperEditor.vue'), meta: { title: '编辑试卷', menuKey: 'papers', parent: '/papers' } },
      { path: 'exams', component: () => import('../views/Exams.vue'), meta: { title: '考试管理', menuKey: 'exams' } },
      { path: 'exams/new', component: () => import('../views/ExamEditor.vue'), meta: { title: '新建考试', menuKey: 'exams', parent: '/exams' } },
      { path: 'exams/:id/edit', component: () => import('../views/ExamEditor.vue'), meta: { title: '编辑考试', menuKey: 'exams', parent: '/exams' } },
      { path: 'exams/:id', component: () => import('../views/ExamDetail.vue'), meta: { title: '考试详情', menuKey: 'exams', parent: '/exams' } },
      { path: 'students', component: () => import('../views/Students.vue'), meta: { title: '学生管理', menuKey: 'students' } },
      { path: 'orgs', component: () => import('../views/Orgs.vue'), meta: { title: '机构管理', menuKey: 'orgs' } },
      { path: 'accounts', component: () => import('../views/Accounts.vue'), meta: { title: '账号管理', menuKey: 'accounts' } },
      { path: 'roles', component: () => import('../views/Roles.vue'), meta: { title: '角色管理', menuKey: 'roles' } },
      { path: 'dicts', component: () => import('../views/Dicts.vue'), meta: { title: '字典管理', menuKey: 'dicts' } }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (to.meta.public) return true
  if (!auth.token) return { path: '/login', query: { redirect: to.fullPath } }
  if (!auth.user) {
    try {
      await auth.loadMe()
    } catch (e) {
      auth.clear()
      return '/login'
    }
  }
  if (to.meta.menuKey && !auth.perms.includes(to.meta.menuKey)) {
    const landing = auth.user?.landing_path
    if (landing && landing !== to.path) return landing
    auth.clear()
    return '/login'
  }
  return true
})

export default router
