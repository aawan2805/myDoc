import { useEffect, useState } from 'react'
import { getHealth, type Health } from './api'

function App() {
  // null = todavía no ha respondido
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState<string | null>(null)

  // Se ejecuta una vez, al montar el componente.
  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch(() => setError('No se puede conectar con la API.'))
  }, [])

  return (
    <main>
      <h1>myDoc</h1>
      <p className="subtitle">Pregunta a tus documentos personales.</p>

      <section className="card">
        <h2>Estado del sistema</h2>
        {error && <p className="error">{error}</p>}
        {!error && !health && <p>Comprobando…</p>}
        {health && (
          <p className={health.status === 'ok' ? 'ok' : 'error'}>
            API: {health.status} · Base de datos: {health.database ?? '-'}
          </p>
        )}
      </section>
    </main>
  )
}

export default App
