// Lógica pura (sin React): fácil de probar y de entender.

import type { DocumentListItem, DocumentStatus } from '../types'

/** Estados en los que el worker todavía está trabajando. */
export function isInProgress(status: DocumentStatus): boolean {
  return status === 'pending' || status === 'processing'
}

/** ¿Hay que seguir preguntando a la API? Solo si algo sigue en marcha. */
export function shouldPoll(documents: DocumentListItem[] | undefined): boolean {
  return (documents ?? []).some((document) => isInProgress(document.status))
}

/**
 * Porcentaje de chunks con embedding, o null si aún no se ha troceado.
 * Ojo: 0 / 0 en JavaScript da NaN, no 0. Por eso el caso total = 0 va aparte.
 */
export function progressPercent(done: number, total: number): number | null {
  if (total === 0) return null
  return Math.round((done / total) * 100)
}
