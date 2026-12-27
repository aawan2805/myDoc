// Las mismas formas que los schemas de Pydantic (app/schemas.py).
// Si cambias uno, cambia el otro.

export type DocumentStatus = 'pending' | 'processing' | 'ready' | 'failed'

export type Document = {
  id: string
  filename: string
  description: string | null
  status: DocumentStatus
  created_at: string
  updated_at: string
  error: string | null
}

export type DocumentListItem = Document & {
  chunks_total: number
  chunks_done: number
}

export type ChunkOut = {
  id: string
  chunk_index: number
  content: string
  page: number | null
  distance: number
}

export type SourceOut = {
  document: Document
  chunks: ChunkOut[]
}

export type AskOut = {
  question: string
  answer: string
  answer_at: string
  sources: SourceOut[]
}
