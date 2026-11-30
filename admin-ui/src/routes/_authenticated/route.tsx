import { createFileRoute, redirect } from '@tanstack/react-router'
import { AuthenticatedLayout } from '@/components/layout/authenticated-layout'
import { adminApi, type AdminUser, getAdminToken } from '@/lib/admin-api'
import { toAuthUser, useAuthStore } from '@/stores/auth-store'

export const Route = createFileRoute('/_authenticated')({
  beforeLoad: async ({ location }) => {
    const token = getAdminToken()
    if (!token) {
      throw redirect({
        to: '/sign-in',
        search: { redirect: location.href },
      })
    }

    const { auth } = useAuthStore.getState()
    if (!auth.user) {
      try {
        const me = await adminApi<AdminUser>('/me')
        auth.setUser(toAuthUser(me))
      } catch {
        auth.reset()
        throw redirect({
          to: '/sign-in',
          search: { redirect: location.href },
        })
      }
    }
  },
  component: AuthenticatedLayout,
})