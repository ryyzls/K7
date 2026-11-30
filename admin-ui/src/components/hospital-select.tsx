import { useEffect, useRef, useState } from 'react'
import { Check, ChevronsUpDown, X } from 'lucide-react'
import { type HospitalOption } from '@/lib/admin-helpers'
import { cn } from '@/lib/utils'
import { Input } from '@/components/ui/input'

interface HospitalSelectProps {
  hospitals: HospitalOption[]
  value: string
  onChange: (value: string) => void
  placeholder?: string
  allowClear?: boolean
  disabled?: boolean
}

export function HospitalSelect({
  hospitals,
  value,
  onChange,
  placeholder = 'Cari kode atau nama rumah sakit...',
  allowClear = false,
  disabled = false,
}: HospitalSelectProps) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const wrapRef = useRef<HTMLDivElement>(null)

  const selected = hospitals.find((h) => h.id === value)

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target as Node)) {
        setOpen(false)
        setQuery('')
      }
    }
    document.addEventListener('mousedown', onDocClick)
    return () => document.removeEventListener('mousedown', onDocClick)
  }, [])

  const q = query.trim().toLowerCase()
  const filtered = q
    ? hospitals.filter(
        (h) =>
          h.id.toLowerCase().includes(q) || h.nama.toLowerCase().includes(q)
      )
    : hospitals

  const displayValue = open
    ? query
    : selected
      ? `${selected.nama} (${selected.id})`
      : value

  return (
    <div ref={wrapRef} className='relative w-full'>
      <div className='relative flex items-center'>
        <Input
          value={displayValue}
          disabled={disabled}
          placeholder={placeholder}
          className='pr-14'
          onFocus={() => {
            if (!disabled) {
              setOpen(true)
              setQuery('')
            }
          }}
          onChange={(e) => {
            setOpen(true)
            setQuery(e.target.value)
          }}
        />
        <div className='absolute right-2 flex items-center gap-1'>
          {allowClear && value && !disabled && (
            <button
              type='button'
              aria-label='Hapus filter RS'
              className='rounded p-0.5 text-muted-foreground hover:bg-muted hover:text-foreground'
              onClick={() => {
                onChange('')
                setQuery('')
                setOpen(false)
              }}
            >
              <X className='h-3.5 w-3.5' />
            </button>
          )}
          <ChevronsUpDown className='h-3.5 w-3.5 text-muted-foreground' />
        </div>
      </div>

      {open && !disabled && (
        <div className='absolute z-50 mt-1 max-h-60 w-full overflow-auto rounded-md border bg-popover p-1 text-popover-foreground shadow-md'>
          {filtered.length === 0 ? (
            <div className='px-2.5 py-2 text-xs text-muted-foreground'>
              Rumah sakit tidak ditemukan
            </div>
          ) : (
            filtered.slice(0, 60).map((h) => (
              <button
                key={h.id}
                type='button'
                className={cn(
                  'flex w-full items-center justify-between rounded-sm px-2.5 py-1.5 text-left text-xs hover:bg-accent hover:text-accent-foreground',
                  h.id === value && 'bg-accent font-medium'
                )}
                onClick={() => {
                  onChange(h.id)
                  setQuery('')
                  setOpen(false)
                }}
              >
                <div className='min-w-0 pr-2'>
                  <div className='truncate'>{h.nama}</div>
                  <div className='font-mono text-[11px] text-muted-foreground'>
                    {h.id}
                  </div>
                </div>
                {h.id === value && <Check className='h-3.5 w-3.5 shrink-0' />}
              </button>
            ))
          )}
        </div>
      )}
    </div>
  )
}