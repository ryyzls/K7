import { useCallback, useEffect, useState } from 'react'
import {
  KeyRound,
  Pencil,
  Plus,
  RefreshCw,
  Search,
  Shield,
  Trash2,
} from 'lucide-react'
import { toast } from 'sonner'
import { adminApi } from '@/lib/admin-api'
import { buildQuery, formatDateTime, useHospitals } from '@/lib/admin-helpers'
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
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

interface StaffUser {
  id: number
  username: string
  nama_lengkap: string
  role_kode: string
  scoped_rs_id?: string | null
  aktif: boolean
  last_login_at?: string | null
}

interface PatientUser {
  id: number
  nama_lengkap: string
  username: string
  email: string
  no_telp?: string | null
  role: 'pasien' | 'viewer' | 'operator' | 'superadmin'
  aktif: boolean
  created_at?: string
}

interface RoleItem {
  kode: string
  deskripsi: string
  permissions: string[]
}

export function Users() {
  const { auth } = useAuthStore()
  const { hospitals, rsMap } = useHospitals()

  // Roles
  const [roles, setRoles] = useState<RoleItem[]>([])

  // Staff state
  const [staff, setStaff] = useState<StaffUser[]>([])
  const [staffTotal, setStaffTotal] = useState(0)
  const [staffPage, setStaffPage] = useState(1)
  const [staffLimit, setStaffLimit] = useState(10)
  const [staffLoading, setStaffLoading] = useState(true)

  // Staff Dialog
  const [staffFormOpen, setStaffFormOpen] = useState(false)
  const [editingStaff, setEditingStaff] = useState<StaffUser | null>(null)
  const [sUsername, setSUsername] = useState('')
  const [sNama, setSNama] = useState('')
  const [sRole, setSRole] = useState('operator')
  const [sScopedRs, setSScopedRs] = useState('')
  const [sAktif, setSAktif] = useState('true')
  const [sPassword, setSPassword] = useState('')
  const [savingStaff, setSavingStaff] = useState(false)

  // Patients state
  const [patients, setPatients] = useState<PatientUser[]>([])
  const [patientTotal, setPatientTotal] = useState(0)
  const [patientPage, setPatientPage] = useState(1)
  const [patientLimit, setPatientLimit] = useState(10)
  const [patientSearchInput, setPatientSearchInput] = useState('')
  const [patientQ, setPatientQ] = useState('')
  const [patientLoading, setPatientLoading] = useState(true)

  // Patient Dialog
  const [patientFormOpen, setPatientFormOpen] = useState(false)
  const [editingPatient, setEditingPatient] = useState<PatientUser | null>(null)
  const [pNama, setPNama] = useState('')
  const [pUsername, setPUsername] = useState('')
  const [pEmail, setPEmail] = useState('')
  const [pTelp, setPTelp] = useState('')
  const [pRole, setPRole] = useState<PatientUser['role']>('pasien')
  const [pAktif, setPAktif] = useState('true')
  const [pPassword, setPPassword] = useState('')
  const [savingPatient, setSavingPatient] = useState(false)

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

  useEffect(() => {
    const t = setTimeout(() => {
      setPatientQ(patientSearchInput.trim())
      setPatientPage(1)
    }, 350)
    return () => clearTimeout(t)
  }, [patientSearchInput])

  const loadRolesAndStaff = useCallback(async () => {
    setStaffLoading(true)
    try {
      const offset = (staffPage - 1) * staffLimit
      const [rolesRes, staffRes] = await Promise.all([
        adminApi<RoleItem[]>('/roles'),
        adminApi<{ total?: number; items?: StaffUser[] } | StaffUser[]>(
          `/users?${buildQuery({ limit: staffLimit, offset })}`
        ),
      ])
      setRoles(rolesRes || [])
      if (Array.isArray(staffRes)) {
        setStaff(staffRes)
        setStaffTotal(staffRes.length)
      } else {
        setStaff(staffRes.items || [])
        setStaffTotal(Number(staffRes.total) || 0)
      }
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memuat data pengguna staf'
      )
    } finally {
      setStaffLoading(false)
    }
  }, [staffPage, staffLimit])

  const loadPatients = useCallback(async () => {
    setPatientLoading(true)
    try {
      const offset = (patientPage - 1) * patientLimit
      const res = await adminApi<{ total: number; items: PatientUser[] }>(
        `/patients?${buildQuery({ q: patientQ, limit: patientLimit, offset })}`
      )
      setPatients(res.items || [])
      setPatientTotal(Number(res.total) || 0)
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal memuat akun pasien'
      )
    } finally {
      setPatientLoading(false)
    }
  }, [patientPage, patientLimit, patientQ])

  useEffect(() => {
    loadRolesAndStaff()
  }, [loadRolesAndStaff])

  useEffect(() => {
    loadPatients()
  }, [loadPatients])

  const openCreateStaff = () => {
    setEditingStaff(null)
    setSUsername('')
    setSNama('')
    setSRole(roles[0]?.kode || 'operator')
    setSScopedRs('')
    setSAktif('true')
    setSPassword('')
    setStaffFormOpen(true)
  }

  const openEditStaff = (u: StaffUser) => {
    setEditingStaff(u)
    setSUsername(u.username)
    setSNama(u.nama_lengkap)
    setSRole(u.role_kode)
    setSScopedRs(u.scoped_rs_id || '')
    setSAktif(u.aktif ? 'true' : 'false')
    setSPassword('')
    setStaffFormOpen(true)
  }

  const handleSaveStaff = async (e: React.FormEvent) => {
    e.preventDefault()
    setSavingStaff(true)
    try {
      if (editingStaff) {
        await adminApi(`/users/${editingStaff.id}`, {
          method: 'PUT',
          body: {
            nama_lengkap: sNama.trim(),
            role_kode: sRole,
            scoped_rs_id: sScopedRs.trim() === '' ? null : sScopedRs.trim(),
            aktif: sAktif === 'true',
            ...(sPassword.trim() ? { password: sPassword.trim() } : {}),
          },
        })
        toast.success('Akun staf diperbarui')
      } else {
        await adminApi('/users', {
          method: 'POST',
          body: {
            username: sUsername.trim(),
            nama_lengkap: sNama.trim(),
            password: sPassword,
            role_kode: sRole,
            scoped_rs_id: sScopedRs.trim() === '' ? null : sScopedRs.trim(),
          },
        })
        toast.success('Akun staf baru berhasil dibuat')
      }
      setStaffFormOpen(false)
      loadRolesAndStaff()
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal menyimpan akun staf'
      )
    } finally {
      setSavingStaff(false)
    }
  }

  const openEditPatient = (p: PatientUser) => {
    setEditingPatient(p)
    setPNama(p.nama_lengkap)
    setPUsername(p.username)
    setPEmail(p.email)
    setPTelp(p.no_telp || '')
    setPRole(p.role || 'pasien')
    setPAktif(p.aktif ? 'true' : 'false')
    setPPassword('')
    setPatientFormOpen(true)
  }

  const handleSavePatient = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editingPatient) return
    setSavingPatient(true)
    try {
      await adminApi(`/patients/${editingPatient.id}`, {
        method: 'PUT',
        body: {
          nama_lengkap: pNama.trim(),
          username: pUsername.trim(),
          email: pEmail.trim(),
          no_telp: pTelp.trim() === '' ? null : pTelp.trim(),
          role: pRole,
          aktif: pAktif === 'true',
          ...(pPassword.trim() ? { password: pPassword.trim() } : {}),
        },
      })
      toast.success('Akun pasien diperbarui')
      setPatientFormOpen(false)
      loadPatients()
      loadRolesAndStaff()
    } catch (err) {
      toast.error(
        err instanceof Error ? err.message : 'Gagal menyimpan akun pasien'
      )
    } finally {
      setSavingPatient(false)
    }
  }

  return (
    <>
      <Header fixed>
        <div className='flex items-center gap-2 text-sm font-medium'>
          <span>CariSehat</span>
          <span className='text-muted-foreground'>/</span>
          <span className='text-muted-foreground'>Pengguna & Hak Akses</span>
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
              Pengguna & Hak Akses (RBAC)
            </h1>
            <p className='text-sm text-muted-foreground'>
              Manajemen akun operator rumah sakit, pengguna portal pasien, dan
              matriks izin akses
            </p>
          </div>
          <div className='flex items-center gap-2'>
            <Button
              variant='outline'
              size='sm'
              onClick={() => {
                loadRolesAndStaff()
                loadPatients()
              }}
            >
              <RefreshCw className='mr-2 h-4 w-4' />
              Muat ulang
            </Button>
            <Button size='sm' onClick={openCreateStaff}>
              <Plus className='mr-2 h-4 w-4' />
              Tambah staf admin
            </Button>
          </div>
        </div>

        <Tabs defaultValue='staff' className='space-y-4'>
          <TabsList>
            <TabsTrigger value='staff'>
              Staf & Operator ({staffTotal})
            </TabsTrigger>
            <TabsTrigger value='patients'>
              Akun Pasien Portal ({patientTotal})
            </TabsTrigger>
            <TabsTrigger value='roles'>
              Matriks Role & Permissions ({roles.length})
            </TabsTrigger>
          </TabsList>

          {/* TAB 1: STAF ADMIN */}
          <TabsContent value='staff' className='space-y-3'>
            <div className='flex flex-wrap items-center justify-end gap-3'>
              <PageSizeSelect
                value={staffLimit}
                onChange={(nextLimit) => {
                  setStaffLimit(nextLimit)
                  setStaffPage(1)
                }}
              />
            </div>
            <Card className='overflow-hidden p-0'>
              <CardContent className='p-0'>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Username</TableHead>
                      <TableHead>Nama Lengkap</TableHead>
                      <TableHead>Role</TableHead>
                      <TableHead>Cakupan RS</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Login Terakhir</TableHead>
                      <TableHead className='text-right'>Aksi</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {staff.length === 0 ? (
                      <TableRow>
                        <TableCell
                          colSpan={7}
                          className='h-24 text-center text-muted-foreground'
                        >
                          {staffLoading
                            ? 'Memuat akun staf...'
                            : 'Tidak ada data staf'}
                        </TableCell>
                      </TableRow>
                    ) : (
                      staff.map((u) => (
                        <TableRow key={u.id}>
                          <TableCell className='font-mono text-xs font-semibold'>
                            {u.username}
                          </TableCell>
                          <TableCell className='font-medium'>
                            {u.nama_lengkap}
                          </TableCell>
                          <TableCell>
                            <Badge variant='outline' className='font-mono'>
                              {u.role_kode}
                            </Badge>
                          </TableCell>
                          <TableCell className='text-xs'>
                            {u.scoped_rs_id
                              ? `${rsMap[u.scoped_rs_id] || u.scoped_rs_id} (${u.scoped_rs_id})`
                              : 'Semua RS (Lintas Wilayah)'}
                          </TableCell>
                          <TableCell>
                            {u.aktif ? (
                              <Badge className='bg-emerald-600 text-white hover:bg-emerald-600'>
                                aktif
                              </Badge>
                            ) : (
                              <Badge variant='secondary'>nonaktif</Badge>
                            )}
                          </TableCell>
                          <TableCell className='text-xs text-muted-foreground'>
                            {formatDateTime(u.last_login_at)}
                          </TableCell>
                          <TableCell className='text-right whitespace-nowrap'>
                            <div className='inline-flex flex-nowrap items-center justify-end gap-1.5 whitespace-nowrap'>
                              <Button
                                variant='outline'
                                size='sm'
                                className='h-7 px-2 text-xs'
                                onClick={() => openEditStaff(u)}
                              >
                                <Pencil className='h-3.5 w-3.5' />
                              </Button>
                              {u.id !== auth.user?.id && (
                                <Button
                                  variant='destructive'
                                  size='sm'
                                  className='h-7 px-2 text-xs'
                                  onClick={() =>
                                    setConfirmState({
                                      open: true,
                                      title: 'Hapus akun staf',
                                      desc: `Hapus akun operator ${u.username} (${u.nama_lengkap})?`,
                                      action: async () => {
                                        await adminApi(`/users/${u.id}`, {
                                          method: 'DELETE',
                                        })
                                        toast.success('Akun staf dihapus')
                                        loadRolesAndStaff()
                                      },
                                    })
                                  }
                                >
                                  <Trash2 className='h-3.5 w-3.5' />
                                </Button>
                              )}
                            </div>
                          </TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>

                <ServerPagination
                  total={staffTotal}
                  page={staffPage}
                  limit={staffLimit}
                  onPageChange={setStaffPage}
                  onLimitChange={(nextLimit) => {
                    setStaffLimit(nextLimit)
                    setStaffPage(1)
                  }}
                />
              </CardContent>
            </Card>
          </TabsContent>

          {/* TAB 2: PASIEN PORTAL */}
          <TabsContent value='patients' className='space-y-4'>
            <div className='flex flex-wrap items-center justify-between gap-3'>
              <div className='relative w-full max-w-md'>
                <Search className='pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground' />
                <Input
                  value={patientSearchInput}
                  onChange={(e) => setPatientSearchInput(e.target.value)}
                  placeholder='Cari nama, username, email, atau nomor telepon...'
                  className='pl-9'
                />
              </div>
              <PageSizeSelect
                value={patientLimit}
                onChange={(nextLimit) => {
                  setPatientLimit(nextLimit)
                  setPatientPage(1)
                }}
              />
            </div>

            <Card className='overflow-hidden p-0'>
              <CardContent className='p-0'>
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Nama & Username</TableHead>
                      <TableHead>Email & Telepon</TableHead>
                      <TableHead>Peran</TableHead>
                      <TableHead>Status</TableHead>
                      <TableHead>Terdaftar</TableHead>
                      <TableHead className='text-right'>Aksi</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {patients.length === 0 ? (
                      <TableRow>
                        <TableCell
                          colSpan={6}
                          className='h-24 text-center text-muted-foreground'
                        >
                          {patientLoading
                            ? 'Memuat akun pasien...'
                            : 'Tidak ada akun pasien ditemukan'}
                        </TableCell>
                      </TableRow>
                    ) : (
                      patients.map((p) => (
                        <TableRow key={p.id}>
                          <TableCell>
                            <div className='font-medium'>{p.nama_lengkap}</div>
                            <div className='font-mono text-xs text-muted-foreground'>
                              @{p.username}
                            </div>
                          </TableCell>
                          <TableCell className='text-xs'>
                            <div>{p.email}</div>
                            <div className='font-mono text-muted-foreground'>
                              {p.no_telp || '-'}
                            </div>
                          </TableCell>
                          <TableCell>
                            <Badge variant='outline' className='font-mono'>
                              {p.role}
                            </Badge>
                          </TableCell>
                          <TableCell>
                            {p.aktif ? (
                              <Badge className='bg-emerald-600 text-white hover:bg-emerald-600'>
                                aktif
                              </Badge>
                            ) : (
                              <Badge variant='secondary'>nonaktif</Badge>
                            )}
                          </TableCell>
                          <TableCell className='text-xs text-muted-foreground'>
                            {formatDateTime(p.created_at)}
                          </TableCell>
                          <TableCell className='text-right whitespace-nowrap'>
                            <div className='inline-flex flex-nowrap items-center justify-end gap-1.5 whitespace-nowrap'>
                              <Button
                                variant='outline'
                                size='sm'
                                className='h-7 px-2 text-xs'
                                onClick={() => openEditPatient(p)}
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
                                    title: 'Hapus akun pasien',
                                    desc: `Hapus akun portal ${p.nama_lengkap} (${p.email})?`,
                                    action: async () => {
                                      await adminApi(`/patients/${p.id}`, {
                                        method: 'DELETE',
                                      })
                                      toast.success('Akun pasien dihapus')
                                      loadPatients()
                                    },
                                  })
                                }
                              >
                                <Trash2 className='h-3.5 w-3.5' />
                              </Button>
                            </div>
                          </TableCell>
                        </TableRow>
                      ))
                    )}
                  </TableBody>
                </Table>

                <ServerPagination
                  total={patientTotal}
                  page={patientPage}
                  limit={patientLimit}
                  onPageChange={setPatientPage}
                  onLimitChange={(nextLimit) => {
                    setPatientLimit(nextLimit)
                    setPatientPage(1)
                  }}
                />
              </CardContent>
            </Card>
          </TabsContent>

          {/* TAB 3: MATRIKS ROLE */}
          <TabsContent value='roles'>
            <div className='grid gap-4 md:grid-cols-3'>
              {roles.map((r) => (
                <Card key={r.kode}>
                  <CardHeader>
                    <CardTitle className='flex items-center gap-2 font-mono text-base'>
                      <Shield className='h-4 w-4 text-primary' />
                      {r.kode}
                    </CardTitle>
                    <CardDescription>{r.deskripsi}</CardDescription>
                  </CardHeader>
                  <CardContent className='flex flex-wrap gap-1.5'>
                    {r.permissions.map((perm) => (
                      <Badge
                        key={perm}
                        variant='secondary'
                        className='font-mono text-[11px]'
                      >
                        <KeyRound className='mr-1 h-2.5 w-2.5' />
                        {perm}
                      </Badge>
                    ))}
                  </CardContent>
                </Card>
              ))}
            </div>
          </TabsContent>
        </Tabs>

        {/* Dialog Staf Admin */}
        <Dialog open={staffFormOpen} onOpenChange={setStaffFormOpen}>
          <DialogContent className='sm:max-w-md'>
            <DialogHeader>
              <DialogTitle>
                {editingStaff
                  ? `Ubah Staf: ${editingStaff.username}`
                  : 'Tambah Staf Admin'}
              </DialogTitle>
              <DialogDescription>
                Atur peran dan pembatasan rumah sakit (opsional) untuk operator.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={handleSaveStaff} className='grid gap-3'>
              {!editingStaff && (
                <div className='space-y-1.5'>
                  <Label>Username</Label>
                  <Input
                    value={sUsername}
                    onChange={(e) => setSUsername(e.target.value)}
                    placeholder='operator_rsud'
                    required
                  />
                </div>
              )}

              <div className='space-y-1.5'>
                <Label>Nama Lengkap</Label>
                <Input
                  value={sNama}
                  onChange={(e) => setSNama(e.target.value)}
                  required
                />
              </div>

              <div className='grid gap-3 sm:grid-cols-2'>
                <div className='space-y-1.5'>
                  <Label>Role</Label>
                  <Select value={sRole} onValueChange={setSRole}>
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {roles.map((r) => (
                        <SelectItem key={r.kode} value={r.kode}>
                          {r.kode}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                {editingStaff && (
                  <div className='space-y-1.5'>
                    <Label>Status Akun</Label>
                    <Select value={sAktif} onValueChange={setSAktif}>
                      <SelectTrigger>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value='true'>Aktif</SelectItem>
                        <SelectItem value='false'>Nonaktif</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                )}
              </div>

              <div className='space-y-1.5'>
                <Label>Cakupan Rumah Sakit (Kosongkan untuk Lintas RS)</Label>
                <HospitalSelect
                  hospitals={hospitals}
                  value={sScopedRs}
                  allowClear
                  placeholder='Semua RS (Lintas Wilayah)...'
                  onChange={setSScopedRs}
                />
              </div>

              <div className='space-y-1.5'>
                <Label>
                  {editingStaff
                    ? 'Kata Sandi Baru (Kosongkan jika tetap)'
                    : 'Kata Sandi (Min. 8 karakter)'}
                </Label>
                <Input
                  type='password'
                  value={sPassword}
                  onChange={(e) => setSPassword(e.target.value)}
                  required={!editingStaff}
                  minLength={8}
                />
              </div>

              <DialogFooter className='mt-2'>
                <Button
                  type='button'
                  variant='outline'
                  onClick={() => setStaffFormOpen(false)}
                >
                  Batal
                </Button>
                <Button type='submit' disabled={savingStaff}>
                  {savingStaff ? 'Menyimpan...' : 'Simpan'}
                </Button>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>

        {/* Dialog Pasien Portal */}
        <Dialog open={patientFormOpen} onOpenChange={setPatientFormOpen}>
          <DialogContent className='sm:max-w-md'>
            <DialogHeader>
              <DialogTitle>Ubah Akun Pasien Portal</DialogTitle>
              <DialogDescription>
                Perubahan peran ke staf otomatis menyinkronkan akses ke panel
                operasional.
              </DialogDescription>
            </DialogHeader>
            <form onSubmit={handleSavePatient} className='grid gap-3'>
              <div className='grid gap-3 sm:grid-cols-2'>
                <div className='space-y-1.5'>
                  <Label>Nama Lengkap</Label>
                  <Input
                    value={pNama}
                    onChange={(e) => setPNama(e.target.value)}
                    required
                  />
                </div>
                <div className='space-y-1.5'>
                  <Label>Username</Label>
                  <Input
                    value={pUsername}
                    onChange={(e) => setPUsername(e.target.value)}
                    required
                  />
                </div>
              </div>

              <div className='grid gap-3 sm:grid-cols-2'>
                <div className='space-y-1.5'>
                  <Label>Email</Label>
                  <Input
                    type='email'
                    value={pEmail}
                    onChange={(e) => setPEmail(e.target.value)}
                    required
                  />
                </div>
                <div className='space-y-1.5'>
                  <Label>No. Telepon</Label>
                  <Input
                    value={pTelp}
                    onChange={(e) => setPTelp(e.target.value)}
                  />
                </div>
              </div>

              <div className='grid gap-3 sm:grid-cols-2'>
                <div className='space-y-1.5'>
                  <Label>Peran</Label>
                  <Select
                    value={pRole}
                    onValueChange={(v) => setPRole(v as PatientUser['role'])}
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value='pasien'>pasien</SelectItem>
                      <SelectItem value='viewer'>viewer</SelectItem>
                      <SelectItem value='operator'>operator</SelectItem>
                      <SelectItem value='superadmin'>superadmin</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className='space-y-1.5'>
                  <Label>Status Akun</Label>
                  <Select value={pAktif} onValueChange={setPAktif}>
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

              <div className='space-y-1.5'>
                <Label>Kata Sandi Baru (Opsional, min. 6 karakter)</Label>
                <Input
                  type='password'
                  value={pPassword}
                  onChange={(e) => setPPassword(e.target.value)}
                  minLength={6}
                />
              </div>

              <DialogFooter className='mt-2'>
                <Button
                  type='button'
                  variant='outline'
                  onClick={() => setPatientFormOpen(false)}
                >
                  Batal
                </Button>
                <Button type='submit' disabled={savingPatient}>
                  {savingPatient ? 'Menyimpan...' : 'Simpan'}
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
          confirmText='Ya, hapus'
          destructive
          handleConfirm={async () => {
            try {
              await confirmState.action()
            } catch (err) {
              toast.error(
                err instanceof Error ? err.message : 'Gagal menghapus akun'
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