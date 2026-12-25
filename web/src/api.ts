// Todas las llamadas a la API pasan por aquí. Los componentes no hacen fetch
// directamente: así, si mañana cambia la URL o añadimos autenticación,
// se toca un solo archivo.

const BASE_URL = '/api'

export type Health = {
  status: string
  database?: string
  pgvector?: string
}

export async function getHealth(): Promise<Health> {
  const response = await fetch(`${BASE_URL}/health`)
  // /health devuelve JSON también cuando falla (503), así que lo leemos igual.
  return response.json()
}
