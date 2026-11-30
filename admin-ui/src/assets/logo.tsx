import { type ImgHTMLAttributes } from 'react'
import { cn } from '@/lib/utils'

export function Logo({
  className,
  alt = 'Logo CariSehat',
  ...props
}: ImgHTMLAttributes<HTMLImageElement>) {
  return (
    <span
      className={cn(
        'inline-flex size-9 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-primary/25 bg-white p-1 shadow-xs',
        className
      )}
    >
      <img
        src='/images/cari-sehat-icon.png'
        alt={alt}
        className='h-full w-full object-contain'
        {...props}
      />
    </span>
  )
}
