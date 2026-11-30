import { Link } from '@tanstack/react-router'
import {
  ChevronsUpDown,
  FileText,
  Globe,
  LogOut,
  Users,
} from 'lucide-react'
import { hasPermission } from '@/lib/admin-api'
import useDialogState from '@/hooks/use-dialog-state'
import { useAuthStore } from '@/stores/auth-store'
import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  useSidebar,
} from '@/components/ui/sidebar'
import { SignOutDialog } from '@/components/sign-out-dialog'

type NavUserProps = {
  user?: {
    name: string
    email: string
    avatar: string
  }
}

export function NavUser({ user: fallback }: NavUserProps) {
  const { isMobile } = useSidebar()
  const [open, setOpen] = useDialogState()
  const { auth } = useAuthStore()
  const activeUser = auth.user

  const displayName =
    activeUser?.nama_lengkap || fallback?.name || 'Operator CariSehat'
  const subLabel = activeUser
    ? `@${activeUser.username} · ${activeUser.role_kode}`
    : fallback?.email || 'staff@carisehat'
  const initials = displayName
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0])
    .join('')
    .toUpperCase() || 'OP'

  return (
    <>
      <SidebarMenu>
        <SidebarMenuItem>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <SidebarMenuButton
                size='lg'
                className='data-[state=open]:bg-sidebar-accent data-[state=open]:text-sidebar-accent-foreground'
              >
                <Avatar className='h-8 w-8 rounded-lg border border-primary/25'>
                  <AvatarFallback className='rounded-lg bg-primary/12 text-xs font-bold text-primary'>
                    {initials}
                  </AvatarFallback>
                </Avatar>
                <div className='grid flex-1 text-start text-sm leading-tight'>
                  <span className='truncate font-semibold'>{displayName}</span>
                  <span className='truncate font-mono text-[11px] text-muted-foreground'>
                    {subLabel}
                  </span>
                </div>
                <ChevronsUpDown className='ms-auto size-4 text-muted-foreground' />
              </SidebarMenuButton>
            </DropdownMenuTrigger>
            <DropdownMenuContent
              className='w-(--radix-dropdown-menu-trigger-width) min-w-56 rounded-lg'
              side={isMobile ? 'bottom' : 'right'}
              align='end'
              sideOffset={4}
            >
              <DropdownMenuLabel className='p-0 font-normal'>
                <div className='flex items-center gap-2 px-1.5 py-1.5 text-start text-sm'>
                  <Avatar className='h-8 w-8 rounded-lg border border-primary/25'>
                    <AvatarFallback className='rounded-lg bg-primary/12 text-xs font-bold text-primary'>
                      {initials}
                    </AvatarFallback>
                  </Avatar>
                  <div className='grid flex-1 text-start text-sm leading-tight'>
                    <span className='truncate font-semibold'>{displayName}</span>
                    <span className='truncate font-mono text-[11px] text-muted-foreground'>
                      {subLabel}
                    </span>
                  </div>
                </div>
              </DropdownMenuLabel>
              <DropdownMenuSeparator />
              <DropdownMenuGroup>
                <DropdownMenuItem asChild>
                  <a href='/' target='_blank' rel='noreferrer'>
                    <Globe />
                    Portal Publik CariSehat
                  </a>
                </DropdownMenuItem>
                {hasPermission(activeUser, 'user.manage') && (
                  <DropdownMenuItem asChild>
                    <Link to='/users'>
                      <Users />
                      Pengguna & Hak Akses
                    </Link>
                  </DropdownMenuItem>
                )}
                {hasPermission(activeUser, 'audit.read') && (
                  <DropdownMenuItem asChild>
                    <Link to='/audit'>
                      <FileText />
                      Log Aktivitas
                    </Link>
                  </DropdownMenuItem>
                )}
              </DropdownMenuGroup>
              <DropdownMenuSeparator />
              <DropdownMenuItem
                variant='destructive'
                onClick={() => setOpen(true)}
              >
                <LogOut />
                Keluar
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </SidebarMenuItem>
      </SidebarMenu>

      <SignOutDialog open={!!open} onOpenChange={setOpen} />
    </>
  )
}