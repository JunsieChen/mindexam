import { defineStore } from 'pinia'
import { authApi } from '../api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('admin_token') || '',
    user: JSON.parse(localStorage.getItem('admin_user') || 'null')
  }),
  getters: {
    perms: (state) => state.user?.perms || [],
    menus: (state) => state.user?.menus || []
  },
  actions: {
    async login(payload) {
      const data = await authApi.login(payload)
      this.token = data.token
      this.user = data.user
      localStorage.setItem('admin_token', data.token)
      localStorage.setItem('admin_user', JSON.stringify(data.user))
      return data.user
    },
    async loadMe() {
      const user = await authApi.me()
      this.user = user
      localStorage.setItem('admin_user', JSON.stringify(user))
      return user
    },
    clear() {
      this.token = ''
      this.user = null
      localStorage.removeItem('admin_token')
      localStorage.removeItem('admin_user')
    },
    async logout() {
      try {
        await authApi.logout()
      } catch (e) {
        // ignore
      }
      this.clear()
    }
  }
})
