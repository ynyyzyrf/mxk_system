import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import '@vue-flow/core/dist/style.css'
import '@vue-flow/core/dist/theme-default.css'
import FormMakingV3 from 'form-making-v3'

import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import App from './App.vue'
import router from './router'

import axios from 'axios'
import { useAuthStore } from './store/auth'

const app = createApp(App)

for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

const pinia = createPinia()
app.use(pinia)
app.use(router)
app.use(ElementPlus)
// 註冊 FormMaking 並顯式註冊組件
app.use(FormMakingV3)
// 如果自動註冊失敗，嘗試手動註冊常用名稱
import { ElDesignForm } from 'form-making-v3'
app.component('FmMakingForm', ElDesignForm)
app.component('fm-making-form', ElDesignForm)

const authStore = useAuthStore(pinia)

axios.interceptors.request.use(config => {
  const url = String(config.url || '')
  if (url.startsWith('/api')) {
    const token = localStorage.getItem('token')
    if (token && !config.headers?.Authorization) {
      config.headers.Authorization = `Bearer ${token}`
    }
  }
  return config
})

let refreshing: Promise<string> | null = null

axios.interceptors.response.use(
  res => res,
  async error => {
    const original = error?.config || {}
    const status = error?.response?.status
    const url = String(original.url || '')
    const isApi = url.startsWith('/api')
    const isAuth = url.startsWith('/api/auth/external/token_login') || url.startsWith('/api/auth/refresh')

    if (status === 401 && isApi && !isAuth && !(original as any)._retry) {
      ;(original as any)._retry = true

      try {
        if (!refreshing) {
          refreshing = authStore.refreshSession().finally(() => {
            refreshing = null
          })
        }
        const newToken = await refreshing
        original.headers = original.headers || {}
        original.headers.Authorization = `Bearer ${newToken}`
        return axios(original)
      } catch (e) {
        authStore.logout()
        router.push('/login')
        return Promise.reject(e)
      }
    }

    return Promise.reject(error)
  }
)

app.mount('#app')
