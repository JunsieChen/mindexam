import axios from 'axios'
import { showToast } from 'vant'
import router from '../router'

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || '/api',
  timeout: 20000
})

http.interceptors.request.use((config) => {
  const token = localStorage.getItem('cand_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

http.interceptors.response.use(
  (res) => res.data,
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail
    if (status === 401) {
      localStorage.removeItem('cand_token')
      localStorage.removeItem('cand_profile')
      showToast({ message: '登录已过期，请重新登录', position: 'middle' })
      router.replace('/login')
    } else {
      showToast({
        message: typeof detail === 'string' ? detail : '网络异常，请稍后重试',
        position: 'middle'
      })
    }
    return Promise.reject(error)
  }
)

export default http
