import { useQuery } from '@tanstack/react-query'
import { getDocuments } from '../api'
import { shouldPoll } from '../utils/documents'
import { DocumentRow } from './DocumentRow'

const POLL_MS = 2500

export function DocumentList({ highlightedId }: { highlightedId: string | null }) {
  const { data, isPending, isError } = useQuery({
    queryKey: ['documents'],
    queryFn: getDocuments,
    // Polling: mientras quede algo en pending/processing, preguntamos cada 2,5 s.
    // Cuando todo está ready o failed, devuelve false y se deja de preguntar.
    refetchInterval: (query) => (shouldPoll(query.state.data) ? POLL_MS : false),
  })

  if (isPending) return <p className="text-sm text-slate-500">Cargando documentos…</p>
  if (isError) return <p className="text-sm text-red-700">No se pudo cargar la lista.</p>
  if (data.length === 0) {
    return <p className="text-sm text-slate-500">Todavía no has subido ningún documento.</p>
  }

  return (
    <ul className="space-y-2">
      {data.map((document) => (
        <DocumentRow
          key={document.id}
          document={document}
          highlighted={document.id === highlightedId}
        />
      ))}
    </ul>
  )
}
