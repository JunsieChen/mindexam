import { defineStore } from 'pinia'
import { authApi } from '../api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('cand_token') || '',
    profile: JSON.parse(localStorage.getItem('cand_profile') || 'null')
  }),
  actions: {
    async login(payload) {
      const data = await authApi.login(payload)
      this.token = data.token
      this.profile = data.profile
      localStorage.setItem('cand_token', data.token)
      localStorage.setItem('cand_profile', JSON.stringify(data.profile))
      return data.profile
    },
    async loadProfile() {
      const profile = await authApi.me()
      this.setProfile(profile)
      return profile
    },
    setProfile(profile) {
      this.profile = profile
      localStorage.setItem('cand_profile', JSON.stringify(profile))
    },
    clear() {
      this.token = ''
      this.profile = null
      localStorage.removeItem('cand_token')
      localStorage.removeItem('cand_profile')
    },
    async logout() {
      try {
        await authApi.logout()
      } catch (e) {
        // 忽略退出接口异常，本地会话照常清理
      }
      this.clear()
    }
  }
})
