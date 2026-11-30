import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from '@tanstack/react-router'
import {
  Activity,
  ArrowUpRight,
  BedDouble,
  Building2,
  Calendar,
  FileText,
  Globe,
  LayoutDashboard,
  MessageSquareCheck,
  Search,
  UserCheck,
  Users,
} from 'lucide-react'
import { hasPermission } from '@/lib/admin-api'
import { useAuthStore } from '@/stores/auth-store'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'

interface CommandAction {
  id: string
  label: string
  group: string
  keywords: string
  icon: React.ComponentType<{ className?: string }>
  perm?: string
  to?: string
  externalHref?: string
}

const COMMAND_ACTIONS: CommandAction[] = [
  {
    id: 'dashboard',
    label: 'Ringkasan Operasional & KPI',
    group: 'Navigasi Modul',
    keywords: 'dashboard home statistik grafik okupansi',
    icon: LayoutDashboard,
    perm: 'dashboard.view',
    to: '/',
  },
  {
    id: 'booking',
    label: 'Booking Kamar Rawat Inap',
    group: 'Navigasi Modul',
    keywords: 'kamar pasien vip kelas 1 2 3 icu',
    icon: BedDouble,
    perm: 'booking.read',
    to: '/booking',
  },
  {
    id: 'kuota',
    label: 'Kuota Bed & Status Siaga IGD',
    group: 'Navigasi Modul',
    keywords: 'igd darurat kapasitas bed penuh siaga',
    icon: Activity,
    perm: 'kuota.read',
    to: '/kuota',
  },
  {
    id: 'poliklinik',
    label: 'Unit Poliklinik Rawat Jalan',
    group: 'Navigasi Modul',
    keywords: 'poli ruangan jam operasional spesialisasi',
    icon: Building2,
    perm: 'poliklinik.read',
    to: '/poliklinik',
  },
  {
    id: 'jadwal',
    label: 'Jadwal Praktik Dokter',
    group: 'Navigasi Modul',
    keywords: 'dokter sesi hari praktik kuota',
    icon: Calendar,
    perm: 'jadwal.read',
    to: '/jadwal',
  },
  {
    id: 'reservasi',
    label: 'Antrean & Reservasi Poliklinik',
    group: 'Navigasi Modul',
    keywords: 'tiket antrean check-in kedaluwarsa',
    icon: UserCheck,
    perm: 'reservasi.read',
    to: '/reservasi',
  },
  {
    id: 'ulasan',
    label: 'Moderasi Ulasan Pasien',
    group: 'Navigasi Modul',
    keywords: 'rating komentar review setujui tolak',
    icon: MessageSquareCheck,
    perm: 'ulasan.moderate',
    to: '/ulasan',
  },
  {
    id: 'users',
    label: 'Pengguna, Staf & Hak Akses RBAC',
    group: 'Administrasi Sistem',
    keywords: 'operator role permission superadmin pasien',
    icon: Users,
    perm: 'user.manage',
    to: '/users',
  },
  {
    id: 'audit',
    label: 'Log Aktivitas & 1-Click Rollback',
    group: 'Administrasi Sistem',
    keywords: 'audit trigger rollback json pemulihan',
    icon: FileText,
    perm: 'audit.read',
    to: '/audit',
  },
  {
    id: 'portal',
    label: 'Buka Portal Publik CariSehat',
    group: 'Tautan Eksternal',
    keywords: 'frontend publik peta rs pasien',
    icon: Globe,
    externalHref: '/',
  },
]

export function CommandMenu() {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const navigate = useNavigate()
  const { auth } = useAuthStore()

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setOpen((prev) => !prev)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    return COMMAND_ACTIONS.filter((item) => {
      if (item.perm && !hasPermission(auth.user, item.perm)) return false
      if (!q) return true
      return (
        item.label.toLowerCase().includes(q) ||
        item.group.toLowerCase().includes(q) ||
        item.keywords.toLowerCase().includes(q)
      )
    })
  }, [query, auth.user])

  const handleSelect = (item: CommandAction) => {
    setOpen(false)
    setQuery('')
    if (item.externalHref) {
      window.open(item.externalHref, '_blank', 'noopener,noreferrer')
      return
    }
    if (item.to) {
      navigate({ to: item.to as '/' })
    }
  }

  return (
    <>
      <Button
        type='button'
        variant='outline'
        size='sm'
        onClick={() => setOpen(true)}
        className='hidden h-8 w-56 justify-between border-border/80 bg-background/70 px-2.5 text-xs font-normal text-muted-foreground hover:bg-accent/50 md:inline-flex lg:w-64'
      >
        <span className='inline-flex items-center gap-2'>
          <Search className='h-3.5 w-3.5' />
          <span>Lompat ke modul...</span>
        </span>
        <kbd className='pointer-events-none rounded border bg-muted px-1.5 py-0.5 font-mono text-[10px] font-medium text-muted-foreground'>
          Ctrl K
        </kbd>
      </Button>

      <Dialog
        open={open}
        onOpenChange={(next) => {
          setOpen(next)
          if (!next) setQuery('')
        }}
      >
        <DialogContent className='overflow-hidden p-0 sm:max-w-lg'>
          <DialogHeader className='sr-only'>
            <DialogTitle>Navigasi Cepat CariSehat</DialogTitle>
            <DialogDescription>
              Cari dan buka modul operasional CariSehat
            </DialogDescription>
          </DialogHeader>
          <div className='flex items-center border-b px-3'>
            <Search className='mr-2 h-4 w-4 shrink-0 text-muted-foreground' />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder='Ketik nama modul, contoh: IGD, Booking, Audit...'
              className='h-11 border-0 bg-transparent px-0 text-sm shadow-none focus-visible:ring-0'
              autoFocus
            />
          </div>
          <div className='max-h-80 overflow-y-auto p-2'>
            {filtered.length === 0 ? (
              <div className='py-8 text-center text-xs text-muted-foreground'>
                Tidak ada modul yang cocok dengan pencarian Anda.
              </div>
            ) : (
              <div className='space-y-1'>
                {filtered.map((item) => {
                  const Icon = item.icon
                  return (
                    <button
                      key={item.id}
                      type='button'
                      onClick={() => handleSelect(item)}
                      className='flex w-full items-center justify-between rounded-md px-2.5 py-2 text-left text-sm transition-colors hover:bg-accent hover:text-accent-foreground'
                    >
                      <span className='flex items-center gap-2.5'>
                        <span className='flex h-7 w-7 items-center justify-center rounded-md border bg-background text-primary'>
                          <Icon className='h-3.5 w-3.5' />
                        </span>
                        <span>
                          <span className='block font-medium'>
                            {item.label}
                          </span>
                          <span className='block text-[11px] text-muted-foreground'>
                            {item.group}
                          </span>
                        </span>
                      </span>
                      <ArrowUpRight className='h-3.5 w-3.5 text-muted-foreground' />
                    </button>
                  )
                })}
              </div>
            )}
          </div>
        </DialogContent>
      </Dialog>
    </>
  )
}