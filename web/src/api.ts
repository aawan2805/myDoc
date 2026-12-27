// Todas las llamadas a la API pasan por aquí. Los componentes no hacen fetch
// directamente: así, si mañana cambia la URL o añadimos autenticación,
// se toca un solo archivo.

import type { AskOut, Document, DocumentListItem } from './types'

const BASE_URL = '/api'

/** Error de la API con su código HTTP y el cuerpo de la respuesta. */
export class ApiError extends Error {
  status: number
  body: { detail?: unknown; document_id?: string }

  constructor(status: number, body: ApiError['body']) {
    super(typeof body.detail === 'string' ? body.detail : `Error ${status}`)
    this.status = status
    this.body = body
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, init)
  if (!response.ok) {
    // Nuestra API siempre responde {"detail": ...}; si no es JSON (p. ej. el
    // proxy no llega a la API), seguimos con un cuerpo vacío.
    const body = await response.json().catch(() => ({}))
    throw new ApiError(response.status, body)
  }
  return response.json()
}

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

export function getDocuments(): Promise<DocumentListItem[]> {
  return request('/documents')
}

export function uploadDocument(file: File): Promise<Document> {
  const form = new FormData()
  form.append('file', file)
  // Sin Content-Type: el navegador pone multipart/form-data con su "boundary".
  return request('/documents', { method: 'POST', body: form })
}

export function askQuestion(question: string): Promise<AskOut> {
  return request('/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
}
