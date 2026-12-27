import type { DocumentStatus } from '../types'

const STYLES: Record<DocumentStatus, { label: string; className: string }> = {
  pending: { label: 'En cola', className: 'bg-slate-100 text-slate-700' },
  processing: { label: 'Procesando', className: 'bg-amber-100 text-amber-800' },
  ready: { label: 'Listo', className: 'bg-emerald-100 text-emerald-800' },
  failed: { label: 'Error', className: 'bg-red-100 text-red-800' },
}

export function StatusBadge({ status }: { status: DocumentStatus }) {
  const { label, className } = STYLES[status]
  return (
    <span className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-medium ${className}`}>
      {label}
    </span>
  )
}
