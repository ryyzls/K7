import { useEffect, useState } from 'react'
import { adminApi } from '@/lib/admin-api'

export interface HospitalOption {
  id: string
  nama: string
}

export const ROOMS = ['VIP', 'Kelas I', 'Kelas II', 'Kelas III', 'ICU'] as const
export const HARI = [
  '',
  'Senin',
  'Selasa',
  'Rabu',
  'Kamis',
  'Jumat',
  'Sabtu',
  'Minggu',
] as const

export function buildQuery(
  params: Record<string, string | number | boolean | null | undefined>
): string {
  const sp = new URLSearchParams()
  for (const [k, v] of Object.entries(params)) {
    if (v !== '' && v !== null && v !== undefined) {
      sp.set(k, String(v))
    }
  }
  return sp.toString()
}

export function formatDateTime(v?: string | null): string {
  if (!v) return '-'
  const d = new Date(v)
  if (Number.isNaN(d.getTime())) return String(v)
  return d.toLocaleString('id-ID', {
    dateStyle: 'medium',
    timeStyle: 'short',
  })
}

let cachedHospitals: HospitalOption[] | null = null

export function useHospitals() {
  const [hospitals, setHospitals] = useState<HospitalOption[]>(
    cachedHospitals || []
  )
  const [rsMap, setRsMap] = useState<Record<string, string>>(() =>
    Object.fromEntries((cachedHospitals || []).map((h) => [h.id, h.nama]))
  )

  useEffect(() => {
    if (cachedHospitals) return
    let active = true
    adminApi<HospitalOption[]>('/hospitals')
      .then((list) => {
        if (!active) return
        cachedHospitals = list || []
        setHospitals(cachedHospitals)
        setRsMap(
          Object.fromEntries(cachedHospitals.map((h) => [h.id, h.nama]))
        )
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

  return { hospitals, rsMap }
}