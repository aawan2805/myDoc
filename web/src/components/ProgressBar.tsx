import { progressPercent } from '../utils/documents'

type Props = { done: number; total: number }

export function ProgressBar({ done, total }: Props) {
  const percent = progressPercent(done, total)

  if (percent === null) {
    return <p className="text-xs text-slate-500">Preparando…</p>
  }

  return (
    <div className="flex items-center gap-2">
      <div
        className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-200"
        role="progressbar"
        aria-valuenow={percent}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div className="h-full bg-amber-500 transition-all" style={{ width: `${percent}%` }} />
      </div>
      <span className="w-20 text-right text-xs text-slate-500">
        {done}/{total} · {percent}%
      </span>
    </div>
  )
}
