export interface User {
  id: number
  full_name: string
  email: string
  is_teacher: boolean
}

export interface StudentDetail {
  id: number
  phone: string
  student_class: number | null
}

export interface TeacherDetail {
  id: number
  institute: string
  joined_since: string | null
  status: string
}

export type UserDetail = StudentDetail | TeacherDetail | Record<string, never>

export interface CurrentUserData {
  user: User
  detail: UserDetail
}

export interface LoginPayload {
  email: string
  password: string
}

export interface SignupPayload {
  full_name: string
  email: string
  password: string
  re_password: string
  is_teacher?: boolean
}

export interface LoginData {
  access_token: string
  access_expires: string
  refresh_token: string
  refresh_expires: string
  user: User
}

export interface ApiResponse<T> {
  success: boolean
  message?: string
  data: T
  errors?: unknown
}
