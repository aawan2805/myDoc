import { useMutation } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { ApiError, askQuestion } from '../api'
import { AnswerCard } from './AnswerCard'

export function AskPanel() {
  const [question, setQuestion] = useState('')
  const ask = useMutation({ mutationFn: askQuestion })

  function handleSubmit(event: FormEvent) {
    event.preventDefault() // sin esto, el formulario recarga la página
    const trimmed = question.trim()
    if (trimmed) ask.mutate(trimmed)
  }

  return (
    <div className="space-y-3">
      <form onSubmit={handleSubmit} className="space-y-2">
        <textarea
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          onKeyDown={(event) => {
            // Enter envía; Shift+Enter hace salto de línea.
            if (event.key === 'Enter' && !event.shiftKey) handleSubmit(event)
          }}
          rows={3}
          placeholder="¿Dónde estoy empadronado?"
          aria-label="Pregunta"
          className="w-full resize-none rounded-lg border border-slate-300 bg-white p-3 text-sm focus:border-indigo-400 focus:ring-2 focus:ring-indigo-200 focus:outline-none"
        />
        <div className="flex justify-end">
          <button
            type="submit"
            disabled={ask.isPending || !question.trim()}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {ask.isPending ? 'Pensando…' : 'Preguntar'}
          </button>
        </div>
      </form>

      {ask.isError && <p className="text-sm text-red-700">{describeError(ask.error)}</p>}
      {ask.isSuccess && <AnswerCard result={ask.data} />}
    </div>
  )
}

function describeError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 503) return 'Ollama no está disponible. ¿Está encendido?'
    if (error.status === 504) return 'El modelo ha tardado demasiado en responder. Prueba otra vez.'
    return error.message
  }
  return 'No se pudo conectar con la API.'
}
