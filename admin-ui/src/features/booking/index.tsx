import { useCallback, useEffect, useState } from 'react'
import {
  CalendarCheck,
  CheckCircle2,
  Copy,
  Pencil,
  Plus,
  RefreshCw,
  Search,
  Trash2,
  XCircle,
} from 'lucide-react'
import { toast } from 'sonner'
import { adminApi, hasPermission } from '@/lib/admin-api'
import {
  buildQuery,
  formatDateTime,
  ROOMS,
  useHospitals,
} from '@/lib/admin-helpers'
import { useAuthStore } from '@/stores/auth-store'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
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
import { Textarea } from '@/components/ui/textarea'
import { ConfirmDialog } from '@/components/confirm-dialog'
import { HospitalSelect } from '@/components/hospital-select'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import {
  PageSizeSelect,
  ServerPagination,
} from '@/components/server-pagination'
import { ThemeSwitch } from '@/components/theme-switch'

interface BookingItem {
  id: number
  kode_booking: string
  kode_rs: string
  nama_rs?: string
  nama_pasien: string
  no_telp: string
  jenis_kamar: string
  tanggal_masuk: string
  tanggal_keluar?: string | null
  status: 'menunggu' | 'dikonfirmasi' | 'dibatalkan'
  catatan?: string | null
  created_at?: string
}

interface BookingResponse {
  total: number
  items: BookingItem[]
}

function BookingStatusBadge({ status }: { status: string }) {
  if (status === 'dikonfirmasi') {
    return (
      <Badge className='bg-emerald-600 text-white hover:bg-emerald-600'>
        dikonfirmasi
      </Badge>
    )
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

export function BookingPage() {
  const { auth } = useAuthStore()
  const canWrite = hasPermission(auth.user, 'booking.write')
  const canDelete = hasPermission(auth.user, 'booking.delete')
  const { hospitals, rsMap } = useHospitals()

  const [items, setItems] = useState<BookingItem[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)

  const [page, setPage] = useState(1)
  const [limit, setLimit] = useState(10)
  const [status, setStatus] = useState('')
  const [kodeRs, setKodeRs] = useState('')
  const [searchInput, setSearchInput] = useState('')
  const [q, setQ] = useState('')
  const [todayOnly, setTodayOnly] = useState(false)

  // Form Create/Edit Dialog
  const [formOpen, setFormOpen] = useState(false)
  const [editing, setEditing] = useState<BookingItem | null>(null)
  const [saving, setSaving] = useState(false)
  const [fKodeRs, setFKodeRs] = useState('')
  const [fNamaPasien, setFNamaPasien] = useState('')
  const [fNoTelp, setFNoTelp] = useState('')
  const [fJenisKamar, setFJenisKamar] = useState<string>('Kelas III')
  const [fStatus, setFStatus] = useState<string>('menunggu')
  const [fTglMasuk, setFTglMasuk] = useState('')
  const [fTglKeluar, setFTglKeluar] = useState('')
  const [fCatatan, setFCatatan] = useState('')

  // Confirm Action Dialog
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
    confirmText: 'Konfirmasi',
    destructive: false,
    action: async () => {},
  })

  useEffect(() => {
    const timer = setTimeout(() => {
      setQ(searchInput.trim())
      setPage(1)
    }, 350)
    return () => clearTimeout(timer)
  }, [searchInput])

  const loadBookings = useCallback(async () => {
    setLoading(true)
    try {
      const offset = (page - 1) * limit
      const query = buildQuery({
        limit,
        offset,
        status,
        kode_rs: kodeRs,
        q,
      })
      const res = await adminApi<BookingResponse>(`/bookings?${query}`)
      const nextTotal = Number(res.total) || 0
      if (page > 1 && (!res.items || res.items.length === 0) && nextTotal > 0) {
        setPage(Math.max(1, Math.ceil(nextTotal / limit)))
        return
      }
      setItems(res.items || [])
      setTotal(nextTotal)
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memuat data booking kamar'
      )
    } finally {
      setLoading(false)
    }
  }, [page, limit, status, kodeRs, q])

  useEffect(() => {
    loadBookings()
  }, [loadBookings])

  const todayStr = new Date().toISOString().slice(0, 10)
  const visibleItems = todayOnly
    ? items.filter((r) => String(r.tanggal_masuk || '').startsWith(todayStr))
    : items

  const openCreate = () => {
    setEditing(null)
    setFKodeRs(hospitals[0]?.id || '')
    setFNamaPasien('')
    setFNoTelp('')
    setFJenisKamar('Kelas III')
    setFStatus('menunggu')
    setFTglMasuk(todayStr)
    setFTglKeluar('')
    setFCatatan('')
    setFormOpen(true)
  }

  const openEdit = (r: BookingItem) => {
    setEditing(r)
    setFKodeRs(r.kode_rs)
    setFNamaPasien(r.nama_pasien)
    setFNoTelp(r.no_telp)
    setFJenisKamar(r.jenis_kamar || 'Kelas III')
    setFStatus(r.status || 'menunggu')
    setFTglMasuk(r.tanggal_masuk || '')
    setFTglKeluar(r.tanggal_keluar || '')
    setFCatatan(r.catatan || '')
    setFormOpen(true)
  }

  const handleSaveForm = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!fKodeRs || !fTglMasuk) {
      toast.error('Rumah sakit dan tanggal masuk wajib diisi')
      return
    }
    setSaving(true)
    try {
      if (editing) {
        await adminApi(`/bookings/${editing.id}`, {
          method: 'PUT',
          body: {
            kode_rs: fKodeRs,
            jenis_kamar: fJenisKamar,
            tanggal_masuk: fTglMasuk,
            tanggal_keluar: fTglKeluar.trim() === '' ? null : fTglKeluar.trim(),
            status: fStatus,
          },
        })
        toast.success('Booking kamar diperbarui')
      } else {
        await adminApi('/bookings', {
          method: 'POST',
          body: {
            kode_rs: fKodeRs,
            nama_pasien: fNamaPasien.trim(),
            no_telp: fNoTelp.trim(),
            jenis_kamar: fJenisKamar,
            status: fStatus,
            tanggal_masuk: fTglMasuk,
            tanggal_keluar: fTglKeluar.trim() === '' ? null : fTglKeluar.trim(),
            catatan: fCatatan.trim() === '' ? null : fCatatan.trim(),
          },
        })
        toast.success('Booking kamar berhasil dibuat')
      }
      setFormOpen(false)
      loadBookings()
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal menyimpan booking kamar'
      )
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <Header fixed>
        <div className='flex items-center gap-2 text-sm font-medium'>
          <span>CariSehat</span>
          <span className='text-muted-foreground'>/</span>
          <span className='text-muted-foreground'>Booking Kamar</span>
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
              Booking Kamar Rawat Inap
            </h1>
            <p className='text-sm text-muted-foreground'>
              Verifikasi pemesanan kamar dan sinkronisasi status pasien
            </p>
          </div>
          <div className='flex flex-wrap items-center gap-2'>
            <Button
              variant={todayOnly ? 'default' : 'outline'}
              size='sm'
              onClick={() => {
                setTodayOnly((v) => !v)
                setPage(1)
              }}
            >
              <CalendarCheck className='mr-2 h-4 w-4' />
              Masuk hari ini
            </Button>
            <Button
              variant='outline'
              size='sm'
              onClick={loadBookings}
              disabled={loading}
            >
              <RefreshCw
                className={`mr-2 h-4 w-4 ${loading ? 'animate-spin' : ''}`}
              />
              Muat ulang
            </Button>
            {canWrite && (
              <Button size='sm' onClick={openCreate}>
                <Plus className='mr-2 h-4 w-4' />
                Tambah booking
              </Button>
            )}
          </div>
        </div>

        {/* Filter Bar */}
        <div className='mb-4 flex flex-wrap items-center justify-between gap-3'>
          <div className='grid flex-1 gap-3 sm:grid-cols-2 lg:grid-cols-4'>
            <div className='relative lg:col-span-2'>
              <Search className='pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground' />
              <Input
                value={searchInput}
                onChange={(e) => setSearchInput(e.target.value)}
                placeholder='Cari nama pasien, kode booking, atau telepon...'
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
                <SelectItem value='dibatalkan'>Dibatalkan</SelectItem>
              </SelectContent>
            </Select>
            <HospitalSelect
              hospitals={hospitals}
              value={kodeRs}
              allowClear
              placeholder='Filter rumah sakit...'
              onChange={(val) => {
                setKodeRs(val)
                setPage(1)
              }}
            />
          </div>
          <PageSizeSelect
            value={limit}
            onChange={(nextLimit) => {
              setLimit(nextLimit)
              setPage(1)
            }}
          />
        </div>

        {/* Tabel Booking */}
        <Card className='overflow-hidden p-0'>
          <CardContent className='p-0'>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Kode</TableHead>
                  <TableHead>Rumah Sakit</TableHead>
                  <TableHead>Pasien</TableHead>
                  <TableHead>Kelas Kamar</TableHead>
                  <TableHead>Masuk – Keluar</TableHead>
                  <TableHead>Status</TableHead>
                  {canWrite && <TableHead className='text-right'>Aksi</TableHead>}
                </TableRow>
              </TableHeader>
              <TableBody>
                {visibleItems.length === 0 ? (
                  <TableRow>
                    <TableCell
                      colSpan={canWrite ? 7 : 6}
                      className='h-24 text-center text-muted-foreground'
                    >
                      {loading
                        ? 'Memuat data booking...'
                        : 'Tidak ada booking yang cocok'}
                    </TableCell>
                  </TableRow>
                ) : (
                  visibleItems.map((r) => (
                    <TableRow key={r.id}>
                      <TableCell className='align-top whitespace-nowrap'>
                        <Button
                          variant='outline'
                          size='sm'
                          className='h-7 px-2 font-mono text-xs font-semibold whitespace-nowrap'
                          onClick={() => {
                            navigator.clipboard?.writeText(r.kode_booking)
                            toast.success(`Kode ${r.kode_booking} disalin`)
                          }}
                        >
                          <Copy className='mr-1.5 h-3 w-3' />
                          {r.kode_booking}
                        </Button>
                        <div className='mt-1 text-[12.5px] text-muted-foreground'>
                          {formatDateTime(r.created_at)}
                        </div>
                      </TableCell>
                      <TableCell className='min-w-[160px] max-w-[240px] align-top whitespace-normal break-words'>
                        <div className='font-semibold text-foreground'>
                          {r.nama_rs || rsMap[r.kode_rs] || r.kode_rs}
                        </div>
                        <div className='font-mono text-[12.5px] text-muted-foreground'>
                          {r.kode_rs}
                        </div>
                      </TableCell>
                      <TableCell className='align-top whitespace-nowrap'>
                        <div className='font-semibold text-foreground'>
                          {r.nama_pasien}
                        </div>
                        <div className='font-mono text-[12.5px] text-muted-foreground'>
                          {r.no_telp}
                        </div>
                      </TableCell>
                      <TableCell className='align-top whitespace-nowrap font-medium'>
                        {r.jenis_kamar}
                      </TableCell>
                      <TableCell className='align-top font-mono text-[12.5px] whitespace-nowrap'>
                        <div className='font-medium text-foreground'>
                          {r.tanggal_masuk}
                        </div>
                        <div className='text-muted-foreground'>
                          {r.tanggal_keluar || 'Belum ditentukan'}
                        </div>
                      </TableCell>
                      <TableCell className='align-top whitespace-nowrap'>
                        <BookingStatusBadge status={r.status} />
                      </TableCell>
                      {canWrite && (
                        <TableCell className='align-top text-right whitespace-nowrap'>
                          <div className='inline-flex flex-nowrap items-center justify-end gap-1.5 whitespace-nowrap'>
                            {r.status === 'menunggu' && (
                              <Button
                                size='sm'
                                className='h-7 px-2.5 text-xs'
                                onClick={() =>
                                  setConfirmState({
                                    open: true,
                                    title: 'Konfirmasi booking',
                                    desc: `Konfirmasi pemesanan kamar untuk ${r.nama_pasien} (${r.kode_booking})?`,
                                    confirmText: 'Ya, konfirmasi',
                                    destructive: false,
                                    action: async () => {
                                      await adminApi(`/bookings/${r.id}`, {
                                        method: 'PUT',
                                        body: { status: 'dikonfirmasi' },
                                      })
                                      toast.success('Booking dikonfirmasi')
                                      loadBookings()
                                    },
                                  })
                                }
                              >
                                <CheckCircle2 className='mr-1 h-3.5 w-3.5' />
                                Konfirmasi
                              </Button>
                            )}
                            {r.status !== 'dibatalkan' && (
                              <Button
                                variant='outline'
                                size='sm'
                                className='h-7 px-2.5 text-xs'
                                onClick={() =>
                                  setConfirmState({
                                    open: true,
                                    title: 'Batalkan booking',
                                    desc: `Batalkan booking ${r.kode_booking}? Booking yang dibatalkan tidak dapat diaktifkan kembali.`,
                                    confirmText: 'Ya, batalkan',
                                    destructive: true,
                                    action: async () => {
                                      await adminApi(`/bookings/${r.id}`, {
                                        method: 'PUT',
                                        body: { status: 'dibatalkan' },
                                      })
                                      toast.success('Booking dibatalkan')
                                      loadBookings()
                                    },
                                  })
                                }
                              >
                                <XCircle className='mr-1 h-3.5 w-3.5' />
                                Batalkan
                              </Button>
                            )}
                            <Button
                              variant='outline'
                              size='sm'
                              className='h-7 px-2 text-xs'
                              onClick={() => openEdit(r)}
                            >
                              <Pencil className='h-3.5 w-3.5' />
                            </Button>
                            {canDelete && (
                              <Button
                                variant='destructive'
                                size='sm'
                                className='h-7 px-2 text-xs'
                                onClick={() =>
                                  setConfirmState({
                                    open: true,
                                    title: 'Hapus booking',
                                    desc: `Hapus permanen booking ${r.kode_booking} atas nama ${r.nama_pasien}?`,
                                    confirmText: 'Hapus permanen',
                                    destructive: true,
                                    action: async () => {
                                      await adminApi(`/bookings/${r.id}`, {
                                        method: 'DELETE',
                                      })
                                      toast.success('Booking dihapus')
                                      loadBookings()
                                    },
                                  })
                                }
                              >
                                <Trash2 className='h-3.5 w-3.5' />
                              </Button>
                            )}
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

        {/* Dialog Tambah / Ubah Booking */}
        <Dialog open={formOpen} onOpenChange={setFormOpen}>
          <DialogContent className='sm:max-w-lg'>
            <DialogHeader>
              <DialogTitle>
                {editing
                  ? `Ubah Booking ${editing.kode_booking}`
                  : 'Tambah Booking Kamar'}
              </DialogTitle>
              <DialogDescription>
                {editing
                  ? 'Admin dapat mengubah Rumah Sakit, Kelas Kamar, Tanggal Masuk/Keluar, dan Status. Data identitas pasien terkunci sesuai input portal.'
                  : 'Ketersediaan kuota kamar diverifikasi otomatis berdasarkan jadwal masuk dan keluar.'}
              </DialogDescription>
            </DialogHeader>

            <form onSubmit={handleSaveForm} className='grid gap-3'>
              <div className='space-y-1.5'>
                <Label>Rumah Sakit</Label>
                <HospitalSelect
                  hospitals={hospitals}
                  value={fKodeRs}
                  onChange={setFKodeRs}
                />
              </div>

              <div className='grid gap-3 sm:grid-cols-2'>
                <div className='space-y-1.5'>
                  <Label>
                    Nama Pasien{' '}
                    {editing && (
                      <span className='text-[11px] text-muted-foreground'>
                        (Terkunci)
                      </span>
                    )}
                  </Label>
                  <Input
                    value={fNamaPasien}
                    onChange={(e) => setFNamaPasien(e.target.value)}
                    disabled={Boolean(editing)}
                    required
                  />
                </div>
                <div className='space-y-1.5'>
                  <Label>
                    No. Telepon{' '}
                    {editing && (
                      <span className='text-[11px] text-muted-foreground'>
                        (Terkunci)
                      </span>
                    )}
                  </Label>
                  <Input
                    value={fNoTelp}
                    onChange={(e) => setFNoTelp(e.target.value)}
                    disabled={Boolean(editing)}
                    required
                  />
                </div>
              </div>

              <div className='grid gap-3 sm:grid-cols-2'>
                <div className='space-y-1.5'>
                  <Label>Kelas Kamar</Label>
                  <Select value={fJenisKamar} onValueChange={setFJenisKamar}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {ROOMS.map((room) => (
                        <SelectItem key={room} value={room}>
                          {room}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className='space-y-1.5'>
                  <Label>Status</Label>
                  <Select
                    value={fStatus}
                    onValueChange={setFStatus}
                    disabled={editing?.status === 'dibatalkan'}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value='menunggu'>menunggu</SelectItem>
                      <SelectItem value='dikonfirmasi'>dikonfirmasi</SelectItem>
                      <SelectItem value='dibatalkan'>dibatalkan</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>

              <div className='grid gap-3 sm:grid-cols-2'>
                <div className='space-y-1.5'>
                  <Label>Tanggal Masuk</Label>
                  <Input
                    type='date'
                    value={fTglMasuk}
                    onChange={(e) => setFTglMasuk(e.target.value)}
                    required
                  />
                </div>
                <div className='space-y-1.5'>
                  <Label>Tanggal Keluar (Opsional)</Label>
                  <Input
                    type='date'
                    value={fTglKeluar}
                    onChange={(e) => setFTglKeluar(e.target.value)}
                  />
                </div>
              </div>

              <div className='space-y-1.5'>
                <Label>
                  Catatan Klinis / Administrasi{' '}
                  {editing && (
                    <span className='text-[11px] text-muted-foreground'>
                      (Terkunci)
                    </span>
                  )}
                </Label>
                <Textarea
                  rows={2}
                  value={fCatatan}
                  onChange={(e) => setFCatatan(e.target.value)}
                  disabled={Boolean(editing)}
                />
              </div>

              <DialogFooter className='mt-2'>
                <Button
                  type='button'
                  variant='outline'
                  onClick={() => setFormOpen(false)}
                >
                  Batal
                </Button>
                <Button type='submit' disabled={saving}>
                  {saving ? 'Menyimpan...' : 'Simpan'}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>

        {/* Dialog Konfirmasi */}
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