'use client'

import { useId, useState } from 'react'
import { BookOpen, Briefcase, ChevronDown, GraduationCap } from 'lucide-react'
import { cn } from '@/lib/utils'

type Props = {
  title: string
  match: number
  exams: string
  description: string
  pitfalls: string[]
  scope?: 'широкое' | 'прикладное' | string | null
}

export function ProfessionCard({ title, match, exams, description, pitfalls, scope }: Props) {
  const [open, setOpen] = useState(false)
  const id = useId()

  const normalizedScope = (scope || '').toLowerCase()
  const isBroad = normalizedScope === 'широкое'
  const isApplied = normalizedScope === 'прикладное'

  return (
    <article className="flex min-w-0 flex-col gap-3 rounded-2xl border border-border bg-card p-5 shadow-card">
      <div className="flex flex-col items-start gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full bg-mint px-2.5 py-1 text-xs font-semibold text-mint-foreground">
            {match}% совпадение
          </span>

          {(isBroad || isApplied) && (
            <span
              className={cn(
                'inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-xs font-semibold',
                isBroad
                  ? 'border-primary/25 bg-accent text-accent-foreground'
                  : 'border-warning/30 bg-warning-soft text-warning-foreground',
              )}
            >
              {isBroad ? (
                <>
                  <BookOpen className="size-3" aria-hidden="true" />
                  Широкое направление
                </>
              ) : (
                <>
                  <Briefcase className="size-3" aria-hidden="true" />
                  Прикладная профессия
                </>
              )}
            </span>
          )}
        </div>

        <h3 className="text-base leading-snug font-semibold text-balance">{title}</h3>
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted" aria-hidden="true">
        <div className="h-full rounded-full bg-primary" style={{ width: `${match}%` }} />
      </div>
      <p className="text-sm leading-relaxed text-muted-foreground">{description}</p>
      <p className="flex items-start gap-2 text-sm">
        <GraduationCap className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden="true" />
        <span>{exams}</span>
      </p>

      <div className="mt-auto rounded-xl border border-warning/25 bg-warning-soft">
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          aria-controls={id}
          className="flex w-full items-center justify-between gap-2 px-3 py-2.5 text-left text-sm font-medium text-warning-foreground"
        >
          ⚠️ Типичные ошибки абитуриентов
          <ChevronDown className={cn('size-4 transition-transform', open && 'rotate-180')} aria-hidden="true" />
        </button>
        {open && (
          <ul id={id} className="flex flex-col gap-1.5 px-3 pb-3 text-xs leading-relaxed text-warning-foreground">
            {pitfalls.map((p) => (
              <li key={p} className="flex gap-2">
                <span aria-hidden="true">•</span>
                {p}
              </li>
            ))}
          </ul>
        )}
      </div>
    </article>
  )
}