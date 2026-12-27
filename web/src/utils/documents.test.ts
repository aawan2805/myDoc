import { describe, expect, it } from 'vitest'
import type { DocumentListItem, DocumentStatus } from '../types'
import { progressPercent, shouldPoll } from './documents'

function doc(status: DocumentStatus): DocumentListItem {
  return {
    id: status,
    filename: `${status}.pdf`,
    description: null,
    status,
    created_at: '2026-12-26T10:00:00Z',
    updated_at: '2026-12-26T10:00:00Z',
    error: null,
    chunks_total: 0,
    chunks_done: 0,
  }
}

describe('progressPercent', () => {
  it('calcula el porcentaje redondeado', () => {
    expect(progressPercent(1, 3)).toBe(33)
    expect(progressPercent(4, 4)).toBe(100)
  })

  it('devuelve null si aún no hay chunks (y no NaN)', () => {
    expect(progressPercent(0, 0)).toBeNull()
  })
})

describe('shouldPoll', () => {
  it('sigue preguntando mientras algo esté en pending o processing', () => {
    expect(shouldPoll([doc('ready'), doc('pending')])).toBe(true)
    expect(shouldPoll([doc('processing')])).toBe(true)
  })

  it('para cuando todo está ready o failed', () => {
    expect(shouldPoll([doc('ready'), doc('failed')])).toBe(false)
  })

  it('no pregunta si no hay datos o la lista está vacía', () => {
    expect(shouldPoll(undefined)).toBe(false)
    expect(shouldPoll([])).toBe(false)
  })
})
