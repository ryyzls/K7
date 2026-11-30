import { createFileRoute } from '@tanstack/react-router'
import { ReservasiPage } from '@/features/reservasi'

export const Route = createFileRoute('/_authenticated/reservasi')({
  component: ReservasiPage,
})