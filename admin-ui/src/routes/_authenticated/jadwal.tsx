import { createFileRoute } from '@tanstack/react-router'
import { JadwalPage } from '@/features/jadwal'

export const Route = createFileRoute('/_authenticated/jadwal')({
  component: JadwalPage,
})