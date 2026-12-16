import { apiClient } from '@/api/client'
import type {
  ApiResponse,
  CurrentUserData,
  LoginData,
  LoginPayload,
  ProfileCreatePayload,
  SignupPayload,
  StudentClass,
  StudentClassCreatePayload,
  User,
} from '@/types/auth'

export const authApi = {
  async login(payload: LoginPayload): Promise<ApiResponse<LoginData>> {
    const { data } = await apiClient.post<ApiResponse<LoginData>>('/auth/user/login', payload)
    return data
  },

  async signup(payload: SignupPayload): Promise<ApiResponse<User>> {
    const { data } = await apiClient.post<ApiResponse<User>>('/auth/user/sign-up', payload)
    return data
  },

  async fetchMe(): Promise<ApiResponse<CurrentUserData>> {
    const { data } = await apiClient.get<ApiResponse<CurrentUserData>>('/auth/user/me')
    return data
  },

  async createProfile(payload: ProfileCreatePayload): Promise<unknown> {
    const { data } = await apiClient.post('/auth/user/info', payload)
    return data
  },

  async listClasses(): Promise<ApiResponse<StudentClass[]>> {
    const { data } = await apiClient.get<ApiResponse<StudentClass[]>>('/auth/user/classes')
    return data
  },

  async createClass(payload: StudentClassCreatePayload): Promise<ApiResponse<StudentClass>> {
    const { data } = await apiClient.post<ApiResponse<StudentClass>>(
      '/auth/user/classes',
      payload,
    )
    return data
  },

  async logoutServer(refresh?: string | null): Promise<void> {
    await apiClient.post('/token/logout/', refresh ? { refresh } : {})
  },
}
