import { Link } from '@tanstack/react-router'
import {
  FileText,
  Globe,
  LogOut,
  ShieldCheck,
  Users,
} from 'lucide-react'
import { hasPermission } from '@/lib/admin-api'
import useDialogState from '@/hooks/use-dialog-state'
import { useAuthStore } from '@/stores/auth-store'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { SignOutDialog } from '@/components/sign-out-dialog'

function getInitials(name?: string, username?: string): string {
  const source = (name || username || 'OP').trim()
  const parts = source.split(/\s+/).filter(Boolean)
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase()
  }
  return source.slice(0, 2).toUpperCase()
}

export function ProfileDropdown() {
  const [open, setOpen] = useDialogState()
  const { auth } = useAuthStore()
  const user = auth.user

  const displayName = user?.nama_lengkap || user?.username || 'Operator RS'
  const username = user?.username || 'staff'
  const role = user?.role_kode || 'operator'
  const initials = getInitials(user?.nama_lengkap, user?.username)

  return (
    <>
      <DropdownMenu modal={false}>
        <DropdownMenuTrigger asChild>
          <Button
            variant='ghost'
            className='relative h-8 gap-2 rounded-full pl-1 pr-2.5 hover:bg-accent/60'
          >
            <Avatar className='h-7 w-7 border border-primary/25'>
              <AvatarFallback className='bg-primary/12 text-[11px] font-bold text-primary'>
                {initials}
              </AvatarFallback>
            </Avatar>
            <span className='hidden text-left text-xs font-medium sm:inline-block'>
              {username}
            </span>
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent className='w-64' align='end' forceMount>
          <DropdownMenuLabel className='font-normal'>
            <div className='flex flex-col gap-1.5'>
              <div className='flex items-center justify-between gap-2'>
                <p className='truncate text-sm font-semibold leading-none'>
                  {displayName}
                </p>
                <Badge
                  variant='outline'
                  className='border-primary/30 bg-primary/10 font-mono text-[10px] text-primary'
                >
                  {role}
                </Badge>
              </div>
              <p className='font-mono text-xs leading-none text-muted-foreground'>
                @{username}
                {user?.scoped_rs_id ? ` · ${user.scoped_rs_id}` : ' · Lintas RS'}
              </p>
            </div>
          </DropdownMenuLabel>
          <DropdownMenuSeparator />
          <DropdownMenuGroup>
            <DropdownMenuItem asChild>
              <a href='/' target='_blank' rel='noreferrer'>
                <Globe className='mr-2 h-4 w-4' />
                Portal Publik CariSehat
              </a>
            </DropdownMenuItem>
            {hasPermission(user, 'user.manage') && (
              <DropdownMenuItem asChild>
                <Link to='/users'>
                  <Users className='mr-2 h-4 w-4' />
                  Pengguna & Hak Akses
                </Link>
              </DropdownMenuItem>
            )}
            {hasPermission(user, 'audit.read') && (
              <DropdownMenuItem asChild>
                <Link to='/audit'>
                  <FileText className='mr-2 h-4 w-4' />
                  Log Aktivitas Sistem
                </Link>
              </DropdownMenuItem>
            )}
          </DropdownMenuGroup>
          <DropdownMenuSeparator />
          <div className='flex items-center gap-1.5 px-2 py-1.5 text-[11px] text-muted-foreground'>
            <ShieldCheck className='h-3.5 w-3.5 text-primary' />
            <span>Sesi terenkripsi & diaudit</span>
          </div>
          <DropdownMenuSeparator />
          <DropdownMenuItem variant='destructive' onClick={() => setOpen(true)}>
            <LogOut className='mr-2 h-4 w-4' />
            Keluar dari Panel
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>

      <SignOutDialog open={!!open} onOpenChange={setOpen} />
    </>
  )
}