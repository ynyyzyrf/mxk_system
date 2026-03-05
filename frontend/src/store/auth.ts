import { defineStore } from 'pinia'
import axios from 'axios'
import { getExternalEmployeeInfo } from '../services/external'

interface User {
  user_id: number
  username: string
  nickname?: string
  email?: string
  role: number
  status: number
  ecosystem?: string
  superior?: string
}

interface AuthState {
  token: string
  user: User | null
  externalEmployee: any
  refreshToken: string
}

export const useAuthStore = defineStore('auth', {
  state: (): AuthState => ({
    token: localStorage.getItem('token') || '',
    user: JSON.parse(localStorage.getItem('user') || 'null'),
    externalEmployee: null,
    refreshToken: localStorage.getItem('refresh_token') || ''
  }),

  actions: {
    async login(u: string, p: string) {
      // 1. 前端直連外部認證（密碼模式）換取 access_token
      const base = String(import.meta.env.VITE_APP_AUTHORIZATION_API || '').replace(/\/$/, '')
      const clientId = String(import.meta.env.VITE_APP_PASSWORD_FLOW_APP_ID || '')
      const clientSecret = String(import.meta.env.VITE_APP_PASSWORD_FLOW_APP_SECRET || '')
      const scopes = String(import.meta.env.VITE_APP_PASSWORD_FLOW_SCOPES || '')

      if (!base) {
        throw new Error('VITE_APP_AUTHORIZATION_API not configured')
      }

      const urlParams = new URLSearchParams()
      urlParams.append('grant_type', 'password')
      if (clientId) urlParams.append('client_id', clientId)
      if (clientSecret) urlParams.append('client_secret', clientSecret)
      urlParams.append('username', u)
      urlParams.append('password', p)
      if (scopes) urlParams.append('scope', scopes)

      const response = await axios.post(`${base}/connect/token`, urlParams, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      })

      const { access_token } = response.data || {}
      if (!access_token) {
        throw new Error('Failed to retrieve external access token')
      }
      
      // 保存外部 token 用於 employee-info
      localStorage.setItem('external_token', access_token)

      // 2. 使用外部 access_token 向後端兌換本地 JWT
      const res = await axios.post('/api/auth/external/token_login', {
        external_access_token: access_token,
      })

      this.token = res.data.access_token
      localStorage.setItem('token', this.token)
      this.refreshToken = res.data.refresh_token || ''
      if (this.refreshToken) localStorage.setItem('refresh_token', this.refreshToken)
      
      // 3. 獲取用戶信息
      await this.fetchMe()
      
      // 4. (可選) 獲取外部員工信息
      try { await this.fetchExternalEmployeeInfo() } catch (e) { console.warn(e) }
      
      return this.user
    },

    async fetchMe() {
      const res = await axios.get('/api/auth/me')
      this.user = res.data
      localStorage.setItem('user', JSON.stringify(this.user))
    },

    async refreshSession() {
      const rt = this.refreshToken || localStorage.getItem('refresh_token') || ''
      if (!rt) {
        throw new Error('Missing refresh_token')
      }
      const res = await axios.post('/api/auth/refresh', { refresh_token: rt })
      this.token = res.data.access_token
      localStorage.setItem('token', this.token)
      this.refreshToken = res.data.refresh_token || rt
      if (this.refreshToken) localStorage.setItem('refresh_token', this.refreshToken)
      return this.token
    },

    async fetchExternalEmployeeInfo() {
      try {
        const data = await getExternalEmployeeInfo()
        this.externalEmployee = data
      } catch (e: any) {
        console.error('fetchExternalEmployeeInfo error', e?.response?.data || e)
      }
    },
    
    logout() {
      this.token = ''
      this.user = null
      this.externalEmployee = null
      this.refreshToken = ''
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      localStorage.removeItem('external_token')
      localStorage.removeItem('refresh_token')
    }
  }
})
