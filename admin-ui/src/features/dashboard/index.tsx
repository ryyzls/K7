import { useCallback, useEffect, useState } from 'react'
import { Link } from '@tanstack/react-router'
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BedDouble,
  CheckCircle2,
  Clock,
  Copy,
  Download,
  Hospital,
  RefreshCw,
  UserCheck,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { toast } from 'sonner'
import { adminApi, downloadAdminCsv } from '@/lib/admin-api'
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
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { CommandMenu } from '@/components/command-menu'
import { Header } from '@/components/layout/header'
import { Main } from '@/components/layout/main'
import { ProfileDropdown } from '@/components/profile-dropdown'
import { ThemeSwitch } from '@/components/theme-switch'

interface DashboardData {
  total_rs_rdf: number
  stats: {
    total_booking: number
    booking_hari_ini: number
    booking_menunggu: number
    booking_dikonfirmasi: number
    booking_dibatalkan: number
    reservasi_aktif: number
    jadwal_aktif: number
  }
  trend_harian: Array<{ tanggal: string; booking: number; poli: number }>
  top_rs: Array<{
    rs_id: string
    nama_rs: string
    total: number
    menunggu: number
  }>
  by_jenis: Array<{ jenis_kamar: string; total: number }>
  recent_booking: Array<{
    kode_booking: string
    nama_pasien: string
    nama_rs: string
    jenis_kamar?: string
    status: string
  }>
  okupansi: Array<{
    rs_id: string
    nama_rs: string
    jenis_kamar: string
    sisa_hari_ini: number
    kapasitas: number
  }>
}

function StatusPill({ status }: { status: string }) {
  if (status === 'dikonfirmasi' || status === 'selesai') {
    return (
      <span className='inline-flex items-center gap-1.5 rounded-full border border-emerald-500/25 bg-emerald-500/10 px-2.5 py-0.5 text-[11px] font-medium text-emerald-700 dark:text-emerald-300'>
        <span className='h-1.5 w-1.5 rounded-full bg-emerald-500' />
        {status}
      </span>
    )
  }
  if (status === 'dibatalkan') {
    return (
      <span className='inline-flex items-center gap-1.5 rounded-full border border-rose-500/25 bg-rose-500/10 px-2.5 py-0.5 text-[11px] font-medium text-rose-700 dark:text-rose-300'>
        <span className='h-1.5 w-1.5 rounded-full bg-rose-500' />
        {status}
      </span>
    )
  }
  return (
    <span className='inline-flex items-center gap-1.5 rounded-full border border-amber-500/30 bg-amber-500/12 px-2.5 py-0.5 text-[11px] font-medium text-amber-800 dark:text-amber-300'>
      <span className='h-1.5 w-1.5 rounded-full bg-amber-500' />
      {status}
    </span>
  )
}

function ClinicalChartTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean
  payload?: Array<{ name?: string; value?: number; color?: string }>
  label?: string
}) {
  if (!active || !payload?.length) return null
  return (
    <div className='rounded-lg border border-border bg-popover/95 px-3 py-2 text-xs shadow-lg backdrop-blur-sm'>
      <div className='mb-1.5 font-mono text-[11px] font-semibold text-muted-foreground'>
        Tanggal {label}
      </div>
      <div className='space-y-1'>
        {payload.map((entry) => (
          <div
            key={entry.name}
            className='flex items-center justify-between gap-4'
          >
            <span className='flex items-center gap-1.5 text-foreground'>
              <span
                className='h-2 w-2 rounded-xs'
                style={{ backgroundColor: entry.color }}
              />
              {entry.name}
            </span>
            <span className='font-mono font-semibold tabular-nums'>
              {entry.value ?? 0}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

export function Dashboard() {
  const { auth } = useAuthStore()
  const [data, setData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)
  const [exporting, setExporting] = useState(false)
  const [lastUpdated, setLastUpdated] = useState<string>('')

  const loadDashboard = useCallback(async () => {
    setLoading(true)
    try {
      const res = await adminApi<DashboardData>('/dashboard')
      setData(res)
      setLastUpdated(
        new Date().toLocaleTimeString('id-ID', {
          hour: '2-digit',
          minute: '2-digit',
          second: '2-digit',
        })
      )
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memuat ringkasan operasional'
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadDashboard()
  }, [loadDashboard])

  const handleExport = async () => {
    setExporting(true)
    try {
      await downloadAdminCsv(
        '/dashboard/export.csv',
        'laporan_operasional_carisehat.csv'
      )
      toast.success('Laporan CSV berhasil diunduh')
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Gagal mengunduh CSV')
    } finally {
      setExporting(false)
    }
  }

  const s = data?.stats
  const trendData = (data?.trend_harian || []).map((t) => ({
    ...t,
    label: (t.tanggal || '').slice(5),
  }))
  const byJenis = data?.by_jenis || []
  const totalActiveClass = byJenis.reduce(
    (acc, item) => acc + (Number(item.total) || 0),
    0
  )
  const okupansiList = data?.okupansi || []

  return (
    <>
      <Header fixed>
        <div className='flex items-center gap-2 text-sm font-medium'>
          <span className='font-semibold tracking-tight'>CariSehat Sumut</span>
          <span className='text-muted-foreground'>/</span>
          <span className='text-muted-foreground'>Command Center</span>
        </div>
        <div className='ms-auto flex items-center gap-2.5'>
          <CommandMenu />
          <ThemeSwitch />
          <ProfileDropdown />
        </div>
      </Header>

      <Main>
        {/* Header Operasional & Status Telemetri */}
        <div className='mb-5 flex flex-col justify-between gap-4 rounded-xl border bg-card p-4 sm:flex-row sm:items-center'>
          <div className='space-y-1'>
            <div className='flex flex-wrap items-center gap-2'>
              <span className='inline-flex items-center gap-1.5 rounded-full border border-primary/25 bg-primary/10 px-2.5 py-0.5 text-[11px] font-semibold text-primary'>
                <span className='h-1.5 w-1.5 animate-pulse rounded-full bg-primary' />
                Sistem Operasional Aktif
              </span>
              <span className='font-mono text-xs text-muted-foreground'>
                {data?.total_rs_rdf ?? 0} Fasilitas RS Terfederasi
              </span>
              {lastUpdated && (
                <span className='font-mono text-xs text-muted-foreground'>
                  · Sinkron {lastUpdated} WIB
                </span>
              )}
            </div>
            <h1 className='text-xl font-bold tracking-tight sm:text-2xl'>
              Ringkasan Operasional Rumah Sakit
            </h1>
            <p className='text-xs text-muted-foreground sm:text-sm'>
              Operator:{' '}
              <span className='font-medium text-foreground'>
                {auth.user?.nama_lengkap || auth.user?.username || 'Staf Admin'}
              </span>{' '}
              ({auth.user?.role_kode || 'operator'}) — pemantauan kapasitas bed,
              antrean poliklinik, dan permintaan masuk.
            </p>
          </div>

          <div className='flex flex-wrap items-center gap-2'>
            <Button
              variant='outline'
              size='sm'
              onClick={handleExport}
              disabled={exporting}
            >
              <Download className='mr-2 h-4 w-4' />
              Ekspor CSV
            </Button>
            <Button size='sm' onClick={loadDashboard} disabled={loading}>
              <RefreshCw
                className={`mr-2 h-4 w-4 ${loading ? 'animate-spin' : ''}`}
              />
              Segarkan Data
            </Button>
          </div>
        </div>

        {/* 4 Kartu KPI Utama dengan Aksen Kontras */}
        <div className='grid gap-4 sm:grid-cols-2 lg:grid-cols-4'>
          <Card className='relative overflow-hidden border-t-2 border-t-primary'>
            <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
              <CardTitle className='text-xs font-semibold tracking-wide text-muted-foreground uppercase'>
                Total Booking Kamar
              </CardTitle>
              <div className='flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10 text-primary'>
                <BedDouble className='h-4 w-4' />
              </div>
            </CardHeader>
            <CardContent>
              <div className='font-mono text-3xl font-bold tracking-tight tabular-nums'>
                {(s?.total_booking ?? 0).toLocaleString('id-ID')}
              </div>
              <div className='mt-1.5 flex items-center gap-1.5 text-xs text-muted-foreground'>
                <Badge
                  variant='secondary'
                  className='font-mono text-[11px] font-semibold'
                >
                  +{s?.booking_hari_ini ?? 0} hari ini
                </Badge>
                <span>permintaan masuk</span>
              </div>
            </CardContent>
          </Card>

          <Card className='relative overflow-hidden border-t-2 border-t-amber-500'>
            <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
              <CardTitle className='text-xs font-semibold tracking-wide text-muted-foreground uppercase'>
                Menunggu Verifikasi
              </CardTitle>
              <div className='flex h-8 w-8 items-center justify-center rounded-lg bg-amber-500/12 text-amber-600 dark:text-amber-400'>
                <Clock className='h-4 w-4' />
              </div>
            </CardHeader>
            <CardContent>
              <div className='font-mono text-3xl font-bold tracking-tight text-amber-600 tabular-nums dark:text-amber-400'>
                {(s?.booking_menunggu ?? 0).toLocaleString('id-ID')}
              </div>
              <div className='mt-1.5 flex items-center justify-between text-xs text-muted-foreground'>
                <span>{s?.booking_dibatalkan ?? 0} dibatalkan</span>
                <Link
                  to='/booking'
                  className='inline-flex items-center font-medium text-primary hover:underline'
                >
                  Tinjau <ArrowRight className='ml-1 h-3 w-3' />
                </Link>
              </div>
            </CardContent>
          </Card>

          <Card className='relative overflow-hidden border-t-2 border-t-emerald-500'>
            <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
              <CardTitle className='text-xs font-semibold tracking-wide text-muted-foreground uppercase'>
                Booking Dikonfirmasi
              </CardTitle>
              <div className='flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-500/12 text-emerald-600 dark:text-emerald-400'>
                <CheckCircle2 className='h-4 w-4' />
              </div>
            </CardHeader>
            <CardContent>
              <div className='font-mono text-3xl font-bold tracking-tight text-emerald-600 tabular-nums dark:text-emerald-400'>
                {(s?.booking_dikonfirmasi ?? 0).toLocaleString('id-ID')}
              </div>
              <p className='mt-1.5 text-xs text-muted-foreground'>
                Tersebar di {data?.total_rs_rdf ?? 0} rumah sakit rujukan
              </p>
            </CardContent>
          </Card>

          <Card className='relative overflow-hidden border-t-2 border-t-sky-500'>
            <CardHeader className='flex flex-row items-center justify-between space-y-0 pb-2'>
              <CardTitle className='text-xs font-semibold tracking-wide text-muted-foreground uppercase'>
                Antrean Poli Aktif
              </CardTitle>
              <div className='flex h-8 w-8 items-center justify-center rounded-lg bg-sky-500/12 text-sky-600 dark:text-sky-400'>
                <UserCheck className='h-4 w-4' />
              </div>
            </CardHeader>
            <CardContent>
              <div className='font-mono text-3xl font-bold tracking-tight tabular-nums'>
                {(s?.reservasi_aktif ?? 0).toLocaleString('id-ID')}
              </div>
              <div className='mt-1.5 flex items-center justify-between text-xs text-muted-foreground'>
                <span>{s?.jadwal_aktif ?? 0} sesi dokter aktif</span>
                <Link
                  to='/reservasi'
                  className='inline-flex items-center font-medium text-primary hover:underline'
                >
                  Antrean <ArrowRight className='ml-1 h-3 w-3' />
                </Link>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Grafik Tren 7 Hari + Tekanan Okupansi Bed Kritis */}
        <div className='mt-4 grid grid-cols-1 gap-4 lg:grid-cols-12'>
          <Card className='lg:col-span-7'>
            <CardHeader className='flex flex-row flex-wrap items-start justify-between gap-2 pb-2'>
              <div>
                <CardTitle className='text-base font-semibold'>
                  Tren Reservasi 7 Hari Terakhir
                </CardTitle>
                <CardDescription>
                  Volume harian pesanan kamar rawat inap vs antrean poliklinik
                </CardDescription>
              </div>
              <div className='flex items-center gap-3 text-xs'>
                <span className='inline-flex items-center gap-1.5 text-muted-foreground'>
                  <span className='h-2.5 w-2.5 rounded-xs bg-primary' />
                  Booking Kamar
                </span>
                <span className='inline-flex items-center gap-1.5 text-muted-foreground'>
                  <span className='h-2.5 w-2.5 rounded-xs bg-slate-400 dark:bg-slate-500' />
                  Antrean Poli
                </span>
              </div>
            </CardHeader>
            <CardContent className='pt-2 ps-1'>
              <ResponsiveContainer width='100%' height={270}>
                <BarChart data={trendData} barGap={6}>
                  <CartesianGrid
                    strokeDasharray='3 3'
                    vertical={false}
                    stroke='var(--border)'
                  />
                  <XAxis
                    dataKey='label'
                    stroke='var(--muted-foreground)'
                    fontSize={11}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis
                    stroke='var(--muted-foreground)'
                    fontSize={11}
                    tickLine={false}
                    axisLine={false}
                    allowDecimals={false}
                  />
                  <Tooltip
                    cursor={{ fill: 'var(--accent)', opacity: 0.35 }}
                    content={<ClinicalChartTooltip />}
                  />
                  <Bar
                    dataKey='booking'
                    name='Booking Kamar'
                    fill='var(--primary)'
                    radius={[5, 5, 0, 0]}
                    maxBarSize={28}
                  />
                  <Bar
                    dataKey='poli'
                    name='Antrean Poli'
                    fill='#94a3b8'
                    radius={[5, 5, 0, 0]}
                    maxBarSize={28}
                  />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>

          <Card className='lg:col-span-5'>
            <CardHeader className='flex flex-row items-start justify-between gap-2 pb-3'>
              <div>
                <CardTitle className='flex items-center gap-2 text-base font-semibold'>
                  <Activity className='h-4 w-4 text-primary' />
                  Tekanan Kapasitas Bed Hari Ini
                </CardTitle>
                <CardDescription>
                  Unit kamar dengan sisa kapasitas paling ketat
                </CardDescription>
              </div>
              <Button variant='ghost' size='sm' className='h-7 text-xs' asChild>
                <Link to='/kuota'>Kelola IGD</Link>
              </Button>
            </CardHeader>
            <CardContent className='space-y-3.5'>
              {okupansiList.length === 0 ? (
                <p className='py-8 text-center text-xs text-muted-foreground'>
                  Belum ada data okupansi kamar hari ini
                </p>
              ) : (
                okupansiList.map((item) => {
                  const cap = Math.max(1, Number(item.kapasitas) || 1)
                  const sisa = Math.max(0, Number(item.sisa_hari_ini) || 0)
                  const terisi = Math.max(0, cap - sisa)
                  const pct = Math.min(100, Math.round((terisi / cap) * 100))
                  const isCritical = pct >= 85
                  const isWarn = pct >= 65 && pct < 85

                  return (
                    <div
                      key={`${item.rs_id}-${item.jenis_kamar}`}
                      className='space-y-1.5 rounded-lg border bg-muted/25 p-2.5'
                    >
                      <div className='flex items-center justify-between gap-2 text-xs'>
                        <div className='min-w-0'>
                          <div className='truncate font-semibold'>
                            {item.nama_rs || item.rs_id}
                          </div>
                          <div className='text-[11px] text-muted-foreground'>
                            Kelas {item.jenis_kamar}
                          </div>
                        </div>
                        <div className='flex shrink-0 items-center gap-1.5 font-mono text-[11px]'>
                          {isCritical && (
                            <AlertTriangle className='h-3.5 w-3.5 text-rose-500' />
                          )}
                          <span className='font-semibold'>
                            {terisi}/{cap}
                          </span>
                          <span className='text-muted-foreground'>
                            ({pct}%)
                          </span>
                        </div>
                      </div>
                      <div className='h-1.5 w-full overflow-hidden rounded-full bg-secondary'>
                        <div
                          className={`h-full rounded-full transition-all ${
                            isCritical
                              ? 'bg-rose-500'
                              : isWarn
                                ? 'bg-amber-500'
                                : 'bg-primary'
                          }`}
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </div>
                  )
                })
              )}
            </CardContent>
          </Card>
        </div>

        {/* Distribusi Kelas Kamar + 2 Tabel Ringkasan Operasional */}
        <div className='mt-4 grid grid-cols-1 gap-4 lg:grid-cols-12'>
          <Card className='lg:col-span-4'>
            <CardHeader>
              <CardTitle className='text-base font-semibold'>
                Distribusi Kelas Perawatan
              </CardTitle>
              <CardDescription>
                Proporsi booking aktif berdasarkan tipe kamar
              </CardDescription>
            </CardHeader>
            <CardContent className='space-y-4'>
              {byJenis.length === 0 ? (
                <p className='text-xs text-muted-foreground'>
                  Belum ada pemesanan aktif
                </p>
              ) : (
                byJenis.map((item) => {
                  const val = Number(item.total) || 0
                  const share =
                    totalActiveClass > 0
                      ? Math.round((val / totalActiveClass) * 100)
                      : 0
                  return (
                    <div key={item.jenis_kamar} className='space-y-1.5'>
                      <div className='flex items-center justify-between text-xs'>
                        <span className='font-semibold'>
                          {item.jenis_kamar}
                        </span>
                        <span className='font-mono text-muted-foreground'>
                          {val} pesanan ({share}%)
                        </span>
                      </div>
                      <div className='h-2 w-full overflow-hidden rounded-full bg-secondary'>
                        <div
                          className='h-full rounded-full bg-primary transition-all'
                          style={{ width: `${share}%` }}
                        />
                      </div>
                    </div>
                  )
                })
              )}
            </CardContent>
          </Card>

          <Card className='overflow-hidden p-0 lg:col-span-5'>
            <CardHeader className='flex flex-row items-center justify-between border-b px-5 py-4'>
              <div>
                <CardTitle className='text-base font-semibold'>
                  Booking Kamar Terbaru
                </CardTitle>
                <CardDescription>
                  Permintaan rawat inap terakhir masuk
                </CardDescription>
              </div>
              <Button variant='ghost' size='sm' className='h-7 text-xs' asChild>
                <Link to='/booking'>Semua</Link>
              </Button>
            </CardHeader>
            <CardContent className='p-0'>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Kode</TableHead>
                    <TableHead>Pasien & RS</TableHead>
                    <TableHead className='text-right'>Status</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {(data?.recent_booking || []).length === 0 ? (
                    <TableRow>
                      <TableCell
                        colSpan={3}
                        className='h-24 text-center text-xs text-muted-foreground'
                      >
                        Belum ada booking terbaru
                      </TableCell>
                    </TableRow>
                  ) : (
                    data?.recent_booking.map((r) => (
                      <TableRow key={r.kode_booking}>
                        <TableCell>
                          <button
                            type='button'
                            onClick={() => {
                              navigator.clipboard?.writeText(r.kode_booking)
                              toast.success(`Kode ${r.kode_booking} disalin`)
                            }}
                            className='inline-flex items-center gap-1 rounded border bg-muted/50 px-1.5 py-0.5 font-mono text-[11px] font-medium hover:bg-accent'
                          >
                            <Copy className='h-2.5 w-2.5 text-muted-foreground' />
                            {r.kode_booking}
                          </button>
                        </TableCell>
                        <TableCell>
                          <div className='text-xs font-semibold'>
                            {r.nama_pasien}
                          </div>
                          <div className='max-w-[180px] truncate text-[11px] text-muted-foreground'>
                            {r.nama_rs}
                          </div>
                        </TableCell>
                        <TableCell className='text-right'>
                          <StatusPill status={r.status} />
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </CardContent>
          </Card>

          <Card className='overflow-hidden p-0 lg:col-span-3'>
            <CardHeader className='border-b px-5 py-4'>
              <CardTitle className='flex items-center gap-1.5 text-base font-semibold'>
                <Hospital className='h-4 w-4 text-primary' />
                RS Terpadat
              </CardTitle>
              <CardDescription>Total pesanan tertinggi</CardDescription>
            </CardHeader>
            <CardContent className='p-0'>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Rumah Sakit</TableHead>
                    <TableHead className='text-right'>Total</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {(data?.top_rs || []).length === 0 ? (
                    <TableRow>
                      <TableCell
                        colSpan={2}
                        className='h-24 text-center text-xs text-muted-foreground'
                      >
                        Belum ada data
                      </TableCell>
                    </TableRow>
                  ) : (
                    data?.top_rs.map((r) => (
                      <TableRow key={r.rs_id}>
                        <TableCell>
                          <div className='max-w-[155px] truncate text-xs font-semibold'>
                            {r.nama_rs}
                          </div>
                          <div className='font-mono text-[10px] text-muted-foreground'>
                            {r.menunggu} menunggu
                          </div>
                        </TableCell>
                        <TableCell className='text-right font-mono text-xs font-bold'>
                          {r.total}
                        </TableCell>
                      </TableRow>
                    ))
                  )}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </div>
      </Main>
    </>
  )
}