import { useSearch } from '@tanstack/react-router'
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { AuthLayout } from '../auth-layout'
import { UserAuthForm } from './components/user-auth-form'

export function SignIn() {
  const { redirect } = useSearch({ from: '/(auth)/sign-in' })

  return (
    <AuthLayout>
      <Card className='max-w-sm gap-4'>
        <CardHeader>
          <CardTitle className='text-lg tracking-tight'>
            Panel Operasional CariSehat
          </CardTitle>
          <CardDescription>
            Masuk dengan akun staf untuk mengelola pemesanan kamar, kuota IGD,
            jadwal dokter, dan antrean pasien.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <UserAuthForm redirectTo={redirect} />
        </CardContent>
        <CardFooter>
          <p className='text-xs text-muted-foreground'>
            Akses khusus staf dan operator terotorisasi CariSehat Sumatera
            Utara.
          </p>
        </CardFooter>
      </Card>
    </AuthLayout>
  )
}