import { Logo } from '@/assets/logo'

type AuthLayoutProps = {
  children: React.ReactNode
}

export function AuthLayout({ children }: AuthLayoutProps) {
  return (
    <div className='container grid h-svh max-w-none items-center justify-center bg-gradient-to-b from-[#f0fdfa] via-[#f8fafc] to-[#f8fafc] dark:from-background dark:via-background dark:to-background'>
      <div className='mx-auto flex w-full flex-col justify-center space-y-2 py-8 sm:p-8'>
        <div className='mb-4 flex items-center justify-center gap-2.5'>
          <Logo className='size-10' />
          <div className='flex flex-col'>
            <h1 className='text-xl leading-none font-extrabold tracking-tight text-[#115e59] dark:text-foreground'>
              Cari<span className='text-primary'>Sehat</span>
            </h1>
            <span className='mt-1 text-[10px] font-semibold tracking-[0.14em] text-muted-foreground uppercase'>
              Panel Operasional
            </span>
          </div>
        </div>
        {children}
      </div>
    </div>
  )
}
