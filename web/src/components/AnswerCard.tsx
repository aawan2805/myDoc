import type { AskOut } from '../types'

export function AnswerCard({ result }: { result: AskOut }) {
  const totalChunks = result.sources.reduce((sum, source) => sum + source.chunks.length, 0)

  return (
    <article className="space-y-3 rounded-lg border border-slate-200 bg-white p-4">
      <p className="whitespace-pre-line">{result.answer}</p>

      {result.sources.length > 0 && (
        // <details> despliega/pliega sin JavaScript.
        <details className="text-sm">
          <summary className="cursor-pointer text-slate-600 select-none">
            Fuentes ({result.sources.length} documento{result.sources.length > 1 ? 's' : ''},{' '}
            {totalChunks} fragmento{totalChunks > 1 ? 's' : ''})
          </summary>
          <ul className="mt-2 space-y-3">
            {result.sources.map((source) => (
              <li key={source.document.id}>
                <p className="font-medium">{source.document.filename}</p>
                <ul className="mt-1 space-y-1">
                  {source.chunks.map((chunk) => (
                    <li key={chunk.id} className="rounded bg-slate-50 p-2">
                      <p className="mb-1 text-xs text-slate-500">
                        {chunk.page ? `Página ${chunk.page} · ` : ''}
                        {/* distancia coseno: 0 = idéntico. La mostramos como "parecido". */}
                        parecido {Math.round((1 - chunk.distance) * 100)}%
                      </p>
                      <p className="max-h-40 overflow-y-auto whitespace-pre-line text-slate-700">{chunk.content}</p>
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        </details>
      )}
    </article>
  )
}
