import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRef, useState } from 'react'
import { ApiError, uploadDocument } from '../api'

type Props = {
  /** Se llama con el id del documento que ya existía cuando la API responde 409. */
  onDuplicate: (documentId: string) => void
}

type Message = { kind: 'ok' | 'error' | 'info'; text: string }

const COLORS: Record<Message['kind'], string> = {
  ok: 'text-emerald-700',
  error: 'text-red-700',
  info: 'text-indigo-700',
}

export function UploadForm({ onDuplicate }: Props) {
  const queryClient = useQueryClient()
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const [messages, setMessages] = useState<Message[]>([])

  const upload = useMutation({ mutationFn: uploadDocument })

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return
    const results: Message[] = []

    // De uno en uno: así cada archivo tiene su mensaje y no saturamos la API.
    for (const file of Array.from(files)) {
      try {
        await upload.mutateAsync(file)
        results.push({ kind: 'ok', text: `${file.name}: subido, procesando…` })
      } catch (error) {
        results.push(describeError(file.name, error, onDuplicate))
      }
    }

    setMessages(results)
    // La lista tiene que enterarse de los documentos nuevos (y empezar el polling).
    queryClient.invalidateQueries({ queryKey: ['documents'] })
    if (inputRef.current) inputRef.current.value = ''
  }

  return (
    <div className="space-y-2">
      <label
        onDragOver={(event) => {
          event.preventDefault() // sin esto el navegador abre el archivo
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault()
          setDragging(false)
          handleFiles(event.dataTransfer.files)
        }}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed p-6 text-center text-sm transition ${
          dragging ? 'border-indigo-400 bg-indigo-50' : 'border-slate-300 bg-white hover:bg-slate-50'
        }`}
      >
        <span className="font-medium">
          {upload.isPending ? 'Subiendo…' : 'Arrastra aquí tus archivos o pulsa para elegirlos'}
        </span>
        <span className="mt-1 text-xs text-slate-500">PDF, TXT o MD · máximo 20 MB</span>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".pdf,.txt,.md"
          className="sr-only"
          aria-label="Subir documentos"
          disabled={upload.isPending}
          onChange={(event) => handleFiles(event.target.files)}
        />
      </label>

      {messages.map((message, index) => (
        <p key={index} className={`text-sm ${COLORS[message.kind]}`}>
          {message.text}
        </p>
      ))}
    </div>
  )
}

function describeError(
  filename: string,
  error: unknown,
  onDuplicate: (documentId: string) => void,
): Message {
  if (error instanceof ApiError) {
    if (error.status === 409 && error.body.document_id) {
      onDuplicate(error.body.document_id)
      return { kind: 'info', text: `${filename}: ya lo tenías, te lo marco en la lista.` }
    }
    // 400, 413 y 415 ya traen un mensaje claro de la API.
    return { kind: 'error', text: `${filename}: ${error.message}` }
  }
  return { kind: 'error', text: `${filename}: no se pudo conectar con la API.` }
}
