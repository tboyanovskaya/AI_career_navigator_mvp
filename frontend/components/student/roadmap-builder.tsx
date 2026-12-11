'use client'

import { useState } from 'react'
import { Check, ExternalLink, GripVertical, Info, Loader2, Pencil, Plus, Trash2, X } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { Category, Difficulty, RoadmapStep } from '@/lib/data'

type ExtendedStep = RoadmapStep & { url?: string }

type Props = {
  steps: ExtendedStep[]
  onChange: (steps: ExtendedStep[]) => void
  onRecalculateApi: (prompt: string) => Promise<void>
}

const difficulties: Difficulty[] = ['Базовый', 'Средний', 'Продвинутый']
const categories: Category[] = ['Бесплатный курс', 'Олимпиада', 'Вуз / ССУЗ']

const difficultyStyle: Record<Difficulty, string> = {
  Базовый: 'bg-mint text-mint-foreground',
  Средний: 'bg-secondary text-secondary-foreground',
  Продвинутый: 'bg-foreground text-background',
}

const newId = () => `s-${Date.now()}-${Math.round(Math.random() * 1000)}`

export function RoadmapBuilder({ steps, onChange, onRecalculateApi }: Props) {
  const [dragId, setDragId] = useState<string | null>(null)
  const [overId, setOverId] = useState<string | null>(null)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [draft, setDraft] = useState<ExtendedStep | null>(null)
  const [prompt, setPrompt] = useState('')
  const [recalculating, setRecalculating] = useState(false)
  const [status, setStatus] = useState('')

  const safeSteps = Array.isArray(steps) ? steps : []

  const move = (from: number, to: number) => {
    if (to < 0 || to >= safeSteps.length || from === to) return
    const next = [...safeSteps]
    const [item] = next.splice(from, 1)
    next.splice(to, 0, item)
    onChange(next)
  }

  const startEdit = (step: ExtendedStep) => {
    setEditingId(step.id)
    setDraft(step)
  }

  const saveEdit = () => {
    if (!draft) return
    onChange(safeSteps.map((s) => (s.id === draft.id ? { ...draft, title: draft.title.trim() || s.title } : s)))
    setEditingId(null)
    setDraft(null)
  }

  const addStep = () => {
    const step: ExtendedStep = {
      id: newId(),
      title: 'Новый шаг',
      period: 'Укажите конкретное действие и срок',
      difficulty: 'Базовый',
      category: 'Бесплатный курс',
      url: '',
    }
    onChange([...safeSteps, step])
    startEdit(step)
  }

  const runRecalc = async () => {
    if (!prompt.trim() || recalculating) return
    setRecalculating(true)
    setStatus('')
    try {
      await onRecalculateApi(prompt.trim())
      setPrompt('')
      setStatus('План обновлён с учётом вашего запроса!')
    } catch (e: any) {
      setStatus(`Ошибка пересчёта: ${e?.message || 'проверьте сервер'}`)
    } finally {
      setRecalculating(false)
    }
  }

  return (
    <section className="flex flex-col gap-4 rounded-2xl border border-border bg-card p-5 shadow-card">
      <div className="flex flex-col gap-1">
        <h2 className="text-lg font-semibold">Интерактивный конструктор образовательной траектории</h2>
        <p className="text-sm text-muted-foreground">
          Перетаскивайте шаги, редактируйте их вручную или попросите ИИ перестроить маршрут под новые условия.
        </p>
      </div>

      <ol className="flex flex-col gap-2">
        {safeSteps.map((step, index) => {
          const editing = editingId === step.id && draft
          return (
            <li
              key={step.id}
              draggable={!editing}
              onDragStart={() => setDragId(step.id)}
              onDragOver={(e) => {
                e.preventDefault()
                setOverId(step.id)
              }}
              onDragEnd={() => {
                setDragId(null)
                setOverId(null)
              }}
              onDrop={(e) => {
                e.preventDefault()
                const from = safeSteps.findIndex((s) => s.id === dragId)
                if (from !== -1) move(from, index)
                setDragId(null)
                setOverId(null)
              }}
              className={cn(
                'flex items-start gap-3 rounded-xl border bg-card p-3 transition-colors',
                overId === step.id && dragId !== step.id ? 'border-primary bg-mint/60' : 'border-border',
                dragId === step.id && 'opacity-50',
              )}
            >
              <button
                type="button"
                className="mt-0.5 cursor-grab rounded p-1 text-muted-foreground hover:bg-muted active:cursor-grabbing"
                aria-label="Переместить шаг"
              >
                <GripVertical className="size-4" />
              </button>
              <span className="mt-1 flex size-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                {index + 1}
              </span>

              {editing ? (
                <div className="flex min-w-0 flex-1 flex-col gap-2">
                  <input
                    value={draft.title}
                    onChange={(e) => setDraft({ ...draft, title: e.target.value })}
                    placeholder="Название курса, олимпиады или вуза"
                    className="h-9 rounded-lg border border-border px-3 text-sm outline-none focus:border-primary/50"
                    autoFocus
                  />
                  <input
                    value={draft.period}
                    onChange={(e) => setDraft({ ...draft, period: e.target.value })}
                    placeholder="Описание действия"
                    className="h-9 rounded-lg border border-border px-3 text-sm outline-none focus:border-primary/50"
                  />
                  <input
                    value={draft.url || ''}
                    onChange={(e) => setDraft({ ...draft, url: e.target.value })}
                    placeholder="Ссылка на сайт (https://...)"
                    className="h-9 rounded-lg border border-border px-3 text-sm outline-none focus:border-primary/50"
                  />
                  <div className="flex flex-wrap gap-2">
                    <select
                      value={draft.difficulty}
                      onChange={(e) => setDraft({ ...draft, difficulty: e.target.value as Difficulty })}
                      className="h-9 rounded-lg border border-border bg-card px-2 text-sm"
                    >
                      {difficulties.map((d) => (
                        <option key={d}>{d}</option>
                      ))}
                    </select>
                    <select
                      value={draft.category}
                      onChange={(e) => setDraft({ ...draft, category: e.target.value as Category })}
                      className="h-9 rounded-lg border border-border bg-card px-2 text-sm"
                    >
                      {categories.map((c) => (
                        <option key={c}>{c}</option>
                      ))}
                    </select>
                  </div>
                </div>
              ) : (
                <div className="flex min-w-0 flex-1 flex-col gap-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm leading-snug font-medium text-pretty">{step.title}</p>
                    {step.url && step.url.startsWith('http') && (
                      <a
                        href={step.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-md bg-mint px-2 py-0.5 text-xs font-medium text-primary hover:underline"
                      >
                        Сайт <ExternalLink className="size-3" />
                      </a>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground">{step.period}</p>
                  <div className="flex flex-wrap gap-1.5">
                    <span className={cn('rounded-md px-2 py-0.5 text-[11px] font-medium', difficultyStyle[step.difficulty])}>
                      {step.difficulty}
                    </span>
                    <span className="rounded-md border border-border px-2 py-0.5 text-[11px] font-medium text-muted-foreground">
                      {step.category}
                    </span>
                  </div>
                </div>
              )}

              <div className="flex shrink-0 gap-1">
                {editing ? (
                  <>
                    <button
                      type="button"
                      onClick={saveEdit}
                      className="inline-flex size-8 items-center justify-center rounded-lg text-primary hover:bg-mint"
                      aria-label="Сохранить"
                    >
                      <Check className="size-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setEditingId(null)
                        setDraft(null)
                      }}
                      className="inline-flex size-8 items-center justify-center rounded-lg text-muted-foreground hover:bg-muted"
                      aria-label="Отменить"
                    >
                      <X className="size-4" />
                    </button>
                  </>
                ) : (
                  <>
                    <button
                      type="button"
                      onClick={() => startEdit(step)}
                      className="inline-flex size-8 items-center justify-center rounded-lg text-muted-foreground hover:bg-muted hover:text-foreground"
                      aria-label="Редактировать"
                    >
                      <Pencil className="size-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => onChange(safeSteps.filter((s) => s.id !== step.id))}
                      className="inline-flex size-8 items-center justify-center rounded-lg text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
                      aria-label="Удалить"
                    >
                      <Trash2 className="size-4" />
                    </button>
                  </>
                )}
              </div>
            </li>
          )
        })}
      </ol>

      <button
        type="button"
        onClick={addStep}
        className="inline-flex h-10 items-center justify-center gap-1.5 rounded-xl border border-dashed border-border text-sm font-medium text-muted-foreground transition-colors hover:border-primary/40 hover:bg-mint/50 hover:text-foreground"
      >
        <Plus className="size-4" />
        Добавить свой шаг
      </button>

      <form
        className="flex flex-1 flex-col gap-2 sm:flex-row"
        onSubmit={(e) => {
          e.preventDefault()
          runRecalc()
        }}
      >
        <input
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="Например: учти платные программы или добавь больше олимпиад"
          className="h-11 flex-1 rounded-xl border border-border bg-card px-4 text-sm outline-none placeholder:text-muted-foreground focus:border-primary/50"
        />
        <button
          type="submit"
          disabled={!prompt.trim() || recalculating}
          className="inline-flex h-11 shrink-0 items-center justify-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
        >
          {recalculating && <Loader2 className="size-4 animate-spin" />}
          {recalculating ? 'Пересчитываю…' : '✨ Пересчитать план с ИИ'}
        </button>
      </form>

      {status && <p className="text-xs font-medium text-muted-foreground">{status}</p>}

      <p className="flex items-start gap-2 rounded-lg bg-muted/70 px-3 py-2 text-xs leading-relaxed text-muted-foreground">
        <Info className="mt-0.5 size-3.5 shrink-0" />
        <span>
          Обратите внимание: представленный маршрут носит рекомендательный характер и создан как ориентир. Окончательный
          выбор профессии, предметов и учебного заведения остаётся за учеником и семьёй.
        </span>
      </p>
    </section>
  )
}