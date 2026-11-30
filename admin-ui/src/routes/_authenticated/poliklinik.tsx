import { createFileRoute } from '@tanstack/react-router'
import { PoliklinikPage } from '@/features/poliklinik'

export const Route = createFileRoute('/_authenticated/poliklinik')({
  component: PoliklinikPage,
})