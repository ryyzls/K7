import { createFileRoute } from '@tanstack/react-router'
import { UlasanPage } from '@/features/ulasan'

export const Route = createFileRoute('/_authenticated/ulasan')({
  component: UlasanPage,
})