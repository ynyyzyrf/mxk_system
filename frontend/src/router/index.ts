import { createRouter, createWebHistory } from 'vue-router'
import MainLayout from '../layouts/MainLayout.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'Landing',
      component: () => import('../views/Home.vue')
    },
    {
      path: '/login',
      name: 'Login',
      component: () => import('../views/Login.vue')
    },
    {
      path: '/app',
      component: MainLayout,
      children: [
        {
          path: '',
          name: 'Home',
          redirect: '/app/admin/dashboard'
        },
        {
          path: 'tasks',
          name: 'Tasks',
          component: () => import('../views/user/TaskList.vue')
        },
        {
          path: 'task/:id',
          name: 'TaskDetail',
          component: () => import('../views/user/TaskForm.vue')
        },
        {
          path: 'task/:id/preview',
          name: 'TaskPreview',
          component: () => import('../views/user/TaskPreview.vue')
        },
        {
          path: 'admin',
          name: 'Admin',
          meta: { requiresAdmin: true },
          children: [
            {
              path: 'dashboard',
              name: 'AdminDashboard',
              component: () => import('../views/admin/Dashboard.vue')
            },
            {
              path: 'fields',
              name: 'AdminFields',
              component: () => import('../views/admin/FieldList.vue')
            },
            {
              path: 'templates',
              name: 'AdminTemplates',
              component: () => import('../views/admin/TemplateList.vue')
            },
            {
              path: 'template/view/:id',
              name: 'AdminTemplateView',
              component: () => import('../views/admin/TemplateView.vue')
            },
            {
              path: 'template/design/:id',
              name: 'AdminTemplateDesign',
              component: () => import('../views/admin/TemplateDesign.vue')
            },
            {
              path: 'template/canvas/:id',
              name: 'AdminTemplateCanvas',
              component: () => import('../views/admin/CanvasEditor.vue')
            },
            {
              path: 'form-fill',
              name: 'AdminFormFill',
              component: () => import('@/views/admin/FormFill.vue'),
              meta: { requiresAdmin: true }
            },
            {
              path: 'flow-preview',
              name: 'AdminFlowPreview',
              component: () => import('@/views/admin/FlowPreview.vue'),
              meta: { requiresAdmin: true }
            },
            {
              path: 'users',
              name: 'AdminUsers',
              component: () => import('../views/admin/UserList.vue')
            },
            {
              path: 'tasks',
              name: 'AdminTasks',
              component: () => import('../views/admin/TaskList.vue')
            },
            {
              path: 'task-list',
              name: 'AdminTaskList',
              component: () => import('../views/admin/TaskAssignedList.vue')
            },
            {
              path: 'task-list/:taskKey',
              name: 'AdminTaskGroupDetail',
              component: () => import('../views/admin/TaskAssignedGroupDetail.vue')
            }
          ]
        }
      ]
    }
  ]
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  const userStr = localStorage.getItem('user')
  let user: any = null
  if (userStr) {
    try {
      user = JSON.parse(userStr)
    } catch (e) {
      user = null
    }
  }

  // 允許訪問首頁和登錄頁
  if (to.name === 'Login' && token) {
    next({ name: user?.role === 1 ? 'AdminDashboard' : 'Tasks' })
  } else if (to.name === 'Landing' || to.name === 'Login') {
    next()
  } else if (!token) {
    next({ name: 'Login' })
  } else if (to.meta.requiresAdmin && user?.role !== 1) {
    next({ name: 'Tasks' })
  } else {
    next()
  }
})

export default router
