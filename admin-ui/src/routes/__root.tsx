import { useEffect } from 'react'
import { type QueryClient } from '@tanstack/react-query'
import {
  createRootRouteWithContext,
  Outlet,
  useRouterState,
} from '@tanstack/react-router'
import { ReactQueryDevtools } from '@tanstack/react-query-devtools'
import { TanStackRouterDevtools } from '@tanstack/react-router-devtools'
import { Toaster } from '@/components/ui/sonner'
import { NavigationProgress } from '@/components/navigation-progress'
import { GeneralError } from '@/features/errors/general-error'
import { NotFoundError } from '@/features/errors/not-found-error'

function getAdminPageTitle(pathname: string): string {
  const clean = pathname.replace(/^\/admin/, '').replace(/\/+$/, '') || '/'
  if (clean === '/booking') return 'Booking Kamar Admin CariSehat'
  if (clean === '/kuota') return 'Kuota IGD Admin CariSehat'
  if (clean === '/poliklinik') return 'Unit Poliklinik Admin CariSehat'
  if (clean === '/jadwal') return 'Jadwal Dokter Admin CariSehat'
  if (clean === '/reservasi') return 'Antrean Poliklinik Admin CariSehat'
  if (clean === '/ulasan') return 'Moderasi Ulasan Admin CariSehat'
  if (clean.startsWith('/users')) return 'Pengguna Admin CariSehat'
  if (clean === '/audit') return 'Log Aktivitas Admin CariSehat'
  return 'Admin CariSehat'
}

function RootLayout() {
  const pathname = useRouterState({ select: (s) => s.location.pathname })

  useEffect(() => {
    document.title = getAdminPageTitle(pathname)
  }, [pathname])

  return (
    <>
      <NavigationProgress />
      <Outlet />
      <Toaster duration={5000} />
      {import.meta.env.MODE === 'development' && (
        <>
          <ReactQueryDevtools buttonPosition='bottom-left' />
          <TanStackRouterDevtools position='bottom-right' />
        </>
      )}
    </>
  )
}

export const Route = createRootRouteWithContext<{
  queryClient: QueryClient
}>()({
  component: RootLayout,
  notFoundComponent: NotFoundError,
  errorComponent: GeneralError,
})
