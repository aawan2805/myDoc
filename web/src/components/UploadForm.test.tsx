import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { mockFetch, renderWithQuery } from '../test-utils'
import { UploadForm } from './UploadForm'

afterEach(() => vi.unstubAllGlobals())

function file(name = 'notas.txt') {
  return new File(['hola'], name, { type: 'text/plain' })
}

describe('UploadForm', () => {
  it('sube el archivo y lo confirma', async () => {
    const fetchMock = mockFetch({ status: 202, body: { id: '1', filename: 'notas.txt', status: 'pending' } })
    renderWithQuery(<UploadForm onDuplicate={() => {}} />)

    await userEvent.upload(screen.getByLabelText('Subir documentos'), file())

    expect(await screen.findByText('notas.txt: subido, procesando…')).toBeInTheDocument()
    expect(fetchMock).toHaveBeenCalledWith('/api/documents', expect.objectContaining({ method: 'POST' }))
  })

  it('si ya existe (409), avisa y pide resaltar el documento', async () => {
    mockFetch({ status: 409, body: { detail: 'Este documento ya se había subido.', document_id: 'abc' } })
    const onDuplicate = vi.fn()
    renderWithQuery(<UploadForm onDuplicate={onDuplicate} />)

    await userEvent.upload(screen.getByLabelText('Subir documentos'), file())

    expect(await screen.findByText(/ya lo tenías/)).toBeInTheDocument()
    expect(onDuplicate).toHaveBeenCalledWith('abc')
  })

  it('enseña el mensaje de la API en otros errores (415)', async () => {
    mockFetch({ status: 415, body: { detail: 'El archivo no es un PDF válido.' } })
    renderWithQuery(<UploadForm onDuplicate={() => {}} />)

    await userEvent.upload(screen.getByLabelText('Subir documentos'), file('falso.pdf'))

    expect(await screen.findByText('falso.pdf: El archivo no es un PDF válido.')).toBeInTheDocument()
  })
})
