import { createRouter, createWebHistory } from 'vue-router'
import { t } from '@/i18n'
import { hasAllPermissions, type Permission } from '@/permissions'
import { useAuthStore } from '@/stores/auth'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    guestOnly?: boolean
    permissions?: Permission[]
    titleKey?: string
  }
}

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'dashboard',
      component: () => import('@/views/DashboardView.vue'),
      meta: { requiresAuth: true, titleKey: 'routes.dashboard' },
    },
    {
      path: '/profile',
      name: 'profile',
      component: () => import('@/views/ProfileClassesView.vue'),
      meta: {
        requiresAuth: true,
        permissions: ['profile:view', 'classes:view'],
        titleKey: 'routes.profile',
      },
    },
    {
      path: '/subjects',
      name: 'subjects',
      component: () => import('@/views/SubjectsView.vue'),
      meta: {
        requiresAuth: true,
        permissions: ['subjects:view'],
        titleKey: 'routes.subjects',
      },
    },
    {
      path: '/groups',
      name: 'groups',
      component: () => import('@/views/GroupsView.vue'),
      meta: {
        requiresAuth: true,
        permissions: ['groups:view'],
        titleKey: 'routes.groups',
      },
    },
    {
      path: '/meetings',
      name: 'meetings',
      component: () => import('@/views/MeetingsReportsView.vue'),
      meta: {
        requiresAuth: true,
        permissions: ['meetings:view', 'reports:view'],
        titleKey: 'routes.meetings',
      },
    },
    {
      path: '/403',
      name: 'forbidden',
      component: () => import('@/views/ForbiddenView.vue'),
      meta: { requiresAuth: true, titleKey: 'routes.forbidden' },
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/LoginView.vue'),
      meta: { guestOnly: true, titleKey: 'routes.login' },
    },
    {
      path: '/signup',
      name: 'signup',
      component: () => import('@/views/SignupView.vue'),
      meta: { guestOnly: true, titleKey: 'routes.signup' },
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@/views/NotFoundView.vue'),
      meta: { requiresAuth: true, titleKey: 'routes.notFound' },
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

export function updateDocumentTitle(titleKey?: string) {
  const baseTitle = t('common.appName')
  document.title = titleKey ? `${t(titleKey)} — ${baseTitle}` : baseTitle
}

router.afterEach((to) => {
  updateDocumentTitle(to.meta.titleKey)
})

export default router
