<template>
  <div class="home-container">
    <!-- Navigation Bar -->
    <nav class="navbar">
      <div class="nav-left">
        <div class="logo">
          <el-icon class="logo-icon"><Files /></el-icon>
          <span>模型庫</span>
        </div>
        <el-button type="primary" link class="nav-home-btn">
          <el-icon><HomeFilled /></el-icon> 首頁
        </el-button>
      </div>
      <div class="nav-right">
        <el-button
          v-if="!isLoggedIn"
          type="primary"
          class="login-nav-btn"
          @click="goToLogin"
        >
          登入
        </el-button>
        <el-dropdown v-else @command="handleCommand">
          <span class="user-info">
            <span class="nickname">{{ displayName }}</span>
            <el-icon><Right /></el-icon>
          </span>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="enter">進入系統</el-dropdown-item>
              <el-dropdown-item command="logout">退出登錄</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </nav>

    <!-- Hero Section -->
    <main class="hero">
      <div class="hero-content">
        <div class="hero-icon-wrapper">
          <el-icon class="hero-icon"><DocumentCopy /></el-icon>
        </div>
        <h1 class="hero-title">企業級模型任務管理系統</h1>
        <h2 class="hero-subtitle">高效構建 靈活協同</h2>
        <p class="hero-description">
          專業的數據模型構建與任務分發平台。支持類 Excel 操作、畫布設計與全流程任務追蹤。
        </p>
        <div class="hero-actions">
          <el-button type="primary" size="large" class="btn-create" @click="handleAction('admin')">
            創建模型 <el-icon class="el-icon--right"><Right /></el-icon>
          </el-button>
          <el-button size="large" class="btn-view" @click="handleAction('user')">
            查看我的模型
          </el-button>
        </div>
      </div>
    </main>

    <!-- Footer -->
    <footer class="footer">
      <p>© 2026 模型庫 構建器。版權所有。</p>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { Files, HomeFilled, DocumentCopy, Right } from '@element-plus/icons-vue'

const router = useRouter()

const token = computed(() => localStorage.getItem('token') || '')
const user = computed(() => {
  try {
    return JSON.parse(localStorage.getItem('user') || 'null')
  } catch {
    return null
  }
})
const isLoggedIn = computed(() => Boolean(token.value))
const displayName = computed(() => user.value?.nickname || user.value?.username || '已登入')

const goToLogin = () => {
  router.push('/login')
}

const handleAction = async (roleType: 'admin' | 'user') => {
  if (!token.value) {
    router.push('/login')
    return
  }
  const isAdmin = user.value?.role === 1
  if (roleType === 'admin' && isAdmin) {
    router.push('/app/admin/tasks')
    return
  }
  router.push('/app/tasks')
}

const handleCommand = (command: string) => {
  if (command === 'enter') {
    const isAdmin = user.value?.role === 1
    router.push(isAdmin ? '/app/admin/tasks' : '/app/tasks')
    return
  }
  if (command === 'logout') {
    localStorage.removeItem('token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user')
    localStorage.removeItem('external_token')
    router.push('/login')
  }
}
</script>

<style scoped>
.home-container {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background-color: #fff;
  color: #333;
}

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
}

.logo-icon {
  font-size: 24px;
}

.nav-home-btn {
  background-color: #f0f0ff;
  color: #5856d6;
  padding: 8px 16px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.login-nav-btn {
  background-color: #5856d6;
  border: none;
  padding: 10px 24px;
  border-radius: 8px;
}

.user-info {
  display: flex;
  align-items: center;
  cursor: pointer;
  padding: 6px 10px;
  border-radius: 8px;
  background-color: #f0f0ff;
  color: #5856d6;
  gap: 6px;
}

.nickname {
  font-weight: 600;
}

.hero {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 40px 20px;
}

.hero-content {
  text-align: center;
  max-width: 800px;
}

.hero-icon-wrapper {
  width: 80px;
  height: 80px;
  background-color: #f0f0ff;
  border-radius: 20px;
  display: flex;
  justify-content: center;
  align-items: center;
  margin: 0 auto 30px;
}

.hero-icon {
  font-size: 40px;
  color: #5856d6;
}

.hero-title {
  font-size: 48px;
  font-weight: 800;
  margin: 0 0 10px;
  color: #1a1a1a;
}

.hero-subtitle {
  font-size: 48px;
  font-weight: 800;
  margin: 0 0 30px;
  color: #5856d6;
}

.hero-description {
  font-size: 18px;
  color: #666;
  line-height: 1.6;
  margin-bottom: 40px;
  padding: 0 40px;
}

.hero-actions {
  display: flex;
  justify-content: center;
  gap: 20px;
}

.btn-create {
  background-color: #5856d6;
  border: none;
  padding: 12px 30px;
  height: auto;
  font-size: 18px;
  border-radius: 10px;
}

.btn-view {
  border: 1px solid #dcdfe6;
  padding: 12px 30px;
  height: auto;
  font-size: 18px;
  border-radius: 10px;
  color: #666;
}

.footer {
  text-align: center;
  padding: 30px;
  color: #999;
  font-size: 14px;
}
</style>
