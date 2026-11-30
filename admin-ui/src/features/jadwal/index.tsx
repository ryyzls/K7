import { useCallback, useEffect, useState } from 'react'
import { Pencil, Plus, RefreshCw, Trash2 } from 'lucide-react'
import { toast } from 'sonner'
import { adminApi, hasPermission } from '@/lib/admin-api'
import { buildQuery, HARI, useHospitals } from '@/lib/admin-helpers'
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

interface JadwalItem {
  id: number
  rs_id: string
  nama_rs?: string
  nama_dokter: string
  spesialisasi: string
  hari: number
  jam_mulai: string
  jam_selesai: string
  kuota_per_sesi: number
  aktif: boolean
}

export function JadwalPage() {
  const { auth } = useAuthStore()
  const canWrite = hasPermission(auth.user, 'jadwal.write')
  const { hospitals, rsMap } = useHospitals()

  const [items, setItems] = useState<JadwalItem[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [rsFilter, setRsFilter] = useState('')
  const [page, setPage] = useState(1)
  const [limit, setLimit] = useState(10)

  const [formOpen, setFormOpen] = useState(false)
  const [editing, setEditing] = useState<JadwalItem | null>(null)
  const [saving, setSaving] = useState(false)

  const [fRsId, setFRsId] = useState('')
  const [fDokter, setFDokter] = useState('')
  const [fSpesialisasi, setFSpesialisasi] = useState('')
  const [fHari, setFHari] = useState('1')
  const [fMulai, setFMulai] = useState('08:00')
  const [fSelesai, setFSelesai] = useState('12:00')
  const [fKuota, setFKuota] = useState('15')
  const [fAktif, setFAktif] = useState('true')

  const [deleteTarget, setDeleteTarget] = useState<JadwalItem | null>(null)

  const loadJadwal = useCallback(async () => {
    setLoading(true)
    try {
      const offset = (page - 1) * limit
      const res = await adminApi<{ total: number; items: JadwalItem[] }>(
        `/jadwal?${buildQuery({ rs_id: rsFilter, limit, offset })}`
      )
      const list = res.items || []
      const nextTotal = Number(res.total ?? list.length) || 0
      if (page > 1 && list.length === 0 && nextTotal > 0) {
        setPage(Math.max(1, Math.ceil(nextTotal / limit)))
        return
      }
      setItems(list)
      setTotal(nextTotal)
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memuat jadwal dokter'
      )
    } finally {
      setLoading(false)
    }
  }, [rsFilter, page, limit])

  useEffect(() => {
    loadJadwal()
  }, [loadJadwal])

  const openCreate = () => {
    setEditing(null)
    setFRsId(rsFilter || hospitals[0]?.id || '')
    setFDokter('')
    setFSpesialisasi('')
    setFHari('1')
    setFMulai('08:00')
    setFSelesai('12:00')
    setFKuota('15')
    setFAktif('true')
    setFormOpen(true)
  }

  const openEdit = (r: JadwalItem) => {
    setEditing(r)
    setFRsId(r.rs_id)
    setFDokter(r.nama_dokter)
    setFSpesialisasi(r.spesialisasi)
    setFHari(String(r.hari || 1))
    setFMulai((r.jam_mulai || '08:00').slice(0, 5))
    setFSelesai((r.jam_selesai || '12:00').slice(0, 5))
    setFKuota(String(r.kuota_per_sesi ?? 15))
    setFAktif(r.aktif ? 'true' : 'false')
    setFormOpen(true)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!fRsId) {
      toast.error('Pilih rumah sakit terlebih dahulu')
      return
    }
    setSaving(true)
    try {
      const payload = {
        rs_id: fRsId,
        nama_dokter: fDokter.trim(),
        spesialisasi: fSpesialisasi.trim(),
        hari: Number(fHari),
        jam_mulai: fMulai,
        jam_selesai: fSelesai,
        kuota_per_sesi: Number(fKuota),
        aktif: fAktif === 'true',
      }
      if (editing) {
        await adminApi(`/jadwal/${editing.id}`, {
          method: 'PUT',
          body: payload,
        })
        toast.success('Jadwal dokter diperbarui')
      } else {
        await adminApi('/jadwal', { method: 'POST', body: payload })
        toast.success('Jadwal dokter berhasil ditambahkan')
      }
      setFormOpen(false)
      loadJadwal()
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal menyimpan jadwal dokter'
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
          <span className='text-muted-foreground'>Jadwal Dokter</span>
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
              Jadwal Praktik Dokter
            </h1>
            <p className='text-sm text-muted-foreground'>
              Pengaturan sesi poliklinik, jam praktik, dan kuota pasien per sesi
            </p>
          </div>
          <div className='flex flex-wrap items-center gap-2'>
            <Button
              variant='outline'
              size='sm'
              onClick={loadJadwal}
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
                Tambah jadwal
              </Button>
            )}
          </div>
        </div>

        <div className='mb-4 flex flex-wrap items-center justify-between gap-3'>
          <div className='w-full max-w-md'>
            <HospitalSelect
              hospitals={hospitals}
              value={rsFilter}
              allowClear
              placeholder='Filter berdasarkan rumah sakit...'
              onChange={(val) => {
                setRsFilter(val)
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

        <Card className='overflow-hidden p-0'>
          <CardContent className='p-0'>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Rumah Sakit</TableHead>
                  <TableHead>Dokter</TableHead>
                  <TableHead>Spesialisasi</TableHead>
                  <TableHead>Hari & Jam Praktik</TableHead>
                  <TableHead>Kuota / Sesi</TableHead>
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
                        ? 'Memuat jadwal dokter...'
                        : 'Belum ada jadwal praktik dokter'}
                    </TableCell>
                  </TableRow>
                ) : (
                  items.map((r) => (
                    <TableRow key={r.id}>
                      <TableCell>
                        <div className='font-medium'>
                          {r.nama_rs || rsMap[r.rs_id] || r.rs_id}
                        </div>
                        <div className='font-mono text-xs text-muted-foreground'>
                          {r.rs_id}
                        </div>
                      </TableCell>
                      <TableCell className='font-medium'>
                        {r.nama_dokter}
                      </TableCell>
                      <TableCell>{r.spesialisasi}</TableCell>
                      <TableCell>
                        <span className='font-medium'>
                          {HARI[r.hari] || `Hari ${r.hari}`}
                        </span>{' '}
                        <span className='font-mono text-xs text-muted-foreground'>
                          {(r.jam_mulai || '').slice(0, 5)} –{' '}
                          {(r.jam_selesai || '').slice(0, 5)}
                        </span>
                      </TableCell>
                      <TableCell className='font-mono text-xs'>
                        {r.kuota_per_sesi} pasien
                      </TableCell>
                      <TableCell>
                        {r.aktif ? (
                          <Badge className='bg-emerald-600 text-white hover:bg-emerald-600'>
                            aktif
                          </Badge>
                        ) : (
                          <Badge variant='secondary'>nonaktif</Badge>
                        )}
                      </TableCell>
                      {canWrite && (
                        <TableCell className='text-right whitespace-nowrap'>
                          <div className='inline-flex flex-nowrap items-center justify-end gap-1.5 whitespace-nowrap'>
                            <Button
                              variant='outline'
                              size='sm'
                              className='h-7 px-2 text-xs'
                              onClick={() => openEdit(r)}
                            >
                              <Pencil className='h-3.5 w-3.5' />
                            </Button>
                            <Button
                              variant='destructive'
                              size='sm'
                              className='h-7 px-2 text-xs'
                              onClick={() => setDeleteTarget(r)}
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

        <Dialog open={formOpen} onOpenChange={setFormOpen}>
          <DialogContent className='sm:max-w-lg'>
            <DialogHeader>
              <DialogTitle>
                {editing ? 'Ubah Jadwal Dokter' : 'Tambah Jadwal Dokter'}
              </DialogTitle>
              <DialogDescription>
                Atur hari praktik, jam sesi konsultasi, dan kuota pasien.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={handleSave} className='grid gap-3'>
              <div className='space-y-1.5'>
                <Label>Rumah Sakit</Label>
                <HospitalSelect
                  hospitals={hospitals}
                  value={fRsId}
                  onChange={setFRsId}
                />
              </div>

              <div className='grid gap-3 sm:grid-cols-2'>
                <div className='space-y-1.5'>
                  <Label>Nama Dokter</Label>
                  <Input
                    value={fDokter}
                    onChange={(e) => setFDokter(e.target.value)}
                    placeholder='dr. Ahmad Fauzi, Sp.PD'
                    required
                  />
                </div>
                <div className='space-y-1.5'>
                  <Label>Spesialisasi</Label>
                  <Input
                    value={fSpesialisasi}
                    onChange={(e) => setFSpesialisasi(e.target.value)}
                    placeholder='Penyakit Dalam'
                    required
                  />
                </div>
              </div>

              <div className='grid gap-3 sm:grid-cols-3'>
                <div className='space-y-1.5'>
                  <Label>Hari Praktik</Label>
                  <Select value={fHari} onValueChange={setFHari}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {[1, 2, 3, 4, 5, 6, 7].map((h) => (
                        <SelectItem key={h} value={String(h)}>
                          {HARI[h]}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className='space-y-1.5'>
                  <Label>Jam Mulai</Label>
                  <Input
                    type='time'
                    value={fMulai}
                    onChange={(e) => setFMulai(e.target.value)}
                    required
                  />
                </div>
                <div className='space-y-1.5'>
                  <Label>Jam Selesai</Label>
                  <Input
                    type='time'
                    value={fSelesai}
                    onChange={(e) => setFSelesai(e.target.value)}
                    required
                  />
                </div>
              </div>

              <div className='grid gap-3 sm:grid-cols-2'>
                <div className='space-y-1.5'>
                  <Label>Kuota Pasien per Sesi</Label>
                  <Input
                    type='number'
                    min={1}
                    max={500}
                    value={fKuota}
                    onChange={(e) => setFKuota(e.target.value)}
                    required
                  />
                </div>
                <div className='space-y-1.5'>
                  <Label>Status Jadwal</Label>
                  <Select value={fAktif} onValueChange={setFAktif}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value='true'>Aktif</SelectItem>
                      <SelectItem value='false'>Nonaktif</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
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

        <ConfirmDialog
          open={Boolean(deleteTarget)}
          onOpenChange={(open) => {
            if (!open) setDeleteTarget(null)
          }}
          title='Hapus jadwal dokter'
          desc={`Hapus jadwal ${deleteTarget?.nama_dokter} (${HARI[deleteTarget?.hari || 1]})?`}
          confirmText='Hapus'
          destructive
          handleConfirm={async () => {
            if (!deleteTarget) return
            try {
              await adminApi(`/jadwal/${deleteTarget.id}`, {
                method: 'DELETE',
              })
              toast.success('Jadwal dokter dihapus')
              loadJadwal()
            } catch (err) {
              toast.error(
                err instanceof Error ? err.message : 'Gagal menghapus jadwal'
              )
            } finally {
              setDeleteTarget(null)
            }
          }}
        />
      </Main>
    </>
  )
}