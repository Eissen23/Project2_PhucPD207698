import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { apiClient, tokenStorage } from '@/api/client'
import type {
  ApiResponse,
  CurrentUserData,
  LoginData,
  LoginPayload,
  SignupPayload,
  User,
  UserDetail,
} from '@/types/auth'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const detail = ref<UserDetail>({})
  const accessToken = ref<string | null>(tokenStorage.getAccess())

  const isAuthenticated = computed(() => Boolean(accessToken.value))

  async function login(payload: LoginPayload): Promise<void> {
    const { data: res } = await apiClient.post<ApiResponse<LoginData>>(
      '/auth/user/login',
      payload,
    )
    tokenStorage.setTokens(res.data.access_token, res.data.refresh_token)
    accessToken.value = res.data.access_token
    user.value = res.data.user
    await fetchMe()
  }

  async function signup(payload: SignupPayload): Promise<void> {
    await apiClient.post<ApiResponse<User>>('/auth/user/sign-up', payload)
  }

  async function fetchMe(): Promise<void> {
    const { data: res } = await apiClient.get<ApiResponse<CurrentUserData>>('/auth/user/me')
    user.value = res.data.user
    detail.value = res.data.detail
  }

  function logout(): void {
    tokenStorage.clear()
    accessToken.value = null
    user.value = null
    detail.value = {}
  }

  return {
    user,
    detail,
    accessToken,
    isAuthenticated,
    login,
    signup,
    fetchMe,
    logout,
  }
})
