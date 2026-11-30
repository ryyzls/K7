import { useCallback, useEffect, useState } from 'react'
import { Check, RefreshCw, Star, X } from 'lucide-react'
import { toast } from 'sonner'
import { adminApi } from '@/lib/admin-api'
import { buildQuery, formatDateTime, useHospitals } from '@/lib/admin-helpers'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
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
import { HospitalSelect } from '@/components/hospital-select'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import {
  PageSizeSelect,
  ServerPagination,
} from '@/components/server-pagination'
import { ThemeSwitch } from '@/components/theme-switch'

interface UlasanItem {
  id: number
  rs_id: string
  nama_rs?: string
  nama_pengguna?: string
  nama_pasien?: string
  username?: string
  rating: number
  komentar?: string | null
  status_moderasi: 'menunggu' | 'disetujui' | 'ditolak'
  created_at?: string
}

export function UlasanPage() {
  const { hospitals, rsMap } = useHospitals()
  const [items, setItems] = useState<UlasanItem[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [limit, setLimit] = useState(10)
  const [loading, setLoading] = useState(true)
  const [statusFilter, setStatusFilter] = useState('')
  const [rsFilter, setRsFilter] = useState('')

  const loadUlasan = useCallback(async () => {
    setLoading(true)
    try {
      const offset = (page - 1) * limit
      const res = await adminApi<
        UlasanItem[] | { total?: number; items: UlasanItem[] }
      >(
        `/ulasan?${buildQuery({
          status_moderasi: statusFilter,
          rs_id: rsFilter,
          limit,
          offset,
        })}`
      )
      const list = Array.isArray(res) ? res : res.items || []
      const tot = Array.isArray(res) ? list.length : (res.total ?? list.length)
      if (page > 1 && list.length === 0 && tot > 0) {
        setPage(Math.max(1, Math.ceil(tot / limit)))
        return
      }
      setItems(list)
      setTotal(tot)
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memuat daftar ulasan'
      )
    } finally {
      setLoading(false)
    }
  }, [statusFilter, rsFilter, page, limit])

  useEffect(() => {
    loadUlasan()
  }, [loadUlasan])

  const moderate = async (
    id: number,
    status_moderasi: 'disetujui' | 'ditolak'
  ) => {
    try {
      await adminApi(`/ulasan/${id}`, {
        method: 'PUT',
        body: { status_moderasi },
      })
      toast.success(`Ulasan ${status_moderasi}`)
      loadUlasan()
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memoderasi ulasan'
      )
    }
  }

  return (
    <>
      <Header fixed>
        <div className='flex items-center gap-2 text-sm font-medium'>
          <span>CariSehat</span>
          <span className='text-muted-foreground'>/</span>
          <span className='text-muted-foreground'>Moderasi Ulasan</span>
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
              Moderasi Ulasan Pasien
            </h1>
            <p className='text-sm text-muted-foreground'>
              Verifikasi ulasan dan penilaian layanan rumah sakit sebelum
              ditampilkan di portal publik
            </p>
          </div>
          <Button
            variant='outline'
            size='sm'
            onClick={loadUlasan}
            disabled={loading}
          >
            <RefreshCw
              className={`mr-2 h-4 w-4 ${loading ? 'animate-spin' : ''}`}
            />
            Muat ulang
          </Button>
        </div>

        <div className='mb-4 flex flex-wrap items-center justify-between gap-3'>
          <div className='grid flex-1 gap-3 sm:grid-cols-2 lg:max-w-2xl'>
            <Select
              value={statusFilter || 'all'}
              onValueChange={(v) => {
                setStatusFilter(v === 'all' ? '' : v)
                setPage(1)
              }}
            >
              <SelectTrigger>
                <SelectValue placeholder='Semua status moderasi' />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value='all'>Semua status moderasi</SelectItem>
                <SelectItem value='menunggu'>Menunggu moderasi</SelectItem>
                <SelectItem value='disetujui'>Disetujui</SelectItem>
                <SelectItem value='ditolak'>Ditolak</SelectItem>
              </SelectContent>
            </Select>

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
            <div className='overflow-x-auto'>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className='min-w-[180px]'>Rumah Sakit</TableHead>
                    <TableHead className='min-w-[140px]'>Pasien</TableHead>
                    <TableHead className='w-[96px]'>Penilaian</TableHead>
                    <TableHead className='min-w-[240px] max-w-[360px]'>
                      Komentar
                    </TableHead>
                    <TableHead className='w-[110px]'>Status</TableHead>
                    <TableHead className='w-[170px] text-right'>
                      Moderasi
                    </TableHead>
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
                          ? 'Memuat ulasan pasien...'
                          : 'Tidak ada ulasan pada filter ini'}
                      </TableCell>
                    </TableRow>
                  ) : (
                    items.map((r) => (
                      <TableRow key={r.id}>
                        <TableCell className='align-top whitespace-normal'>
                          <div className='font-medium'>
                            {r.nama_rs || rsMap[r.rs_id] || r.rs_id}
                          </div>
                          <div className='font-mono text-xs text-muted-foreground'>
                            {r.rs_id}
                          </div>
                        </TableCell>
                        <TableCell className='align-top'>
                          <div className='font-medium'>
                            {r.nama_pengguna ||
                              r.nama_pasien ||
                              r.username ||
                              'Pasien'}
                          </div>
                          <div className='text-xs text-muted-foreground'>
                            {formatDateTime(r.created_at)}
                          </div>
                        </TableCell>
                        <TableCell className='align-top'>
                          <div className='inline-flex items-center gap-1 font-mono text-xs font-semibold'>
                            <Star className='h-3.5 w-3.5 fill-amber-400 text-amber-400' />
                            {r.rating} / 5
                          </div>
                        </TableCell>
                        <TableCell className='max-w-[360px] align-top whitespace-normal break-words pr-6 text-xs leading-relaxed text-foreground/90'>
                          {r.komentar || '-'}
                        </TableCell>
                        <TableCell className='align-top whitespace-nowrap'>
                          {r.status_moderasi === 'disetujui' ? (
                            <Badge className='bg-emerald-600 text-white hover:bg-emerald-600'>
                              disetujui
                            </Badge>
                          ) : r.status_moderasi === 'ditolak' ? (
                            <Badge variant='destructive'>ditolak</Badge>
                          ) : (
                            <Badge variant='secondary'>menunggu</Badge>
                          )}
                        </TableCell>
                        <TableCell className='align-top text-right whitespace-nowrap'>
                          <div className='inline-flex flex-nowrap items-center justify-end gap-1.5 whitespace-nowrap'>
                            <Button
                              size='sm'
                              className='h-7 px-2.5 text-xs'
                              disabled={r.status_moderasi === 'disetujui'}
                              onClick={() => moderate(r.id, 'disetujui')}
                            >
                              <Check className='mr-1 h-3.5 w-3.5' />
                              Setujui
                            </Button>
                            <Button
                              variant='outline'
                              size='sm'
                              className='h-7 px-2.5 text-xs'
                              disabled={r.status_moderasi === 'ditolak'}
                              onClick={() => moderate(r.id, 'ditolak')}
                            >
                              <X className='mr-1 h-3.5 w-3.5' />
                              Tolak
                            </Button>
                          </div>
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </div>

            <ServerPagination
              total={total}
              page={page}
              limit={limit}
              onPageChange={setPage}
            />
          </CardContent>
        </Card>
      </Main>
    </>
  )
}
