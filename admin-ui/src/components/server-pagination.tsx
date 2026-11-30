import { ChevronLeft, ChevronRight } from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'

interface ServerPaginationProps {
  total: number
  page: number
  limit: number
  onPageChange: (page: number) => void
  onLimitChange: (limit: number) => void
}

function buildPageNumbers(current: number, totalPages: number): Array<number | '...'> {
  if (totalPages <= 7) {
    return Array.from({ length: totalPages }, (_, i) => i + 1)
  }
  if (current <= 3) return [1, 2, 3, 4, '...', totalPages]
  if (current >= totalPages - 2) {
    return [1, '...', totalPages - 3, totalPages - 2, totalPages - 1, totalPages]
  }
  return [1, '...', current - 1, current, current + 1, '...', totalPages]
}

export function ServerPagination({
  total,
  page,
  limit,
  onPageChange,
  onLimitChange,
}: ServerPaginationProps) {
  const safeTotal = Math.max(0, Number(total) || 0)
  const safeLimit = Math.max(1, Number(limit) || 10)
  const totalPages = Math.max(1, Math.ceil(safeTotal / safeLimit))
  const safePage = Math.min(Math.max(1, Number(page) || 1), totalPages)
  const startIdx = safeTotal === 0 ? 0 : (safePage - 1) * safeLimit + 1
  const endIdx = Math.min(safeTotal, safePage * safeLimit)
  const pages = buildPageNumbers(safePage, totalPages)

  return (
    <div className='flex flex-wrap items-center justify-between gap-3 border-t px-4 py-3 text-xs'>
      <div className='flex flex-wrap items-center gap-3'>
        <span className='font-mono text-muted-foreground'>
          {startIdx}–{endIdx} dari {safeTotal}
        </span>
        <div className='flex items-center gap-2'>
          <span className='text-muted-foreground'>Per halaman</span>
          <Select
            value={String(safeLimit)}
            onValueChange={(val) => onLimitChange(Number(val) || 10)}
          >
            <SelectTrigger className='h-8 w-[72px] text-xs'>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {[10, 20, 50].map((n) => (
                <SelectItem key={n} value={String(n)}>
                  {n}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className='flex flex-wrap items-center gap-1'>
        <Button
          type='button'
          variant='outline'
          size='sm'
          className='h-8 px-2.5 text-xs'
          disabled={safePage <= 1 || safeTotal === 0}
          onClick={() => onPageChange(safePage - 1)}
        >
          <ChevronLeft className='mr-1 h-3.5 w-3.5' />
          Sebelumnya
        </Button>

        {pages.map((p, idx) =>
          p === '...' ? (
            <span key={`e-${idx}`} className='px-1.5 text-muted-foreground'>
              &hellip;
            </span>
          ) : (
            <Button
              key={p}
              type='button'
              variant={p === safePage ? 'default' : 'outline'}
              size='sm'
              className='h-8 w-8 p-0 font-mono text-xs'
              disabled={p === safePage}
              onClick={() => onPageChange(p)}
            >
              {p}
            </Button>
          )
        )}

        <Button
          type='button'
          variant='outline'
          size='sm'
          className='h-8 px-2.5 text-xs'
          disabled={safePage >= totalPages || safeTotal === 0}
          onClick={() => onPageChange(safePage + 1)}
        >
          Berikutnya
          <ChevronRight className='ml-1 h-3.5 w-3.5' />
        </Button>
      </div>
    </div>
  )
}