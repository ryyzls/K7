import { Link } from '@tanstack/react-router'
import { Logo } from '@/assets/logo'
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from '@/components/ui/sidebar'

type TeamSwitcherProps = {
  teams: {
    name: string
    logo: React.ElementType
    plan: string
  }[]
}

export function TeamSwitcher({ teams }: TeamSwitcherProps) {
  const activeTeam = teams[0] ?? {
    name: 'CariSehat',
    plan: 'Panel Operasional',
  }

  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <SidebarMenuButton
          size='lg'
          asChild
          className='hover:bg-sidebar-accent/70'
        >
          <Link to='/'>
            <Logo className='size-8 rounded-lg p-1' />
            <div className='grid flex-1 text-start text-sm leading-tight'>
              <span className='truncate font-extrabold tracking-tight text-[#115e59] dark:text-sidebar-foreground'>
                {activeTeam.name === 'CariSehat' ? (
                  <>
                    Cari<span className='text-primary'>Sehat</span>
                  </>
                ) : (
                  activeTeam.name
                )}
              </span>
              <span className='truncate text-xs text-muted-foreground'>
                {activeTeam.plan}
              </span>
            </div>
          </Link>
        </SidebarMenuButton>
      </SidebarMenuItem>
    </SidebarMenu>
  )
}
