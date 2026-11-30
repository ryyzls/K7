import { create } from 'zustand'
import { getCookie, setCookie, removeCookie } from '@/lib/cookies'
import { type AdminUser, getAdminToken, setAdminToken } from '@/lib/admin-api'

const ACCESS_TOKEN = 'cs_admin_token'

export interface AuthUser {
  id?: number
  username?: string
  nama_lengkap?: string
  role_kode?: string
  scoped_rs_id?: string | null
  permissions?: string[]
  accountNo: string
  email: string
  role: string[]
  exp: number
}

export function toAuthUser(u: AdminUser): AuthUser {
  return {
    id: u.id,
    username: u.username,
    nama_lengkap: u.nama_lengkap,
    role_kode: u.role_kode,
    scoped_rs_id: u.scoped_rs_id ?? null,
    permissions: u.permissions || [],
    accountNo: u.username,
    email: `${u.role_kode} · ${u.username}`,
    role: [u.role_kode],
    exp: Date.now() + 24 * 60 * 60 * 1000,
  }
}

interface AuthState {
  auth: {
    user: AuthUser | null
    setUser: (user: AuthUser | null) => void
    accessToken: string
    setAccessToken: (accessToken: string) => void
    resetAccessToken: () => void
    reset: () => void
  }
}

export const useAuthStore = create<AuthState>()((set) => {
  const localToken = getAdminToken()
  const cookieState = getCookie(ACCESS_TOKEN)
  const initToken = localToken || (cookieState ? JSON.parse(cookieState) : '')
  return {
    auth: {
      user: null,
      setUser: (user) =>
        set((state) => ({ ...state, auth: { ...state.auth, user } })),
      accessToken: initToken,
      setAccessToken: (accessToken) =>
        set((state) => {
          setAdminToken(accessToken)
          setCookie(ACCESS_TOKEN, JSON.stringify(accessToken))
          return { ...state, auth: { ...state.auth, accessToken } }
        }),
      resetAccessToken: () =>
        set((state) => {
          setAdminToken(null)
          removeCookie(ACCESS_TOKEN)
          return { ...state, auth: { ...state.auth, accessToken: '' } }
        }),
      reset: () =>
        set((state) => {
          setAdminToken(null)
          removeCookie(ACCESS_TOKEN)
          return {
            ...state,
            auth: { ...state.auth, user: null, accessToken: '' },
          }
        }),
    },
  }
})