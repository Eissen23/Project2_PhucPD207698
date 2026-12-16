import { createRouter, createWebHistory } from 'vue-router'
import { hasAllPermissions, type Permission } from '@/permissions'
import { useAuthStore } from '@/stores/auth'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    guestOnly?: boolean
    permissions?: Permission[]
    title?: string
  }
}

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'dashboard',
      component: () => import('@/views/DashboardView.vue'),
      meta: { requiresAuth: true, title: 'Dashboard' },
    },
    {
      path: '/profile',
      name: 'profile',
      component: () => import('@/views/ProfileClassesView.vue'),
      meta: {
        requiresAuth: true,
        permissions: ['profile:view', 'classes:view'],
        title: 'Profile & Classes',
      },
    },
    {
      path: '/subjects',
      name: 'subjects',
      component: () => import('@/views/SubjectsView.vue'),
      meta: {
        requiresAuth: true,
        permissions: ['subjects:view'],
        title: 'Subjects',
      },
    },
    {
      path: '/groups',
      name: 'groups',
      component: () => import('@/views/GroupsView.vue'),
      meta: {
        requiresAuth: true,
        permissions: ['groups:view'],
        title: 'Groups & Tasks',
      },
    },
    {
      path: '/meetings',
      name: 'meetings',
      component: () => import('@/views/MeetingsReportsView.vue'),
      meta: {
        requiresAuth: true,
        permissions: ['meetings:view', 'reports:view'],
        title: 'Meetings & Reports',
      },
    },
    {
      path: '/403',
      name: 'forbidden',
      component: () => import('@/views/ForbiddenView.vue'),
      meta: { requiresAuth: true, title: 'Access Denied' },
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { guestOnly: true, title: 'Sign in' },
    },
    {
      path: '/signup',
      name: 'signup',
      component: () => import('@/views/SignupView.vue'),
      meta: { guestOnly: true, title: 'Create account' },
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@/views/NotFoundView.vue'),
      meta: { requiresAuth: true, title: 'Not Found' },
    },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()

  await auth.initialize()

  if (auth.isAuthenticated && !auth.user) {
    try {
      await auth.fetchMe()
    } catch {
      auth.clearSession()
    }
  }

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return {
      name: 'login',
      query: to.fullPath !== '/' ? { redirect: to.fullPath } : undefined,
    }
  }

  if (to.meta.guestOnly && auth.isAuthenticated) {
    return { name: 'dashboard' }
  }

  if (to.meta.permissions?.length) {
    const allowed = hasAllPermissions(auth.user, auth.detail, to.meta.permissions)
    if (!allowed) {
      return { name: 'forbidden' }
    }
  }
})

router.afterEach((to) => {
  const baseTitle = 'Quản Lý Đồ Án'
  document.title = to.meta.title ? `${to.meta.title} — ${baseTitle}` : baseTitle
})

export default router
