import { useEffect, useRef } from 'react'
import { isInProgress } from '../utils/documents'
import type { DocumentListItem } from '../types'
import { ProgressBar } from './ProgressBar'
import { StatusBadge } from './StatusBadge'

type Props = {
  document: DocumentListItem
  highlighted: boolean
}

export function DocumentRow({ document, highlighted }: Props) {
  const ref = useRef<HTMLLIElement>(null)

  // Si nos piden resaltar esta fila (p. ej. tras un 409), la llevamos a la vista.
  useEffect(() => {
    if (highlighted) ref.current?.scrollIntoView?.({ behavior: 'smooth', block: 'center' })
  }, [highlighted])

  return (
    <li
      ref={ref}
      className={`space-y-1.5 rounded-lg border bg-white p-3 transition ${
        highlighted ? 'border-indigo-400 ring-2 ring-indigo-200' : 'border-slate-200'
      }`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="truncate font-medium" title={document.filename}>
          {document.filename}
        </span>
        <StatusBadge status={document.status} />
      </div>

      {isInProgress(document.status) && (
        <ProgressBar done={document.chunks_done} total={document.chunks_total} />
      )}

      {document.status === 'failed' && document.error && (
        <p className="text-xs break-words text-red-700">{document.error}</p>
      )}

      <p className="text-xs text-slate-400">
        {new Date(document.created_at).toLocaleString('es-ES')}
      </p>
    </li>
  )
}
