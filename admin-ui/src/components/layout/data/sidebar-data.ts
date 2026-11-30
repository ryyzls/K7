import {
  Activity,
  BedDouble,
  Building2,
  Calendar,
  FileText,
  Hospital,
  LayoutDashboard,
  MessageSquareCheck,
  UserCheck,
  Users,
} from 'lucide-react'
import { hasPermission } from '@/lib/admin-api'
import { type AuthUser } from '@/stores/auth-store'
import { type NavGroup, type SidebarData } from '../types'

export const sidebarData: SidebarData = {
  user: {
    name: 'Operator CariSehat',
    email: 'staff@carisehat',
    avatar: '',
  },
  teams: [
    {
      name: 'CariSehat Sumut',
      logo: Hospital,
      plan: 'Panel Operasional',
    },
  ],
  navGroups: [
    {
      title: 'Menu Operasional',
      items: [
        { title: 'Ringkasan Operasional', url: '/', icon: LayoutDashboard },
        { title: 'Booking Kamar', url: '/booking', icon: BedDouble },
        { title: 'Kuota & IGD', url: '/kuota', icon: Activity },
        { title: 'Unit Poliklinik', url: '/poliklinik', icon: Building2 },
        { title: 'Jadwal Dokter', url: '/jadwal', icon: Calendar },
        { title: 'Antrean Poliklinik', url: '/reservasi', icon: UserCheck },
        { title: 'Moderasi Ulasan', url: '/ulasan', icon: MessageSquareCheck },
      ],
    },
    {
      title: 'Administrasi Sistem',
      items: [
        { title: 'Pengguna & Hak Akses', url: '/users', icon: Users },
        { title: 'Log Aktivitas', url: '/audit', icon: FileText },
      ],
    },
  ],
}

export function getCariSehatNavGroups(user: AuthUser | null): NavGroup[] {
  const operasionalItems = [
    {
      title: 'Ringkasan Operasional',
      url: '/' as const,
      icon: LayoutDashboard,
      perm: 'dashboard.view',
    },
    {
      title: 'Booking Kamar',
      url: '/booking' as const,
      icon: BedDouble,
      perm: 'booking.read',
    },
    {
      title: 'Kuota & IGD',
      url: '/kuota' as const,
      icon: Activity,
      perm: 'kuota.read',
    },
    {
      title: 'Unit Poliklinik',
      url: '/poliklinik' as const,
      icon: Building2,
      perm: 'poliklinik.read',
    },
    {
      title: 'Jadwal Dokter',
      url: '/jadwal' as const,
      icon: Calendar,
      perm: 'jadwal.read',
    },
    {
      title: 'Antrean Poliklinik',
      url: '/reservasi' as const,
      icon: UserCheck,
      perm: 'reservasi.read',
    },
    {
      title: 'Moderasi Ulasan',
      url: '/ulasan' as const,
      icon: MessageSquareCheck,
      perm: 'ulasan.moderate',
    },
  ]
    .filter((item) => hasPermission(user, item.perm))
    .map(({ perm: _perm, ...rest }) => rest)

  const sistemItems = [
    {
      title: 'Pengguna & Hak Akses',
      url: '/users' as const,
      icon: Users,
      perm: 'user.manage',
    },
    {
      title: 'Log Aktivitas',
      url: '/audit' as const,
      icon: FileText,
      perm: 'audit.read',
    },
  ]
    .filter((item) => hasPermission(user, item.perm))
    .map(({ perm: _perm, ...rest }) => rest)

  const groups: NavGroup[] = []
  if (operasionalItems.length > 0) {
    groups.push({ title: 'Menu Operasional', items: operasionalItems })
  }
  if (sistemItems.length > 0) {
    groups.push({ title: 'Administrasi Sistem', items: sistemItems })
  }
  return groups
}