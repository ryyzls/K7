import { useCallback, useEffect, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  Minus,
  Pencil,
  Plus,
  RefreshCw,
  Siren,
  Trash2,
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
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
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

interface KuotaItem {
  rs_id: string
  nama_rs?: string
  jenis_kamar: string
  kapasitas: number
  terisi_hari_ini: number
  sisa_hari_ini: number
}

interface IgdItem {
  rs_id: string
  nama_rs?: string
  status_igd: 'normal' | 'siaga' | 'penuh'
  catatan?: string | null
  updated_by?: string | null
  updated_at?: string | null
}

function IgdBadge({ status }: { status: string }) {
  const s = (status || 'normal').toLowerCase()
  if (s === 'penuh') {
    return <Badge variant='destructive'>PENUH</Badge>
  }
  if (s === 'siaga') {
    return (
      <Badge
        variant='secondary'
        className='bg-amber-500/15 text-amber-700 dark:text-amber-300'
      >
        SIAGA
      </Badge>
    )
  }
  return (
    <Badge className='bg-emerald-600 text-white hover:bg-emerald-600'>
      NORMAL
    </Badge>
  )
}

export function KuotaPage() {
  const { auth } = useAuthStore()
  const canWrite = hasPermission(auth.user, 'kuota.write')
  const { hospitals, rsMap } = useHospitals()

  const [items, setItems] = useState<KuotaItem[]>([])
  const [total, setTotal] = useState(0)
  const [defaultCap, setDefaultCap] = useState(5)
  const [igdItems, setIgdItems] = useState<IgdItem[]>([])
  const [loading, setLoading] = useState(true)
  const [busyKey, setBusyKey] = useState<string | null>(null)

  const [page, setPage] = useState(1)
  const [limit, setLimit] = useState(10)

  // Modal Kuota Kamar
  const [kuotaOpen, setKuotaOpen] = useState(false)
  const [editingKuota, setEditingKuota] = useState(false)
  const [kRsId, setKRsId] = useState('')
  const [kJenis, setKJenis] = useState<string>('Kelas III')
  const [kKapasitas, setKKapasitas] = useState('5')
  const [savingKuota, setSavingKuota] = useState(false)

  // Modal Status IGD
  const [igdOpen, setIgdOpen] = useState(false)
  const [iRsId, setIRsId] = useState('')
  const [iStatus, setIStatus] = useState<string>('siaga')
  const [iCatatan, setICatatan] = useState('')
  const [savingIgd, setSavingIgd] = useState(false)

  // Confirm Dialog
  const [confirmState, setConfirmState] = useState<{
    open: boolean
    title: string
    desc: string
    action: () => Promise<void>
  }>({
    open: false,
    title: '',
    desc: '',
    action: async () => {},
  })

  const loadAll = useCallback(async () => {
    setLoading(true)
    try {
      const offset = (page - 1) * limit
      const [kuotaRes, igdRes] = await Promise.all([
        adminApi<{
          default_kapasitas: number
          total?: number
          items: KuotaItem[]
        }>(`/kuota?${buildQuery({ limit, offset })}`),
        adminApi<{ items: IgdItem[] }>('/igd-status').catch(() => ({
          items: [],
        })),
      ])
      const list = kuotaRes.items || []
      const nextTotal = Number(kuotaRes.total ?? list.length) || 0
      if (page > 1 && list.length === 0 && nextTotal > 0) {
        setPage(Math.max(1, Math.ceil(nextTotal / limit)))
        return
      }
      setItems(list)
      setTotal(nextTotal)
      setDefaultCap(kuotaRes.default_kapasitas ?? 5)
      setIgdItems(igdRes.items || [])
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memuat data kuota kamar'
      )
    } finally {
      setLoading(false)
    }
  }, [page, limit])

  useEffect(() => {
    loadAll()
  }, [loadAll])

  const highOcc = items.filter(
    (r) =>
      Number(r.kapasitas) > 0 &&
      Number(r.terisi_hari_ini) / Number(r.kapasitas) >= 0.85
  )

  const handleStep = async (rs_id: string, jenis_kamar: string, delta: number) => {
    const key = `${rs_id}|${jenis_kamar}`
    setBusyKey(key)
    try {
      const res = await adminApi<{ message?: string }>('/kuota/step', {
        method: 'PATCH',
        body: { rs_id, jenis_kamar, delta },
      })
      toast.success(res.message || 'Kapasitas kamar diperbarui')
      loadAll()
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal mengubah kapasitas'
      )
    } finally {
      setBusyKey(null)
    }
  }

  const handleQuickIgd = async (rs_id: string, status_igd: string) => {
    const key = `igd|${rs_id}`
    setBusyKey(key)
    try {
      const res = await adminApi<{ message?: string }>('/igd-status', {
        method: 'POST',
        body: { rs_id, status_igd, catatan: '' },
      })
      toast.success(res.message || 'Status IGD diperbarui')
      loadAll()
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memperbarui status IGD'
      )
    } finally {
      setBusyKey(null)
    }
  }

  const handleSaveKuota = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!kRsId) {
      toast.error('Pilih rumah sakit terlebih dahulu')
      return
    }
    setSavingKuota(true)
    try {
      await adminApi('/kuota', {
        method: 'POST',
        body: {
          rs_id: kRsId,
          jenis_kamar: kJenis,
          kapasitas: Number(kKapasitas),
        },
      })
      toast.success('Kuota kamar berhasil disimpan')
      setKuotaOpen(false)
      loadAll()
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Gagal menyimpan kuota')
    } finally {
      setSavingKuota(false)
    }
  }

  const handleSaveIgd = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!iRsId) {
      toast.error('Pilih rumah sakit terlebih dahulu')
      return
    }
    setSavingIgd(true)
    try {
      await adminApi('/igd-status', {
        method: 'POST',
        body: {
          rs_id: iRsId,
          status_igd: iStatus,
          catatan: iCatatan.trim(),
        },
      })
      toast.success('Status IGD rumah sakit diperbarui')
      setIgdOpen(false)
      loadAll()
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal menyimpan status IGD'
      )
    } finally {
      setSavingIgd(false)
    }
  }

  return (
    <>
      <Header fixed>
        <div className='flex items-center gap-2 text-sm font-medium'>
          <span>CariSehat</span>
          <span className='text-muted-foreground'>/</span>
          <span className='text-muted-foreground'>Kuota & IGD</span>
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
              Kuota Kamar & Kontrol Darurat IGD
            </h1>
            <p className='text-sm text-muted-foreground'>
              Unit tanpa pengaturan khusus memakai kapasitas standar{' '}
              <span className='font-mono font-semibold text-foreground'>
                {defaultCap}
              </span>{' '}
              kamar per kelas
            </p>
          </div>
          <div className='flex flex-wrap items-center gap-2'>
            <Button
              variant='outline'
              size='sm'
              onClick={loadAll}
              disabled={loading}
            >
              <RefreshCw
                className={`mr-2 h-4 w-4 ${loading ? 'animate-spin' : ''}`}
              />
              Muat ulang
            </Button>
            {canWrite && (
              <>
                <Button
                  variant='outline'
                  size='sm'
                  onClick={() => {
                    setIRsId(hospitals[0]?.id || '')
                    setIStatus('siaga')
                    setICatatan('')
                    setIgdOpen(true)
                  }}
                >
                  <Siren className='mr-2 h-4 w-4' />
                  Status IGD RS
                </Button>
                <Button
                  size='sm'
                  onClick={() => {
                    setEditingKuota(false)
                    setKRsId(hospitals[0]?.id || '')
                    setKJenis('Kelas III')
                    setKKapasitas(String(defaultCap))
                    setKuotaOpen(true)
                  }}
                >
                  <Plus className='mr-2 h-4 w-4' />
                  Atur kuota kamar
                </Button>
              </>
            )}
          </div>
        </div>

        {/* Peringatan Kapasitas Kritis */}
        {highOcc.length > 0 && (
          <div className='mb-4 flex items-start gap-3 rounded-lg border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-800 dark:text-amber-300'>
            <AlertTriangle className='mt-0.5 h-4 w-4 shrink-0' />
            <div>
              <span className='font-semibold'>
                Peringatan kapasitas kritis (okupansi &ge; 85%):{' '}
              </span>
              {highOcc
                .map(
                  (x) =>
                    `${x.nama_rs || rsMap[x.rs_id] || x.rs_id} (${x.jenis_kamar}: ${x.terisi_hari_ini}/${x.kapasitas})`
                )
                .join(' · ')}
            </div>
          </div>
        )}

        {/* Panel Status Siaga IGD */}
        <Card className='mb-4'>
          <CardHeader className='pb-3'>
            <div className='flex items-center justify-between'>
              <div>
                <CardTitle className='flex items-center gap-2 text-base'>
                  <Activity className='h-4 w-4 text-primary' />
                  Status Siaga IGD Rumah Sakit
                </CardTitle>
                <CardDescription>
                  Kontrol cepat kesiapsiagaan Instalasi Gawat Darurat untuk
                  radar darurat pasien
                </CardDescription>
              </div>
              <Badge variant='outline' className='font-mono'>
                {igdItems.length} RS dikonfigurasi
              </Badge>
            </div>
          </CardHeader>
          <CardContent className='p-0'>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Rumah Sakit</TableHead>
                  <TableHead>Status IGD</TableHead>
                  <TableHead>Catatan Operasional</TableHead>
                  <TableHead>Diperbarui</TableHead>
                  {canWrite && (
                    <TableHead className='text-right'>Ubah Cepat</TableHead>
                  )}
                </TableRow>
              </TableHeader>
              <TableBody>
                {igdItems.length === 0 ? (
                  <TableRow>
                    <TableCell
                      colSpan={canWrite ? 5 : 4}
                      className='h-20 text-center text-muted-foreground'
                    >
                      Seluruh rumah sakit IGD berstatus NORMAL
                    </TableCell>
                  </TableRow>
                ) : (
                  igdItems.map((r) => (
                    <TableRow key={r.rs_id}>
                      <TableCell>
                        <div className='font-medium'>
                          {r.nama_rs || rsMap[r.rs_id] || r.rs_id}
                        </div>
                        <div className='font-mono text-xs text-muted-foreground'>
                          {r.rs_id}
                        </div>
                      </TableCell>
                      <TableCell>
                        <IgdBadge status={r.status_igd} />
                      </TableCell>
                      <TableCell className='text-xs'>
                        {r.catatan || '-'}
                      </TableCell>
                      <TableCell className='text-xs text-muted-foreground'>
                        {r.updated_by || '-'} &middot;{' '}
                        {formatDateTime(r.updated_at)}
                      </TableCell>
                      {canWrite && (
                        <TableCell className='text-right whitespace-nowrap'>
                          <div className='inline-flex flex-nowrap items-center justify-end gap-1 whitespace-nowrap'>
                            {(['normal', 'siaga', 'penuh'] as const).map(
                              (stOpt) => (
                                <Button
                                  key={stOpt}
                                  variant={
                                    r.status_igd === stOpt
                                      ? 'secondary'
                                      : 'outline'
                                  }
                                  size='sm'
                                  className='h-7 px-2 text-xs uppercase'
                                  disabled={
                                    r.status_igd === stOpt ||
                                    busyKey === `igd|${r.rs_id}`
                                  }
                                  onClick={() => handleQuickIgd(r.rs_id, stOpt)}
                                >
                                  {stOpt}
                                </Button>
                              )
                            )}
                          </div>
                        </TableCell>
                      )}
                    </TableRow>
                  ))
                )}
              </TableBody>
            </Table>
          </CardContent>
        </Card>

        {/* Toolbar & Tabel Kuota Kamar */}
        <div className='mb-3 flex flex-wrap items-center justify-between gap-3'>
          <h2 className='text-sm font-semibold text-foreground'>
            Daftar Kuota Kamar per Rumah Sakit
          </h2>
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
                  <TableHead>Kelas Kamar</TableHead>
                  <TableHead>Kapasitas</TableHead>
                  <TableHead>Terisi & Okupansi</TableHead>
                  <TableHead>Sisa Bed</TableHead>
                  {canWrite && <TableHead className='text-right'>Aksi</TableHead>}
                </TableRow>
              </TableHeader>
              <TableBody>
                {items.length === 0 ? (
                  <TableRow>
                    <TableCell
                      colSpan={canWrite ? 6 : 5}
                      className='h-24 text-center text-muted-foreground'
                    >
                      {loading
                        ? 'Memuat data kuota kamar...'
                        : 'Belum ada pengaturan kuota khusus; seluruh rumah sakit memakai kapasitas standar'}
                    </TableCell>
                  </TableRow>
                ) : (
                  items.map((r) => {
                    const cap = Number(r.kapasitas) || 0
                    const used = Number(r.terisi_hari_ini) || 0
                    const pct =
                      cap > 0 ? Math.min(100, Math.round((used / cap) * 100)) : 100
                    const barColor =
                      pct >= 85
                        ? 'bg-destructive'
                        : pct >= 65
                          ? 'bg-amber-500'
                          : 'bg-emerald-600'
                    const rowKey = `${r.rs_id}|${r.jenis_kamar}`

                    return (
                      <TableRow key={rowKey}>
                        <TableCell>
                          <div className='font-medium'>
                            {r.nama_rs || rsMap[r.rs_id] || r.rs_id}
                          </div>
                          <div className='font-mono text-xs text-muted-foreground'>
                            {r.rs_id}
                          </div>
                        </TableCell>
                        <TableCell className='font-medium'>
                          {r.jenis_kamar}
                        </TableCell>
                        <TableCell>
                          {canWrite ? (
                            <div className='inline-flex items-center gap-2'>
                              <Button
                                type='button'
                                variant='outline'
                                size='sm'
                                className='h-7 w-7 p-0'
                                disabled={cap <= 0 || busyKey === rowKey}
                                onClick={() =>
                                  handleStep(r.rs_id, r.jenis_kamar, -1)
                                }
                                title='Kurangi 1 bed'
                              >
                                <Minus className='h-3.5 w-3.5' />
                              </Button>
                              <span className='min-w-[28px] text-center font-mono font-semibold'>
                                {cap}
                              </span>
                              <Button
                                type='button'
                                variant='outline'
                                size='sm'
                                className='h-7 w-7 p-0'
                                disabled={busyKey === rowKey}
                                onClick={() =>
                                  handleStep(r.rs_id, r.jenis_kamar, 1)
                                }
                                title='Tambah 1 bed'
                              >
                                <Plus className='h-3.5 w-3.5' />
                              </Button>
                            </div>
                          ) : (
                            <span className='font-mono'>{cap}</span>
                          )}
                        </TableCell>
                        <TableCell className='min-w-[180px]'>
                          <div className='font-mono text-xs'>
                            <span className='font-semibold'>{used}</span> / {cap}{' '}
                            <span className='text-muted-foreground'>
                              ({pct}%)
                            </span>
                          </div>
                          <div className='mt-1.5 h-1.5 w-full overflow-hidden rounded-full bg-secondary'>
                            <div
                              className={`h-full rounded-full transition-all ${barColor}`}
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                        </TableCell>
                        <TableCell>
                          <Badge
                            variant={
                              r.sisa_hari_ini > 0 ? 'outline' : 'destructive'
                            }
                            className='font-mono'
                          >
                            {r.sisa_hari_ini}
                          </Badge>
                        </TableCell>
                        {canWrite && (
                          <TableCell className='text-right whitespace-nowrap'>
                            <div className='inline-flex flex-nowrap items-center justify-end gap-1.5 whitespace-nowrap'>
                              <Button
                                variant='outline'
                                size='sm'
                                className='h-7 px-2 text-xs'
                                onClick={() => {
                                  setEditingKuota(true)
                                  setKRsId(r.rs_id)
                                  setKJenis(r.jenis_kamar)
                                  setKKapasitas(String(r.kapasitas))
                                  setKuotaOpen(true)
                                }}
                              >
                                <Pencil className='h-3.5 w-3.5' />
                              </Button>
                              <Button
                                variant='destructive'
                                size='sm'
                                className='h-7 px-2 text-xs'
                                onClick={() =>
                                  setConfirmState({
                                    open: true,
                                    title: 'Kembalikan kuota standar',
                                    desc: `Kembalikan kuota ${r.jenis_kamar} pada ${r.nama_rs || r.rs_id} ke kapasitas standar (${defaultCap})?`,
                                    action: async () => {
                                      await adminApi(
                                        `/kuota/${encodeURIComponent(r.rs_id)}/${encodeURIComponent(r.jenis_kamar)}`,
                                        { method: 'DELETE' }
                                      )
                                      toast.success(
                                        'Kuota dikembalikan ke kapasitas standar'
                                      )
                                      loadAll()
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
                    )
                  })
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

        {/* Dialog Atur Kuota Kamar */}
        <Dialog open={kuotaOpen} onOpenChange={setKuotaOpen}>
          <DialogContent className='sm:max-w-md'>
            <DialogHeader>
              <DialogTitle>
                {editingKuota ? 'Ubah Kuota Kamar' : 'Atur Kuota Kamar'}
              </DialogTitle>
              <DialogDescription>
                Tetapkan kapasitas kamar per kelas perawatan untuk rumah sakit
                tertentu.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={handleSaveKuota} className='grid gap-3'>
              <div className='space-y-1.5'>
                <Label>Rumah Sakit</Label>
                <HospitalSelect
                  hospitals={hospitals}
                  value={kRsId}
                  disabled={editingKuota}
                  onChange={setKRsId}
                />
              </div>
              <div className='grid gap-3 sm:grid-cols-2'>
                <div className='space-y-1.5'>
                  <Label>Kelas Kamar</Label>
                  <Select
                    value={kJenis}
                    onValueChange={setKJenis}
                    disabled={editingKuota}
                  >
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
                  <Label>Kapasitas (Jumlah Kamar)</Label>
                  <Input
                    type='number'
                    min={0}
                    max={1000}
                    value={kKapasitas}
                    onChange={(e) => setKKapasitas(e.target.value)}
                    required
                  />
                </div>
              </div>
              <DialogFooter className='mt-2'>
                <Button
                  type='button'
                  variant='outline'
                  onClick={() => setKuotaOpen(false)}
                >
                  Batal
                </Button>
                <Button type='submit' disabled={savingKuota}>
                  {savingKuota ? 'Menyimpan...' : 'Simpan'}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>

        {/* Dialog Status IGD */}
        <Dialog open={igdOpen} onOpenChange={setIgdOpen}>
          <DialogContent className='sm:max-w-md'>
            <DialogHeader>
              <DialogTitle>Atur Status Operasional IGD</DialogTitle>
              <DialogDescription>
                Perbarui status kesiapsiagaan IGD untuk mengarahkan rujukan
                darurat pasien.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={handleSaveIgd} className='grid gap-3'>
              <div className='space-y-1.5'>
                <Label>Rumah Sakit</Label>
                <HospitalSelect
                  hospitals={hospitals}
                  value={iRsId}
                  onChange={setIRsId}
                />
              </div>
              <div className='space-y-1.5'>
                <Label>Status IGD</Label>
                <Select value={iStatus} onValueChange={setIStatus}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value='normal'>normal</SelectItem>
                    <SelectItem value='siaga'>siaga</SelectItem>
                    <SelectItem value='penuh'>penuh</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className='space-y-1.5'>
                <Label>Catatan Operasional (Opsional)</Label>
                <Input
                  value={iCatatan}
                  onChange={(e) => setICatatan(e.target.value)}
                  placeholder='Misal: Ruang resusitasi penuh, rujuk ICU tersedia'
                />
              </div>
              <DialogFooter className='mt-2'>
                <Button
                  type='button'
                  variant='outline'
                  onClick={() => setIgdOpen(false)}
                >
                  Batal
                </Button>
                <Button type='submit' disabled={savingIgd}>
                  {savingIgd ? 'Menyimpan...' : 'Simpan'}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>

        <ConfirmDialog
          open={confirmState.open}
          onOpenChange={(open) =>
            setConfirmState((prev) => ({ ...prev, open }))
          }
          title={confirmState.title}
          desc={confirmState.desc}
          confirmText='Ya, lanjutkan'
          destructive
          handleConfirm={async () => {
            try {
              await confirmState.action()
            } catch (err) {
              toast.error(
                err instanceof Error ? err.message : 'Gagal menghapus kuota'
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