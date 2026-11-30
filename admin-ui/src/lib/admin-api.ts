export const TOKEN_KEY = 'cs_admin_token'

export interface AdminUser {
  id: number
  username: string
  nama_lengkap: string
  role_kode: string
  scoped_rs_id?: string | null
  permissions: string[]
}

export function getAdminToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setAdminToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

export function hasPermission(
  user: { permissions?: string[] } | null | undefined,
  perm: string
): boolean {
  return Boolean(user?.permissions?.includes(perm))
}

export async function adminApi<T = unknown>(
  path: string,
  options: Omit<RequestInit, 'body'> & { body?: unknown } = {}
): Promise<T> {
  const token = getAdminToken()
  const headers: Record<string, string> = {
    Accept: 'application/json',
    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  }

  const res = await fetch('/api/admin' + path, {
    ...options,
    headers,
    body: options.body ? JSON.stringify(options.body) : undefined,
  })

  let data: unknown = null
  try {
    data = await res.json()
  } catch {
    // Abaikan jika respons kosong
  }

  if (!res.ok) {
    if (res.status === 401 && token && path !== '/login') {
      setAdminToken(null)
      window.location.href = '/admin/sign-in'
    }
    const errObj = data as { detail?: unknown } | null
    let detail = errObj?.detail
    if (Array.isArray(detail)) {
      detail = detail
        .map((x: { loc?: string[]; msg?: string }) =>
          `${(x.loc || []).slice(1).join('.')}: ${x.msg}`
        )
        .join('; ')
    }
    throw new Error(typeof detail === 'string' ? detail : `HTTP ${res.status}`)
  }

  return data as T
}

export async function downloadAdminCsv(path: string, filename: string) {
  const token = getAdminToken()
  const res = await fetch('/api/admin' + path, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  if (!res.ok) throw new Error(`Gagal mengunduh CSV (HTTP ${res.status})`)
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}