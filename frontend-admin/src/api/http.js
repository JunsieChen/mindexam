import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'
import { useAuthStore } from '../stores/auth'

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
  timeout: 20000
})

http.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.token) config.headers.Authorization = `Bearer ${auth.token}`
  return config
})

http.interceptors.response.use(
  (res) => res.data,
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail || '服务异常，请稍后重试'
    if (status === 401) {
      const auth = useAuthStore()
      auth.clear()
      ElMessage({ type: 'warning', message: typeof detail === 'string' ? detail : '登录已过期，请重新登录' })
      router.replace('/login')
    } else {
      ElMessage({ type: 'error', message: typeof detail === 'string' ? detail : '操作失败', duration: 3000 })
    }
    return Promise.reject(error)
  }
)

export default http
