import { useState } from 'react'
import { AskPanel } from './components/AskPanel'
import { DocumentList } from './components/DocumentList'
import { UploadForm } from './components/UploadForm'

function App() {
  // El documento que queremos resaltar en la lista (p. ej. tras subir un duplicado).
  // Vive aquí porque lo usan dos componentes hermanos: UploadForm y DocumentList.
  const [highlightedId, setHighlightedId] = useState<string | null>(null)

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-6xl px-4 py-4">
          <h1 className="text-xl font-semibold">myDoc</h1>
          <p className="text-sm text-slate-500">Pregunta a tus documentos personales.</p>
        </div>
      </header>

      {/* Una columna en el móvil, dos a partir de pantallas medianas (md:). */}
      <main className="mx-auto grid max-w-6xl gap-8 px-4 py-6 md:grid-cols-2">
        <section className="space-y-4">
          <h2 className="text-sm font-semibold tracking-wide text-slate-500 uppercase">
            Mis documentos
          </h2>
          <UploadForm onDuplicate={setHighlightedId} />
          <DocumentList highlightedId={highlightedId} />
        </section>

        <section className="space-y-4">
          <h2 className="text-sm font-semibold tracking-wide text-slate-500 uppercase">
            Preguntar
          </h2>
          <AskPanel />
        </section>
      </main>
    </div>
  )
}

export default App
