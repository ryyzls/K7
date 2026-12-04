import { useCallback, useEffect, useState } from 'react'
import { Pencil, Plus, RefreshCw, Trash2 } from 'lucide-react'
import { toast } from 'sonner'
import { adminApi, hasPermission } from '@/lib/admin-api'
import { buildQuery, useHospitals } from '@/lib/admin-helpers'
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

interface PoliklinikItem {
  poliklinik_id?: number
  id?: number
  rs_id: string
  nama_rs?: string
  kode_poli: string
  nama_poli: string
  spesialisasi: string
  lokasi_ruangan?: string | null
  jam_operasional?: string | null
  kuota_harian: number
  terisi_hari_ini?: number
  sisa_hari_ini?: number
  aktif: boolean
}

function getPoliId(item: PoliklinikItem | null | undefined): number | null {
  const raw = item?.poliklinik_id ?? item?.id
  const num = Number(raw)
  return Number.isInteger(num) && num > 0 ? num : null
}

export function PoliklinikPage() {
  const { auth } = useAuthStore()
  const canWrite = hasPermission(auth.user, 'poliklinik.write')
  const { hospitals, rsMap } = useHospitals()

  const [items, setItems] = useState<PoliklinikItem[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [rsFilter, setRsFilter] = useState('')
  const [page, setPage] = useState(1)
  const [limit, setLimit] = useState(10)

  const [formOpen, setFormOpen] = useState(false)
  const [editing, setEditing] = useState<PoliklinikItem | null>(null)
  const [saving, setSaving] = useState(false)

  const [fRsId, setFRsId] = useState('')
  const [fKodePoli, setFKodePoli] = useState('')
  const [fNamaPoli, setFNamaPoli] = useState('')
  const [fSpesialisasi, setFSpesialisasi] = useState('')
  const [fLokasi, setFLokasi] = useState('')
  const [fJam, setFJam] = useState('Senin-Sabtu, 08:00-15:00 WIB')
  const [fKuota, setFKuota] = useState('30')
  const [fAktif, setFAktif] = useState('true')

  const [deleteTarget, setDeleteTarget] = useState<PoliklinikItem | null>(null)

  const loadPoli = useCallback(async () => {
    setLoading(true)
    try {
      const offset = (page - 1) * limit
      const res = await adminApi<{ total: number; items: PoliklinikItem[] }>(
        `/poliklinik?${buildQuery({ rs_id: rsFilter, limit, offset })}`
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
        err instanceof Error ? err.message : 'Gagal memuat unit poliklinik'
      )
    } finally {
      setLoading(false)
    }
  }, [rsFilter, page, limit])

  useEffect(() => {
    loadPoli()
  }, [loadPoli])

  const openCreate = () => {
    setEditing(null)
    setFRsId(rsFilter || hospitals[0]?.id || '')
    setFKodePoli('')
    setFNamaPoli('')
    setFSpesialisasi('')
    setFLokasi('')
    setFJam('Senin-Sabtu, 08:00-15:00 WIB')
    setFKuota('30')
    setFAktif('true')
    setFormOpen(true)
  }

  const openEdit = (r: PoliklinikItem) => {
    setEditing(r)
    setFRsId(r.rs_id)
    setFKodePoli(r.kode_poli)
    setFNamaPoli(r.nama_poli)
    setFSpesialisasi(r.spesialisasi)
    setFLokasi(r.lokasi_ruangan || '')
    setFJam(r.jam_operasional || '')
    setFKuota(String(r.kuota_harian ?? 30))
    setFAktif(r.aktif ? 'true' : 'false')
    setFormOpen(true)
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!fRsId) {
      toast.error('Pilih rumah sakit terlebih dahulu')
      return
    }
    const kuotaNum = Number(fKuota)
    if (!Number.isInteger(kuotaNum) || kuotaNum < 0 || kuotaNum > 1000) {
      toast.error('Kuota harian harus berupa bilangan bulat 0 hingga 1000')
      return
    }
    setSaving(true)
    try {
      const payload = {
        rs_id: fRsId,
        kode_poli: fKodePoli.trim().toUpperCase(),
        nama_poli: fNamaPoli.trim(),
        spesialisasi: fSpesialisasi.trim(),
        lokasi_ruangan: fLokasi.trim() === '' ? null : fLokasi.trim(),
        jam_operasional: fJam.trim() === '' ? null : fJam.trim(),
        kuota_harian: kuotaNum,
        aktif: fAktif === 'true',
      }
      if (editing) {
        const pid = getPoliId(editing)
        if (pid === null) {
          toast.error('ID unit poliklinik tidak valid')
          return
        }
        await adminApi(`/poliklinik/${pid}`, {
          method: 'PUT',
          body: payload,
        })
        toast.success('Unit poliklinik diperbarui')
      } else {
        await adminApi('/poliklinik', { method: 'POST', body: payload })
        toast.success('Unit poliklinik berhasil ditambahkan')
      }
      setFormOpen(false)
      loadPoli()
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal menyimpan unit poliklinik'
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
          <span className='text-muted-foreground'>Unit Poliklinik</span>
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
              Unit Poliklinik Rawat Jalan
            </h1>
            <p className='text-sm text-muted-foreground'>
              Pengelolaan unit layanan poli, lokasi ruangan, dan kuota harian
            </p>
          </div>
          <div className='flex flex-wrap items-center gap-2'>
            <Button
              variant='outline'
              size='sm'
              onClick={loadPoli}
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
                Tambah poliklinik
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
                  <TableHead>Kode Poli</TableHead>
                  <TableHead>Rumah Sakit</TableHead>
                  <TableHead>Nama Poliklinik & Spesialisasi</TableHead>
                  <TableHead>Lokasi & Jam</TableHead>
                  <TableHead>Kuota Harian</TableHead>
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
                        ? 'Memuat data poliklinik...'
                        : 'Belum ada data unit poliklinik'}
                    </TableCell>
                  </TableRow>
                ) : (
                  items.map((r) => (
                    <TableRow key={getPoliId(r) ?? `${r.rs_id}-${r.kode_poli}`}>
                      <TableCell className='font-mono text-xs font-semibold'>
                        {r.kode_poli}
                      </TableCell>
                      <TableCell>
                        <div className='font-medium'>
                          {r.nama_rs || rsMap[r.rs_id] || r.rs_id}
                        </div>
                        <div className='font-mono text-xs text-muted-foreground'>
                          {r.rs_id}
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className='font-medium'>{r.nama_poli}</div>
                        <div className='text-xs text-muted-foreground'>
                          {r.spesialisasi}
                        </div>
                      </TableCell>
                      <TableCell className='text-xs'>
                        <div>{r.lokasi_ruangan || '-'}</div>
                        <div className='text-muted-foreground'>
                          {r.jam_operasional || '-'}
                        </div>
                      </TableCell>
                      <TableCell className='font-mono text-xs'>
                        <span className='font-semibold'>{r.kuota_harian}</span>{' '}
                        pasien
                        {typeof r.sisa_hari_ini === 'number' && (
                          <div className='text-muted-foreground'>
                            Sisa hari ini: {r.sisa_hari_ini}
                          </div>
                        )}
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
                {editing ? 'Ubah Unit Poliklinik' : 'Tambah Unit Poliklinik'}
              </DialogTitle>
              <DialogDescription>
                Lengkapi informasi unit layanan poliklinik beserta kuota harian.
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
                  <Label>Kode Poli</Label>
                  <Input
                    value={fKodePoli}
                    onChange={(e) => setFKodePoli(e.target.value)}
                    placeholder='POLI-ANAK'
                    required
                  />
                </div>
                <div className='space-y-1.5'>
                  <Label>Nama Poliklinik</Label>
                  <Input
                    value={fNamaPoli}
                    onChange={(e) => setFNamaPoli(e.target.value)}
                    placeholder='Poli Spesialis Anak'
                    required
                  />
                </div>
              </div>

              <div className='grid gap-3 sm:grid-cols-2'>
                <div className='space-y-1.5'>
                  <Label>Spesialisasi</Label>
                  <Input
                    value={fSpesialisasi}
                    onChange={(e) => setFSpesialisasi(e.target.value)}
                    placeholder='Anak (Pediatri)'
                    required
                  />
                </div>
                <div className='space-y-1.5'>
                  <Label>Lokasi Ruangan</Label>
                  <Input
                    value={fLokasi}
                    onChange={(e) => setFLokasi(e.target.value)}
                    placeholder='Gedung B Lt. 2'
                  />
                </div>
              </div>

              <div className='grid gap-3 sm:grid-cols-3'>
                <div className='space-y-1.5 sm:col-span-2'>
                  <Label>Jam Operasional</Label>
                  <Input
                    value={fJam}
                    onChange={(e) => setFJam(e.target.value)}
                    placeholder='Senin-Sabtu, 08:00-15:00 WIB'
                  />
                </div>
                <div className='space-y-1.5'>
                  <Label>Kuota Harian</Label>
                  <Input
                    type='number'
                    min={0}
                    max={1000}
                    value={fKuota}
                    onChange={(e) => setFKuota(e.target.value)}
                    required
                  />
                </div>
              </div>

              <div className='space-y-1.5'>
                <Label>Status Layanan</Label>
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
          title='Hapus unit poliklinik'
          desc={`Hapus ${deleteTarget?.nama_poli} (${deleteTarget?.kode_poli})? Penghapusan akan ditolak jika masih terhubung dengan jadwal praktik dokter.`}
          confirmText='Hapus'
          destructive
          handleConfirm={async () => {
            if (!deleteTarget) return
            const pid = getPoliId(deleteTarget)
            if (pid === null) {
              toast.error('ID unit poliklinik tidak valid')
              setDeleteTarget(null)
              return
            }
            try {
              await adminApi(`/poliklinik/${pid}`, {
                method: 'DELETE',
              })
              toast.success('Unit poliklinik dihapus')
              loadPoli()
            } catch (err) {
              toast.error(
                err instanceof Error
                  ? err.message
                  : 'Gagal menghapus unit poliklinik'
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