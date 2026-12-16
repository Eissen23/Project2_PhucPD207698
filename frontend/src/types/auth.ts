export interface User {
  id: number
  full_name: string
  email: string
  is_teacher: boolean
}

export interface StudentDetail {
  id: number
  phone: string | null
  student_class: number | null
}

export type TeacherStatusCode = 'ATV' | 'INA' | 'ABS'

export interface TeacherDetail {
  id: number
  institute: string | null
  joined_since: string | null
  status: TeacherStatusCode | string | null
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

export interface RefreshTokenResponse {
  access: string
  refresh?: string
  access_expiration?: string
  refresh_expiration?: string
}

export interface StudentProfileCreatePayload {
  phone: string
  student_class?: number | null
}

export interface TeacherProfileCreatePayload {
  institute: string
  joined_since: string
  status: TeacherStatusCode | string
}

export type ProfileCreatePayload = StudentProfileCreatePayload | TeacherProfileCreatePayload

export interface StudentClass {
  id: number
  major: string | null
  generation: number
  intake_year: number
  graduation_year: number
}

export interface StudentClassCreatePayload {
  major?: string | null
  generation: number
  intake_year: number
  graduation_year: number
}

export interface ApiResponse<T> {
  success: boolean
  message?: string
  data: T
  errors?: unknown
  meta?: unknown
}
