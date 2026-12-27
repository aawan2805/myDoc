import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { mockFetch, renderWithQuery } from '../test-utils'
import { AskPanel } from './AskPanel'

afterEach(() => vi.unstubAllGlobals())

const answer = {
  question: '¿Dónde vivo?',
  answer: 'Según empadronamiento.pdf, en Calle Falsa 123.',
  answer_at: '2026-12-26T10:00:00Z',
  sources: [
    {
      document: { id: 'd1', filename: 'empadronamiento.pdf' },
      chunks: [{ id: 'c1', chunk_index: 0, content: 'Domicilio: Calle Falsa 123', page: 1, distance: 0.2 }],
    },
  ],
}

describe('AskPanel', () => {
  it('envía la pregunta en el body y enseña la respuesta con sus fuentes', async () => {
    const fetchMock = mockFetch({ status: 200, body: answer })
    renderWithQuery(<AskPanel />)

    await userEvent.type(screen.getByLabelText('Pregunta'), '¿Dónde vivo?')
    await userEvent.click(screen.getByRole('button', { name: 'Preguntar' }))

    expect(await screen.findByText(answer.answer)).toBeInTheDocument()
    expect(screen.getByText(/Fuentes \(1 documento, 1 fragmento\)/)).toBeInTheDocument()
    expect(screen.getByText('Domicilio: Calle Falsa 123')).toBeInTheDocument()
    expect(screen.getByText(/parecido 80%/)).toBeInTheDocument()
    const [, init] = fetchMock.mock.calls[0]
    expect(JSON.parse(init.body)).toEqual({ question: '¿Dónde vivo?' })
  })

  it('no deja enviar una pregunta vacía', () => {
    renderWithQuery(<AskPanel />)

    expect(screen.getByRole('button', { name: 'Preguntar' })).toBeDisabled()
  })

  it('explica qué pasa si Ollama está apagado (503)', async () => {
    mockFetch({ status: 503, body: { detail: 'Modelo LLM no se encuentra disponible en estos momentos.' } })
    renderWithQuery(<AskPanel />)

    await userEvent.type(screen.getByLabelText('Pregunta'), 'hola')
    await userEvent.click(screen.getByRole('button', { name: 'Preguntar' }))

    expect(await screen.findByText('Ollama no está disponible. ¿Está encendido?')).toBeInTheDocument()
  })
})
