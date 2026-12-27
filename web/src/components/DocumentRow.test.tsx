import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { DocumentListItem } from '../types'
import { DocumentRow } from './DocumentRow'

const base: DocumentListItem = {
  id: '1',
  filename: 'certificado.pdf',
  description: null,
  status: 'processing',
  created_at: '2026-12-26T10:00:00Z',
  updated_at: '2026-12-26T10:00:00Z',
  error: null,
  chunks_total: 4,
  chunks_done: 1,
}

describe('DocumentRow', () => {
  it('muestra el progreso mientras se procesa', () => {
    render(<DocumentRow document={base} highlighted={false} />)

    expect(screen.getByText('Procesando')).toBeInTheDocument()
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '25')
  })

  it('muestra "Preparando…" si aún no se ha troceado', () => {
    render(<DocumentRow document={{ ...base, chunks_total: 0 }} highlighted={false} />)

    expect(screen.getByText('Preparando…')).toBeInTheDocument()
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
  })

  it('muestra el motivo cuando ha fallado', () => {
    const failed = { ...base, status: 'failed' as const, error: 'El documento no contiene texto' }
    render(<DocumentRow document={failed} highlighted={false} />)

    expect(screen.getByText('Error')).toBeInTheDocument()
    expect(screen.getByText('El documento no contiene texto')).toBeInTheDocument()
    expect(screen.queryByRole('progressbar')).not.toBeInTheDocument()
  })
})
