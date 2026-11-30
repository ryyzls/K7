import { createFileRoute } from '@tanstack/react-router'
import { KuotaPage } from '@/features/kuota'

export const Route = createFileRoute('/_authenticated/kuota')({
  component: KuotaPage,
})