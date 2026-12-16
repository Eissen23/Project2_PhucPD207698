import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios'
import type { RefreshTokenResponse } from '@/types/auth'

const ACCESS_TOKEN_KEY = 'access_token'
const REFRESH_TOKEN_KEY = 'refresh_token'
const ACCESS_EXPIRES_KEY = 'access_expires'
const REFRESH_EXPIRES_KEY = 'refresh_expires'

export interface JwtPayload {
  exp?: number
  iat?: number
  user_id?: number
  jti?: string
  token_type?: string
  [key: string]: unknown
}

export function decodeJwtPayload(token: string | null): JwtPayload | null {
  if (!token) return null
  const parts = token.split('.')
  if (parts.length !== 3) return null

  try {
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), '=')
    const json = atob(padded)
    return JSON.parse(json) as JwtPayload
  } catch {
    return null
  }
}

export function isJwtExpired(token: string | null, bufferSeconds = 30): boolean {
  const payload = decodeJwtPayload(token)
  if (!payload?.exp) return false
  const nowSeconds = Math.floor(Date.now() / 1000)
  return payload.exp <= nowSeconds + bufferSeconds
}

export const tokenStorage = {
  getAccess: () => localStorage.getItem(ACCESS_TOKEN_KEY),
  getRefresh: () => localStorage.getItem(REFRESH_TOKEN_KEY),
  getAccessExpires: () => localStorage.getItem(ACCESS_EXPIRES_KEY),
  getRefreshExpires: () => localStorage.getItem(REFRESH_EXPIRES_KEY),
  setTokens: (
    access: string,
    refresh?: string,
    accessExpires?: string,
    refreshExpires?: string,
  ) => {
    localStorage.setItem(ACCESS_TOKEN_KEY, access)
    if (refresh) {
      localStorage.setItem(REFRESH_TOKEN_KEY, refresh)
    }
    if (accessExpires) {
      localStorage.setItem(ACCESS_EXPIRES_KEY, accessExpires)
    }
    if (refreshExpires) {
      localStorage.setItem(REFRESH_EXPIRES_KEY, refreshExpires)
    }
  },
  clear: () => {
    localStorage.removeItem(ACCESS_TOKEN_KEY)
    localStorage.removeItem(REFRESH_TOKEN_KEY)
    localStorage.removeItem(ACCESS_EXPIRES_KEY)
    localStorage.removeItem(REFRESH_EXPIRES_KEY)
  },
}

type AuthFailureHandler = () => void
let onAuthFailure: AuthFailureHandler | null = null

export function registerAuthFailureHandler(handler: AuthFailureHandler): void {
  onAuthFailure = handler
}

const PUBLIC_AUTH_PATHS = ['/auth/user/login', '/auth/user/sign-up', '/token/token/refresh/']

function isPublicAuthRequest(url?: string): boolean {
  if (!url) return false
  return PUBLIC_AUTH_PATHS.some((path) => url.includes(path))
}

export const apiClient = axios.create({
  baseURL: '/',
  timeout: 15000,
  headers: {
    Accept: 'application/json',
    'Content-Type': 'application/json',
  },
})

let refreshPromise: Promise<string | null> | null = null

export async function refreshAccessToken(): Promise<string | null> {
  const refresh = tokenStorage.getRefresh()
  if (!refresh || isJwtExpired(refresh, 5)) {
    tokenStorage.clear()
    return null
  }

  try {
    const { data } = await axios.post<RefreshTokenResponse>(
      '/token/token/refresh/',
      { refresh },
      { headers: { Accept: 'application/json', 'Content-Type': 'application/json' } },
    )
    tokenStorage.setTokens(
      data.access,
      data.refresh,
      data.access_expiration,
      data.refresh_expiration,
    )
    return data.access
  } catch {
    tokenStorage.clear()
    return null
  }
}

async function getOrStartRefresh(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = refreshAccessToken().finally(() => {
      refreshPromise = null
    })
  }
  return refreshPromise
}

apiClient.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
  if (isPublicAuthRequest(config.url)) {
    return config
  }

  let token = tokenStorage.getAccess()
  if (token && isJwtExpired(token, 30)) {
    token = await getOrStartRefresh()
    if (!token) {
      onAuthFailure?.()
    }
  }

  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

interface RetryableRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as RetryableRequestConfig | undefined
    const status = error.response?.status

    if (
      !originalRequest ||
      status !== 401 ||
      originalRequest._retry ||
      isPublicAuthRequest(originalRequest.url)
    ) {
      return Promise.reject(error)
    }

    originalRequest._retry = true
    const newAccessToken = await getOrStartRefresh()

    if (!newAccessToken) {
      onAuthFailure?.()
      if (window.location.pathname !== '/login') {
        const redirect = encodeURIComponent(window.location.pathname + window.location.search)
        window.location.href = `/login?redirect=${redirect}`
      }
      return Promise.reject(error)
    }

    originalRequest.headers.Authorization = `Bearer ${newAccessToken}`
    return apiClient(originalRequest)
  },
)

function formatErrorObject(obj: Record<string, unknown>): string | null {
  const parts: string[] = []
  for (const [key, val] of Object.entries(obj)) {
    if (Array.isArray(val)) {
      parts.push(`${key}: ${val.map(String).join(', ')}`)
    } else if (typeof val === 'string') {
      parts.push(key === 'non_field_errors' || key === 'detail' ? val : `${key}: ${val}`)
    } else if (val && typeof val === 'object') {
      const nested = formatErrorObject(val as Record<string, unknown>)
      if (nested) parts.push(`${key}: ${nested}`)
    }
  }
  return parts.length > 0 ? parts.join(' | ') : null
}

export function extractApiErrorMessage(error: unknown, fallback = 'Request failed.'): string {
  if (!axios.isAxiosError(error)) {
    return error instanceof Error ? error.message : fallback
  }

  const status = error.response?.status
  const rawData = error.response?.data

  if (!rawData) {
    return status ? `Request failed (${status}): ${error.message}` : error.message || fallback
  }

  if (typeof rawData === 'string') {
    const trimmed = rawData.trim().toLowerCase()
    if (trimmed.startsWith('<!doctype') || trimmed.startsWith('<html')) {
      return status
        ? `Server returned an unexpected HTML error page (HTTP ${status}).`
        : 'Server returned an unexpected HTML error page.'
    }
    return rawData
  }

  const data = rawData as Record<string, unknown>

  if (data.errors && typeof data.errors === 'object') {
    const formatted = formatErrorObject(data.errors as Record<string, unknown>)
    if (formatted) {
      return typeof data.message === 'string' && data.message
        ? `${data.message} (${formatted})`
        : formatted
    }
  }

  if (typeof data.message === 'string' && data.message) {
    return data.message
  }

  if (typeof data.detail === 'string' && data.detail) {
    return data.detail
  }

  const formatted = formatErrorObject(data)
  return formatted ?? fallback
}
