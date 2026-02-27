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

const app = createApp(App)

for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.use(createPinia())
app.use(router)
app.use(ElementPlus)
// 註冊 FormMaking 並顯式註冊組件
app.use(FormMakingV3)
// 如果自動註冊失敗，嘗試手動註冊常用名稱
import { ElDesignForm } from 'form-making-v3'
app.component('FmMakingForm', ElDesignForm)
app.component('fm-making-form', ElDesignForm)

app.mount('#app')
