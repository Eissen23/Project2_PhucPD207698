import { computed } from 'vue'
import { useAuthStore } from '@/stores/auth'
import type { User, UserDetail } from '@/types/auth'

export type Permission =
  | 'profile:view'
  | 'profile:create'
  | 'classes:view'
  | 'classes:create'
  | 'subjects:view'
  | 'subjects:create'
  | 'teacher-subjects:view'
  | 'teacher-subjects:create'
  | 'groups:view'
  | 'groups:create'
  | 'group-members:view'
  | 'group-members:add'
  | 'tasks:view'
  | 'tasks:create'
  | 'tasks:update'
  | 'meetings:view'
  | 'meetings:create'
  | 'reports:view'
  | 'reports:create'
  | 'reports:update'

const TEACHER_ONLY_PERMISSIONS = new Set<Permission>([
  'classes:create',
  'subjects:create',
  'teacher-subjects:view',
  'teacher-subjects:create',
  'groups:create',
  'group-members:add',
  'meetings:create',
])

const STUDENT_ONLY_PERMISSIONS = new Set<Permission>([
  'reports:create',
  'reports:update',
])

const AUTHENTICATED_PERMISSIONS = new Set<Permission>([
  'profile:view',
  'classes:view',
  'subjects:view',
  'groups:view',
  'group-members:view',
  'tasks:view',
  'tasks:create',
  'tasks:update',
  'meetings:view',
  'reports:view',
])

export function hasUserProfile(detail: UserDetail | null | undefined): boolean {
  return Boolean(detail && Object.keys(detail).length > 0)
}

export function hasPermission(
  user: User | null | undefined,
  detail: UserDetail | null | undefined,
  permission: Permission,
): boolean {
  if (!user) return false

  if (permission === 'profile:create') {
    return !hasUserProfile(detail)
  }

  if (TEACHER_ONLY_PERMISSIONS.has(permission)) {
    return user.is_teacher === true
  }

  if (STUDENT_ONLY_PERMISSIONS.has(permission)) {
    return user.is_teacher === false
  }

  if (AUTHENTICATED_PERMISSIONS.has(permission)) {
    return true
  }

  return false
}

export function hasAnyPermission(
  user: User | null | undefined,
  detail: UserDetail | null | undefined,
  permissions: Permission[],
): boolean {
  return permissions.some((p) => hasPermission(user, detail, p))
}

export function hasAllPermissions(
  user: User | null | undefined,
  detail: UserDetail | null | undefined,
  permissions: Permission[],
): boolean {
  return permissions.every((p) => hasPermission(user, detail, p))
}

export function usePermission() {
  const auth = useAuthStore()

  const isTeacher = computed(() => auth.isTeacher)
  const isStudent = computed(() => auth.isStudent)
  const hasProfile = computed(() => auth.hasProfile)

  function can(permission: Permission): boolean {
    return hasPermission(auth.user, auth.detail, permission)
  }

  function canAny(permissions: Permission[]): boolean {
    return hasAnyPermission(auth.user, auth.detail, permissions)
  }

  function canAll(permissions: Permission[]): boolean {
    return hasAllPermissions(auth.user, auth.detail, permissions)
  }

  return {
    isTeacher,
    isStudent,
    hasProfile,
    can,
    canAny,
    canAll,
  }
}
