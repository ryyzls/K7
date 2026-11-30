import { useCallback, useEffect, useState } from 'react'
import { Eye, RefreshCw, RotateCcw, Search } from 'lucide-react'
import { toast } from 'sonner'
import { adminApi } from '@/lib/admin-api'
import { buildQuery, formatDateTime } from '@/lib/admin-helpers'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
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

interface AuditItem {
  id: number
  waktu: string
  aktor: string
  aksi: 'INSERT' | 'UPDATE' | 'DELETE' | string
  tabel: string
  record_id: string
  data_lama: unknown
  data_baru: unknown
}

const AUDIT_TABLES = [
  'booking_kamar',
  'kuota_kamar',
  'status_igd_rs',
  'poliklinik',
  'jadwal_konsultasi',
  'reservasi_konsultasi',
  'ulasan_rs',
  'admin_users',
  'users',
]

function AksiBadge({ aksi }: { aksi: string }) {
  if (aksi === 'INSERT') {
    return (
      <Badge className='bg-emerald-600 font-mono text-white hover:bg-emerald-600'>
        INSERT
      </Badge>
    )
  }
  if (aksi === 'DELETE') {
    return (
      <Badge variant='destructive' className='font-mono'>
        DELETE
      </Badge>
    )
  }
  return (
    <Badge variant='secondary' className='font-mono'>
      {aksi}
    </Badge>
  )
}

export function AuditPage() {
  const [items, setItems] = useState<AuditItem[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)

  const [page, setPage] = useState(1)
  const [limit, setLimit] = useState(15)
  const [tabel, setTabel] = useState('')
  const [aktorInput, setAktorInput] = useState('')
  const [aktor, setAktor] = useState('')

  const [inspectItem, setInspectItem] = useState<AuditItem | null>(null)
  const [rollbackItem, setRollbackItem] = useState<AuditItem | null>(null)

  useEffect(() => {
    const t = setTimeout(() => {
      setAktor(aktorInput.trim())
      setPage(1)
    }, 350)
    return () => clearTimeout(t)
  }, [aktorInput])

  const loadAudit = useCallback(async () => {
    setLoading(true)
    try {
      const offset = (page - 1) * limit
      const res = await adminApi<{ total: number; items: AuditItem[] }>(
        `/audit?${buildQuery({ tabel, aktor, limit, offset })}`
      )
      setItems(res.items || [])
      setTotal(Number(res.total) || 0)
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memuat log aktivitas'
      )
    } finally {
      setLoading(false)
    }
  }, [page, limit, tabel, aktor])

  useEffect(() => {
    loadAudit()
  }, [loadAudit])

  return (
    <>
      <Header fixed>
        <div className='flex items-center gap-2 text-sm font-medium'>
          <span>CariSehat</span>
          <span className='text-muted-foreground'>/</span>
          <span className='text-muted-foreground'>Log Aktivitas</span>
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
              Log Aktivitas & Pemulihan Data
            </h1>
            <p className='text-sm text-muted-foreground'>
              Catatan riwayat perubahan data operasional beserta pemulihan data
              satu klik
            </p>
          </div>
          <Button
            variant='outline'
            size='sm'
            onClick={loadAudit}
            disabled={loading}
          >
            <RefreshCw
              className={`mr-2 h-4 w-4 ${loading ? 'animate-spin' : ''}`}
            />
            Muat ulang
          </Button>
        </div>

        <div className='mb-4 flex flex-wrap items-center justify-between gap-3'>
          <div className='grid flex-1 gap-3 sm:grid-cols-3'>
            <Select
              value={tabel || 'all'}
              onValueChange={(v) => {
                setTabel(v === 'all' ? '' : v)
                setPage(1)
              }}
            >
              <SelectTrigger>
                <SelectValue placeholder='Semua tabel' />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value='all'>Semua tabel</SelectItem>
                {AUDIT_TABLES.map((t) => (
                  <SelectItem key={t} value={t}>
                    {t}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

            <div className='relative sm:col-span-2'>
              <Search className='pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground' />
              <Input
                value={aktorInput}
                onChange={(e) => setAktorInput(e.target.value)}
                placeholder='Filter username aktor (persis)...'
                className='pl-9'
              />
            </div>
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
                  <TableHead>ID</TableHead>
                  <TableHead>Waktu</TableHead>
                  <TableHead>Aktor</TableHead>
                  <TableHead>Aksi</TableHead>
                  <TableHead>Tabel & Record</TableHead>
                  <TableHead className='text-right'>Tindakan</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {items.length === 0 ? (
                  <TableRow>
                    <TableCell
                      colSpan={6}
                      className='h-24 text-center text-muted-foreground'
                    >
                      {loading
                        ? 'Memuat catatan audit...'
                        : 'Tidak ada log aktivitas pada filter ini'}
                    </TableCell>
                  </TableRow>
                ) : (
                  items.map((r) => (
                    <TableRow key={r.id}>
                      <TableCell className='font-mono text-xs'>
                        #{r.id}
                      </TableCell>
                      <TableCell className='text-xs'>
                        {formatDateTime(r.waktu)}
                      </TableCell>
                      <TableCell className='font-mono text-xs font-medium'>
                        {r.aktor || 'system'}
                      </TableCell>
                      <TableCell>
                        <AksiBadge aksi={r.aksi} />
                      </TableCell>
                      <TableCell className='font-mono text-xs'>
                        <span className='font-semibold'>{r.tabel}</span>{' '}
                        <span className='text-muted-foreground'>
                          ({r.record_id})
                        </span>
                      </TableCell>
                      <TableCell className='text-right whitespace-nowrap'>
                        <div className='inline-flex flex-nowrap items-center justify-end gap-1.5 whitespace-nowrap'>
                          <Button
                            variant='outline'
                            size='sm'
                            className='h-7 px-2.5 text-xs'
                            onClick={() => setInspectItem(r)}
                          >
                            <Eye className='mr-1 h-3.5 w-3.5' />
                            Detail
                          </Button>
                          <Button
                            variant='secondary'
                            size='sm'
                            className='h-7 px-2.5 text-xs'
                            onClick={() => setRollbackItem(r)}
                          >
                            <RotateCcw className='mr-1 h-3.5 w-3.5' />
                            Rollback
                          </Button>
                        </div>
                      </TableCell>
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

        {/* Dialog Inspeksi Payload JSON */}
        <Dialog
          open={Boolean(inspectItem)}
          onOpenChange={(open) => {
            if (!open) setInspectItem(null)
          }}
        >
          <DialogContent className='sm:max-w-2xl'>
            <DialogHeader>
              <DialogTitle>
                Detail Audit #{inspectItem?.id} · {inspectItem?.tabel} (
                {inspectItem?.aksi})
              </DialogTitle>
              <DialogDescription>
                Aktor: {inspectItem?.aktor} · Waktu:{' '}
                {formatDateTime(inspectItem?.waktu)}
              </DialogDescription>
            </DialogHeader>
            <div className='grid gap-3 sm:grid-cols-2'>
              <div className='space-y-1.5'>
                <div className='text-xs font-semibold text-muted-foreground'>
                  Data Sebelum (data_lama)
                </div>
                <pre className='max-h-72 overflow-auto rounded-md border bg-muted/40 p-3 font-mono text-xs'>
                  {inspectItem?.data_lama
                    ? JSON.stringify(inspectItem.data_lama, null, 2)
                    : 'null'}
                </pre>
              </div>
              <div className='space-y-1.5'>
                <div className='text-xs font-semibold text-muted-foreground'>
                  Data Sesudah (data_baru)
                </div>
                <pre className='max-h-72 overflow-auto rounded-md border bg-muted/40 p-3 font-mono text-xs'>
                  {inspectItem?.data_baru
                    ? JSON.stringify(inspectItem.data_baru, null, 2)
                    : 'null'}
                </pre>
              </div>
            </div>
          </DialogContent>
        </Dialog>

        {/* Dialog Konfirmasi 1-Click Rollback */}
        <ConfirmDialog
          open={Boolean(rollbackItem)}
          onOpenChange={(open) => {
            if (!open) setRollbackItem(null)
          }}
          title={`Pulihkan transaksi audit #${rollbackItem?.id}`}
          desc={`Kembalikan record ${rollbackItem?.record_id} pada tabel ${rollbackItem?.tabel} ke kondisi sebelum aksi ${rollbackItem?.aksi}?`}
          confirmText='Ya, pulihkan data'
          destructive
          handleConfirm={async () => {
            if (!rollbackItem) return
            try {
              const res = await adminApi<{ message?: string }>(
                `/audit/${rollbackItem.id}/rollback`,
                { method: 'POST' }
              )
              toast.success(res.message || 'Data berhasil dipulihkan')
              loadAudit()
            } catch (err) {
              toast.error(
                err instanceof Error ? err.message : 'Rollback gagal dijalankan'
              )
            } finally {
              setRollbackItem(null)
            }
          }}
        />
      </Main>
    </>
  )
}