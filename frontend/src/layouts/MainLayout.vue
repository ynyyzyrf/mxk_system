<template>
  <el-container class="layout-container">
    <el-aside width="220px" class="aside">
      <div class="logo">
        <el-icon class="logo-icon"><Files /></el-icon>
        <span>模型庫</span>
      </div>

      <el-menu
        v-if="showAdminMenu"
        :default-active="activeMenu"
        class="el-menu-vertical"
        router
        active-text-color="#5856d6"
      >
        <el-menu-item index="/app/admin/dashboard">
          <el-icon><DataAnalysis /></el-icon>
          <span>數據看板</span>
        </el-menu-item>
        <el-menu-item index="/app/admin/fields">
          <el-icon><Setting /></el-icon>
          <span>系統設置</span>
        </el-menu-item>
        <el-menu-item index="/app/admin/templates">
          <el-icon><Document /></el-icon>
          <span>模板管理</span>
        </el-menu-item>
        <el-menu-item index="/app/admin/users">
          <el-icon><User /></el-icon>
          <span>用戶管理</span>
        </el-menu-item>
        <el-menu-item index="/app/admin/tasks">
          <el-icon><Calendar /></el-icon>
          <span>任務分配</span>
        </el-menu-item>
        <el-menu-item index="/app/admin/task-list">
          <el-icon><List /></el-icon>
          <span>任務列表</span>
        </el-menu-item>
      </el-menu>

      <el-menu
        v-else
        :default-active="activeMenu"
        class="el-menu-vertical"
        router
        active-text-color="#5856d6"
      >
        <el-menu-item index="/app/tasks">
          <el-icon><List /></el-icon>
          <span>我的任務</span>
        </el-menu-item>
      </el-menu>

      <div class="aside-footer" v-if="isAdmin">
        <el-button type="primary" link @click="toggleViewMode">
          <el-icon><Switch /></el-icon>
          <span style="margin-left: 5px">{{ showAdminMenu ? '切換到填寫端' : '切換回管理端' }}</span>
        </el-button>
      </div>
    </el-aside>
    <el-container>
      <el-header class="header">
        <div class="header-left">
          <div v-if="!showAdminMenu" class="logo">
            <el-icon class="logo-icon"><Files /></el-icon>
            <span>我的任務</span>
          </div>
          <span v-else class="page-title">{{ getPageTitle }}</span>
        </div>
        <div class="header-right">
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-avatar :size="32" icon="UserFilled" />
              <span class="nickname">{{ user?.nickname || user?.username }}</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="logout">退出登錄</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Setting, Document, User, Calendar, List, ArrowDown, Files, Switch, DataAnalysis } from '@element-plus/icons-vue'
import { useAuthStore } from '../store/auth'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const user = computed(() => authStore.user || JSON.parse(localStorage.getItem('user') || 'null') || {})
const isAdmin = computed(() => user.value?.role === 1)
const activeMenu = computed(() => route.path)
const isAdminRoute = computed(() => route.path.startsWith('/app/admin'))
const showAdminMenu = computed(() => isAdmin.value && isAdminRoute.value)

const toggleViewMode = () => {
  if (showAdminMenu.value) {
    router.push('/app/tasks')
  } else {
    router.push('/app/admin/tasks')
  }
}

const getPageTitle = computed(() => {
  const map: any = {
    '/app/admin/dashboard': '數據看板',
    '/app/admin/fields': '系統設置 / 字段管理',
    '/app/admin/templates': '模板管理',
    '/app/admin/users': '用戶管理',
    '/app/admin/tasks': '任務分配',
    '/app/admin/task-list': '任務列表',
    '/app/tasks': '我的任務'
  }
  if (route.path.startsWith('/app/admin/task-list/')) return '任務列表'
  return map[route.path] || ''
})

const handleCommand = (command: string) => {
  if (command === 'logout') {
    authStore.logout()
    router.push('/login')
  }
}
</script>

<style scoped>
.layout-container {
  height: 100vh;
}
.aside {
  background-color: #fff;
  border-right: 1px solid #f0f0ff;
  display: flex;
  flex-direction: column;
}
.aside-footer {
  padding: 16px;
  border-top: 1px solid #f8faff;
  display: flex;
  justify-content: center;
}
.el-menu-vertical {
  flex: 1;
  border-right: none;
}
.logo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-size: 18px;
  font-weight: bold;
  color: #5856d6;
  border-bottom: 1px solid #f8faff;
  cursor: default;
}
.logo-icon {
  font-size: 22px;
}
.header {
  background-color: #fff;
  border-bottom: 1px solid #f0f0ff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
}
.page-title {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a1a;
}
.header-right {
  display: flex;
  align-items: center;
}
.user-info {
  display: flex;
  align-items: center;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 8px;
  transition: background 0.3s;
}
.user-info:hover {
  background-color: #f8faff;
}
.nickname {
  margin: 0 8px;
  font-weight: 500;
  color: #333;
}
.main {
  background-color: #f8faff;
  padding: 24px;
}
:deep(.el-menu) {
  border-right: none;
}
:deep(.el-menu-item.is-active) {
  background-color: #f0f0ff;
  border-right: 3px solid #5856d6;
}
</style>
