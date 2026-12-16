import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { authApi } from '@/api/auth'
import {
  decodeJwtPayload,
  isJwtExpired,
  refreshAccessToken,
  registerAuthFailureHandler,
  tokenStorage,
} from '@/api/client'
import type {
  LoginPayload,
  ProfileCreatePayload,
  SignupPayload,
  User,
  UserDetail,
} from '@/types/auth'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const detail = ref<UserDetail>({})
  const accessToken = ref<string | null>(tokenStorage.getAccess())
  const accessExpires = ref<string | null>(tokenStorage.getAccessExpires())
  const refreshExpires = ref<string | null>(tokenStorage.getRefreshExpires())
  const isInitialized = ref(false)

  const jwtPayload = computed(() => decodeJwtPayload(accessToken.value))
  const isAuthenticated = computed(() => {
    if (!accessToken.value) return false
    if (!isJwtExpired(accessToken.value, 0)) return true
    const refresh = tokenStorage.getRefresh()
    return Boolean(refresh && !isJwtExpired(refresh, 0))
  })
  const isTeacher = computed(() => Boolean(user.value?.is_teacher))
  const isStudent = computed(() => Boolean(user.value && !user.value.is_teacher))
  const hasProfile = computed(() => Object.keys(detail.value).length > 0)

  function clearSession(): void {
    tokenStorage.clear()
    accessToken.value = null
    accessExpires.value = null
    refreshExpires.value = null
    user.value = null
    detail.value = {}
  }

  registerAuthFailureHandler(() => {
    clearSession()
  })

  async function initialize(): Promise<void> {
    if (isInitialized.value) return
    try {
      const token = tokenStorage.getAccess()
      if (!token) return

      if (isJwtExpired(token, 30)) {
        const refreshed = await refreshAccessToken()
        if (!refreshed) {
          clearSession()
          return
        }
        accessToken.value = refreshed
        accessExpires.value = tokenStorage.getAccessExpires()
      }

      if (!user.value) {
        await fetchMe()
      }
    } catch {
      clearSession()
    } finally {
      isInitialized.value = true
    }
  }

  async function login(payload: LoginPayload): Promise<void> {
    const res = await authApi.login(payload)
    tokenStorage.setTokens(
      res.data.access_token,
      res.data.refresh_token,
      res.data.access_expires,
      res.data.refresh_expires,
    )
    accessToken.value = res.data.access_token
    accessExpires.value = res.data.access_expires
    refreshExpires.value = res.data.refresh_expires
    user.value = res.data.user
    isInitialized.value = true
    await fetchMe()
  }

  async function signup(payload: SignupPayload): Promise<void> {
    await authApi.signup(payload)
  }

  async function fetchMe(): Promise<void> {
    const res = await authApi.fetchMe()
    user.value = res.data.user
    detail.value = res.data.detail ?? {}
  }

  async function createProfile(payload: ProfileCreatePayload): Promise<void> {
    await authApi.createProfile(payload)
    await fetchMe()
  }

  async function refreshSession(): Promise<boolean> {
    const newToken = await refreshAccessToken()
    if (!newToken) {
      clearSession()
      return false
    }
    accessToken.value = newToken
    accessExpires.value = tokenStorage.getAccessExpires()
    refreshExpires.value = tokenStorage.getRefreshExpires()
    return true
  }

  async function logout(notifyServer = true): Promise<void> {
    const refresh = tokenStorage.getRefresh()
    if (notifyServer && refresh) {
      try {
        await authApi.logoutServer(refresh)
      } catch {
        // Ignore server logout failures when clearing local session
      }
    }
    clearSession()
    isInitialized.value = true
  }

  return {
    user,
    detail,
    accessToken,
    accessExpires,
    refreshExpires,
    jwtPayload,
    isInitialized,
    isAuthenticated,
    isTeacher,
    isStudent,
    hasProfile,
    initialize,
    login,
    signup,
    fetchMe,
    createProfile,
    refreshSession,
    logout,
    clearSession,
  }
})
