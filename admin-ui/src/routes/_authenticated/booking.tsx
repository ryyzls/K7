import { createFileRoute } from '@tanstack/react-router'
import { BookingPage } from '@/features/booking'

export const Route = createFileRoute('/_authenticated/booking')({
  component: BookingPage,
})