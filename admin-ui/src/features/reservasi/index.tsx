import { useCallback, useEffect, useState } from 'react'
import {
  CheckCircle2,
  ClockAlert,
  Copy,
  RefreshCw,
  Search,
  Trash2,
  XCircle,
} from 'lucide-react'
import { toast } from 'sonner'
import { adminApi, hasPermission } from '@/lib/admin-api'
import { buildQuery, useHospitals } from '@/lib/admin-helpers'
import { useAuthStore } from '@/stores/auth-store'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { ConfirmDialog } from '@/components/confirm-dialog'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import {
  PageSizeSelect,
  ServerPagination,
} from '@/components/server-pagination'
import { ThemeSwitch } from '@/components/theme-switch'

interface ReservasiItem {
  id: number
  kode_reservasi: string
  rs_id: string
  nama_rs?: string
  nama_pasien: string
  no_telp: string
  tanggal: string
  keluhan?: string | null
  status: 'menunggu' | 'dikonfirmasi' | 'selesai' | 'dibatalkan'
  nama_dokter: string
  spesialisasi: string
  jam_mulai: string
  jam_selesai: string
}

function ReservasiBadge({ status }: { status: string }) {
  if (status === 'selesai') {
    return (
      <Badge className='bg-emerald-600 text-white hover:bg-emerald-600'>
        selesai
      </Badge>
    )
  }
  if (status === 'dikonfirmasi') {
    return <Badge variant='default'>dikonfirmasi</Badge>
  }
  if (status === 'dibatalkan') {
    return <Badge variant='destructive'>dibatalkan</Badge>
  }
  return (
    <Badge
      variant='secondary'
      className='bg-amber-500/15 text-amber-700 dark:text-amber-300'
    >
      menunggu
    </Badge>
  )
}

export function ReservasiPage() {
  const { auth } = useAuthStore()
  const canWrite = hasPermission(auth.user, 'reservasi.write')
  const { rsMap } = useHospitals()

  const [items, setItems] = useState<ReservasiItem[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)

  const [page, setPage] = useState(1)
  const [limit, setLimit] = useState(10)
  const [status, setStatus] = useState('')
  const [searchInput, setSearchInput] = useState('')
  const [q, setQ] = useState('')

  const [confirmState, setConfirmState] = useState<{
    open: boolean
    title: string
    desc: string
    confirmText: string
    destructive: boolean
    action: () => Promise<void>
  }>({
    open: false,
    title: '',
    desc: '',
    confirmText: 'Lanjutkan',
    destructive: false,
    action: async () => {},
  })

  useEffect(() => {
    const t = setTimeout(() => {
      setQ(searchInput.trim())
      setPage(1)
    }, 350)
    return () => clearTimeout(t)
  }, [searchInput])

  const loadReservasi = useCallback(async () => {
    setLoading(true)
    try {
      const offset = (page - 1) * limit
      const res = await adminApi<{ total: number; items: ReservasiItem[] }>(
        `/reservasi?${buildQuery({ limit, offset, status, q })}`
      )
      const list = res.items || []
      const nextTotal = Number(res.total) || 0
      if (page > 1 && list.length === 0 && nextTotal > 0) {
        setPage(Math.max(1, Math.ceil(nextTotal / limit)))
        return
      }
      setItems(list)
      setTotal(nextTotal)
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memuat antrean poliklinik'
      )
    } finally {
      setLoading(false)
    }
  }, [page, limit, status, q])

  useEffect(() => {
    loadReservasi()
  }, [loadReservasi])

  const updateStatus = async (id: number, nextStatus: string) => {
    try {
      await adminApi(`/reservasi/${id}`, {
        method: 'PUT',
        body: { status: nextStatus },
      })
      toast.success(`Status reservasi diubah ke ${nextStatus}`)
      loadReservasi()
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memperbarui status'
      )
    }
  }

  return (
    <>
      <Header fixed>
        <div className='flex items-center gap-2 text-sm font-medium'>
          <span>CariSehat</span>
          <span className='text-muted-foreground'>/</span>
          <span className='text-muted-foreground'>Antrean Poliklinik</span>
        </div>
        <div className='ms-auto flex items-center space-x-4'>
          <ThemeSwitch />
          <ProfileDropdown />
        </div>
      </Header>

      <Main>
        <div className='mb-4 flex flex-wrap items-center justify-between gap-3'>
          <div>
            <h1 className='text-2xl font-bold tracking-tight'>
              Antrean & Reservasi Poliklinik
            </h1>
            <p className='text-sm text-muted-foreground'>
              Check-in tiket konsultasi poliklinik, penyelesaian kunjungan, dan
              penutupan antrean kedaluwarsa
            </p>
          </div>
          <div className='flex flex-wrap items-center gap-2'>
            {canWrite && (
              <Button
                variant='outline'
                size='sm'
                onClick={() =>
                  setConfirmState({
                    open: true,
                    title: 'Tutup antrean kedaluwarsa',
                    desc: 'Tutup otomatis seluruh tiket antrean poliklinik yang telah melewati tanggal kunjungan?',
                    confirmText: 'Tutup antrean',
                    destructive: false,
                    action: async () => {
                      const res = await adminApi<{ message?: string }>(
                        '/reservasi/tutup-kedaluwarsa',
                        { method: 'POST' }
                      )
                      toast.success(
                        res.message || 'Antrean kedaluwarsa ditutup'
                      )
                      loadReservasi()
                    },
                  })
                }
              >
                <ClockAlert className='mr-2 h-4 w-4' />
                Tutup kedaluwarsa
              </Button>
            )}
            <Button
              variant='outline'
              size='sm'
              onClick={loadReservasi}
              disabled={loading}
            >
              <RefreshCw
                className={`mr-2 h-4 w-4 ${loading ? 'animate-spin' : ''}`}
              />
              Muat ulang
            </Button>
          </div>
        </div>

        <div className='mb-4 flex flex-wrap items-center justify-between gap-3'>
          <div className='grid flex-1 gap-3 sm:grid-cols-3'>
            <div className='relative sm:col-span-2'>
              <Search className='pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground' />
              <Input
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder='Cari nama pasien, kode reservasi, atau nomor telepon...'
                className='pl-9'
              />
            </div>
            <Select
              value={status || 'all'}
              onValueChange={(v) => {
                setStatus(v === 'all' ? '' : v)
                setPage(1)
              }}
            >
              <SelectTrigger>
                <SelectValue placeholder='Semua status' />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value='all'>Semua status</SelectItem>
                <SelectItem value='menunggu'>Menunggu</SelectItem>
                <SelectItem value='dikonfirmasi'>Dikonfirmasi</SelectItem>
                <SelectItem value='selesai'>Selesai</SelectItem>
                <SelectItem value='dibatalkan'>Dibatalkan</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <PageSizeSelect
            value={limit}
            onChange={(nextLimit) => {
              setLimit(nextLimit)
              setPage(1)
            }}
          />
        </div>

        <Card className='overflow-hidden p-0'>
          <CardContent className='p-0'>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Kode Tiket</TableHead>
                  <TableHead>Pasien</TableHead>
                  <TableHead>Rumah Sakit & Dokter</TableHead>
                  <TableHead>Tanggal Kunjungan</TableHead>
                  <TableHead>Keluhan</TableHead>
                  <TableHead>Status</TableHead>
                  {canWrite && <TableHead className='text-right'>Aksi</TableHead>}
                </TableRow>
              </TableHeader>
              <TableBody>
                {items.length === 0 ? (
                  <TableRow>
                    <TableCell
                      colSpan={canWrite ? 7 : 6}
                      className='h-24 text-center text-muted-foreground'
                    >
                      {loading
                        ? 'Memuat data antrean...'
                        : 'Tidak ada antrean poliklinik ditemukan'}
                    </TableCell>
                  </TableRow>
                ) : (
                  items.map((r) => (
                    <TableRow key={r.id}>
                      <TableCell className='align-top whitespace-nowrap'>
                        <Button
                          variant='outline'
                          size='sm'
                          className='h-7 px-2 font-mono text-xs font-semibold whitespace-nowrap'
                          onClick={() => {
                            navigator.clipboard?.writeText(r.kode_reservasi)
                            toast.success(`Kode ${r.kode_reservasi} disalin`)
                          }}
                        >
                          <Copy className='mr-1.5 h-3 w-3' />
                          {r.kode_reservasi}
                        </Button>
                      </TableCell>
                      <TableCell className='align-top whitespace-nowrap'>
                        <div className='font-semibold text-foreground'>
                          {r.nama_pasien}
                        </div>
                        <div className='font-mono text-[12.5px] text-muted-foreground'>
                          {r.no_telp}
                        </div>
                      </TableCell>
                      <TableCell className='min-w-[180px] max-w-[260px] align-top whitespace-normal break-words'>
                        <div className='font-semibold text-foreground'>
                          {r.nama_rs || rsMap[r.rs_id] || r.rs_id}
                        </div>
                        <div className='text-[12.5px] leading-snug text-muted-foreground'>
                          {r.nama_dokter} ({r.spesialisasi})
                        </div>
                      </TableCell>
                      <TableCell className='align-top font-mono text-[12.5px] whitespace-nowrap'>
                        <div className='font-medium text-foreground'>
                          {r.tanggal}
                        </div>
                        <div className='text-muted-foreground'>
                          {r.jam_mulai} – {r.jam_selesai}
                        </div>
                      </TableCell>
                      <TableCell className='max-w-[200px] align-top whitespace-normal break-words text-[13px] leading-snug text-foreground/90'>
                        {r.keluhan || '-'}
                      </TableCell>
                      <TableCell className='align-top whitespace-nowrap'>
                        <ReservasiBadge status={r.status} />
                      </TableCell>
                      {canWrite && (
                        <TableCell className='align-top text-right whitespace-nowrap'>
                          <div className='inline-flex flex-nowrap items-center justify-end gap-1.5 whitespace-nowrap'>
                            {r.status === 'menunggu' && (
                              <Button
                                size='sm'
                                className='h-7 px-2.5 text-xs whitespace-nowrap'
                                onClick={() =>
                                  updateStatus(r.id, 'dikonfirmasi')
                                }
                              >
                                <CheckCircle2 className='mr-1 h-3.5 w-3.5' />
                                Konfirmasi
                              </Button>
                            )}
                            {r.status === 'dikonfirmasi' && (
                              <Button
                                size='sm'
                                className='h-7 bg-emerald-600 px-2.5 text-xs text-white whitespace-nowrap hover:bg-emerald-700'
                                onClick={() => updateStatus(r.id, 'selesai')}
                              >
                                Selesai
                              </Button>
                            )}
                            {r.status !== 'dibatalkan' &&
                              r.status !== 'selesai' && (
                                <Button
                                  variant='outline'
                                  size='sm'
                                  className='h-7 px-2 text-xs whitespace-nowrap'
                                  onClick={() =>
                                    updateStatus(r.id, 'dibatalkan')
                                  }
                                >
                                  <XCircle className='mr-1 h-3.5 w-3.5' />
                                  Batal
                                </Button>
                              )}
                            <Button
                              variant='destructive'
                              size='sm'
                              className='h-7 px-2 text-xs whitespace-nowrap'
                              onClick={() =>
                                setConfirmState({
                                  open: true,
                                  title: 'Hapus antrean',
                                  desc: `Hapus data reservasi ${r.kode_reservasi} atas nama ${r.nama_pasien}?`,
                                  confirmText: 'Hapus',
                                  destructive: true,
                                  action: async () => {
                                    await adminApi(`/reservasi/${r.id}`, {
                                      method: 'DELETE',
                                    })
                                    toast.success('Reservasi dihapus')
                                    loadReservasi()
                                  },
                                })
                              }
                            >
                              <Trash2 className='h-3.5 w-3.5' />
                            </Button>
                          </div>
                        </TableCell>
                      )}
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>

            <ServerPagination
              total={total}
              page={page}
              limit={limit}
              onPageChange={setPage}
              onLimitChange={(nextLimit) => {
                setLimit(nextLimit)
                setPage(1)
              }}
            />
          </CardContent>
        </Card>

        <ConfirmDialog
          open={confirmState.open}
          onOpenChange={(open) =>
            setConfirmState((prev) => ({ ...prev, open }))
          }
          title={confirmState.title}
          desc={confirmState.desc}
          confirmText={confirmState.confirmText}
          destructive={confirmState.destructive}
          handleConfirm={async () => {
            try {
              await confirmState.action()
            } catch (err) {
              toast.error(
                err instanceof Error ? err.message : 'Tindakan gagal dijalankan'
              )
            } finally {
              setConfirmState((prev) => ({ ...prev, open: false }))
            }
          }}
        />
      </Main>
    </>
  )
}