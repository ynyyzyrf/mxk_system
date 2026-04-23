<template>
  <div class="login-page">
    <!-- Header (Same as Home) -->
    <nav class="navbar">
      <div class="nav-left">
        <div class="logo" @click="$router.push('/')">
          <el-icon class="logo-icon"><Files /></el-icon>
          <span>模型庫</span>
        </div>
        <el-button type="primary" link class="nav-home-btn" @click="$router.push('/')">
          <el-icon><HomeFilled /></el-icon> 首頁
        </el-button>
      </div>
    </nav>

    <!-- Login Card Container -->
    <div class="login-container">
      <div class="login-card">
        <div class="card-icon-wrapper">
          <el-icon class="card-icon"><Right /></el-icon>
        </div>
        <h2 class="card-title">歡迎回來</h2>
        <p class="card-subtitle">請使用企業帳號登錄</p>

        <div class="login-form">
          <el-input
            v-model="username"
            placeholder="用戶名"
            class="custom-input"
          />
          <el-input
            v-model="password"
            type="password"
            placeholder="密碼"
            class="custom-input"
            show-password
          />
          
          <el-button type="primary" class="submit-btn" :loading="loading" @click="handleLogin">
            <el-icon class="btn-icon"><Right /></el-icon>
            <span>立即登入</span>
          </el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Files, HomeFilled, Right } from '@element-plus/icons-vue'
import { useAuthStore } from '../store/auth'

const router = useRouter()
const authStore = useAuthStore()
const username = ref('')
const password = ref('')
const loading = ref(false)

const handleLogin = async () => {
  if (!username.value || !password.value) {
    ElMessage.warning('請輸入用戶名和密碼')
    return
  }
  
  loading.value = true
  try {
    const user = await authStore.login(username.value, password.value)
    ElMessage.success('登錄成功')
    if (user?.role === 1) {
      router.push('/app/admin/dashboard')
    } else {
      router.push('/app/tasks')
    }
  } catch (error: any) {
    console.error('Login failed', error)
    ElMessage.error(error.message || '登錄失敗，請檢查帳號密碼或網絡')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: #f8faff;
}

/* Navbar styles (same as Home) */
.navbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 50px;
  background-color: #fff;
}
.nav-left {
  display: flex;
  align-items: center;
  gap: 20px;
}
.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 20px;
  font-weight: bold;
  color: #5856d6;
  cursor: pointer;
}
.logo-icon {
  font-size: 24px;
}
.nav-home-btn {
  background-color: #f0f0ff;
  color: #5856d6;
  padding: 8px 16px;
  border-radius: 8px;
}

/* Login Card Section */
.login-container {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
}

.login-card {
  width: 100%;
  max-width: 450px;
  background: #fff;
  border-radius: 24px;
  padding: 40px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.05);
  text-align: center;
}

.card-icon-wrapper {
  width: 60px;
  height: 60px;
  background-color: #f0f0ff;
  border-radius: 16px;
  display: flex;
  justify-content: center;
  align-items: center;
  margin: 0 auto 24px;
}

.card-icon {
  font-size: 28px;
  color: #5856d6;
}

.card-title {
  font-size: 32px;
  font-weight: 800;
  margin: 0 0 12px;
  color: #1a1a1a;
}

.card-subtitle {
  color: #999;
  font-size: 16px;
  margin-bottom: 32px;
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.custom-input :deep(.el-input__wrapper) {
  border-radius: 12px;
  padding: 8px 16px;
  background-color: #fff;
  box-shadow: 0 0 0 1px #e0e0e0 inset;
}

.custom-input :deep(.el-input__wrapper.is-focus) {
  box-shadow: 0 0 0 1px #5856d6 inset;
}

.submit-btn {
  background-color: #5856d6;
  border: none;
  height: 54px;
  border-radius: 12px;
  font-size: 18px;
  font-weight: 600;
  margin-top: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.submit-btn:hover {
  background-color: #4846c6;
}

.btn-icon {
  font-size: 20px;
}
</style>
