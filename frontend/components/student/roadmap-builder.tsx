'use client'

import { useState } from 'react'
import { Check, GripVertical, Loader2, Pencil, Plus, Trash2, X } from 'lucide-react'
import { cn } from '@/lib/utils'
import type { Category, Difficulty, RoadmapStep } from '@/lib/data'

type Props = {
  steps: RoadmapStep[]
  onChange: (steps: RoadmapStep[]) => void
  onUseRequest: () => boolean
}

const difficulties: Difficulty[] = ['Базовый', 'Средний', 'Продвинутый']
const categories: Category[] = ['Бесплатный курс', 'Олимпиада', 'Вуз / ССУЗ']

const difficultyStyle: Record<Difficulty, string> = {
  Базовый: 'bg-mint text-mint-foreground',
  Средний: 'bg-secondary text-secondary-foreground',
  Продвинутый: 'bg-foreground text-background',
}

const newId = () => `s-${Date.now()}-${Math.round(Math.random() * 1000)}`

function recalculate(steps: RoadmapStep[], prompt: string): RoadmapStep[] {
  const p = prompt.toLowerCase()
  let next = [...steps]
  if (p.includes('колледж') || p.includes('ссуз')) {
    next = next.filter((s) => s.category !== 'Вуз / ССУЗ')
    next.push({
      id: newId(),
      title: 'Высший колледж информатики НГУ — Информационные системы и программирование (Бюджет)',
      period: 'Поступление после 9 класса, конкурс аттестатов',
      difficulty: 'Средний',
      category: 'Вуз / ССУЗ',
    })
  }
  if (p.includes('олимпиад')) {
    next.splice(Math.max(next.length - 1, 0), 0, {
      id: newId(),
      title: 'Региональный этап ВсОШ по информатике (Новосибирская область)',
      period: 'Январь, 10–11 класс',
      difficulty: 'Продвинутый',
      category: 'Олимпиада',
    })
  }
  if (next.length === steps.length && next.every((s, i) => s.id === steps[i]?.id)) {
    next.unshift({
      id: newId(),
      title: 'Яндекс Лицей (Новосибирск) — «Основы программирования на Python» (Бесплатно)',
      period: 'Сентябрь–май',
      difficulty: 'Базовый',
      category: 'Бесплатный курс',
    })
  }
  return next
}

export function RoadmapBuilder({ steps, onChange, onUseRequest }: Props) {
  const [dragId, setDragId] = useState<string | null>(null)
  const [overId, setOverId] = useState<string | null>(null)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [draft, setDraft] = useState<RoadmapStep | null>(null)
  const [prompt, setPrompt] = useState('')
  const [recalculating, setRecalculating] = useState(false)
  const [status, setStatus] = useState('')

  const move = (from: number, to: number) => {
    if (to < 0 || to >= steps.length || from === to) return
    const next = [...steps]
    const [item] = next.splice(from, 1)
    next.splice(to, 0, item)
    onChange(next)
  }

  const startEdit = (step: RoadmapStep) => {
    setEditingId(step.id)
    setDraft(step)
  }

  const saveEdit = () => {
    if (!draft) return
    onChange(steps.map((s) => (s.id === draft.id ? { ...draft, title: draft.title.trim() || s.title } : s)))
    setEditingId(null)
    setDraft(null)
  }

  const addStep = () => {
    const step: RoadmapStep = {
      id: newId(),
      title: 'Новый шаг',
      period: 'Укажите срок',
      difficulty: 'Базовый',
      category: 'Бесплатный курс',
    }
    onChange([...steps, step])
    startEdit(step)
  }

  const runRecalc = () => {
    if (!prompt.trim() || recalculating) return
    if (!onUseRequest()) {
      setStatus('Лимит запросов ИИ исчерпан')
      return
    }
    setRecalculating(true)
    setStatus('')
    setTimeout(() => {
      onChange(recalculate(steps, prompt))
      setPrompt('')
      setRecalculating(false)
      setStatus('План обновлён с учётом вашего запроса')
    }, 1300)
  }

  return (
    <section className="flex flex-col gap-4 rounded-2xl border border-border bg-card p-5 shadow-card">
      <div className="flex flex-col gap-1">
        <h2 className="text-lg font-semibold">Интерактивный конструктор плана</h2>
        <p className="text-sm text-muted-foreground">
          Перетаскивайте шаги за маркер или используйте стрелки ↑ ↓ на клавиатуре.
        </p>
      </div>

      <ol className="flex flex-col gap-2">
        {(steps || []).map((step, index) => {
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
                const from = steps.findIndex((s) => s.id === dragId)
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
                aria-label={`Переместить шаг «${step.title}». Используйте стрелки вверх и вниз`}
                onKeyDown={(e) => {
                  if (e.key === 'ArrowUp') {
                    e.preventDefault()
                    move(index, index - 1)
                  }
                  if (e.key === 'ArrowDown') {
                    e.preventDefault()
                    move(index, index + 1)
                  }
                }}
              >
                <GripVertical className="size-4" />
              </button>
              <span className="mt-1 flex size-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                {index + 1}
              </span>

              {editing ? (
                <div className="flex min-w-0 flex-1 flex-col gap-2">
                  <input
                    aria-label="Название шага"
                    value={draft.title}
                    onChange={(e) => setDraft({ ...draft, title: e.target.value })}
                    className="h-9 rounded-lg border border-border px-3 text-sm outline-none focus:border-primary/50 focus:ring-3 focus:ring-primary/10"
                    autoFocus
                  />
                  <input
                    aria-label="Срок"
                    value={draft.period}
                    onChange={(e) => setDraft({ ...draft, period: e.target.value })}
                    className="h-9 rounded-lg border border-border px-3 text-sm outline-none focus:border-primary/50 focus:ring-3 focus:ring-primary/10"
                  />
                  <div className="flex flex-wrap gap-2">
                    <select
                      aria-label="Сложность"
                      value={draft.difficulty}
                      onChange={(e) => setDraft({ ...draft, difficulty: e.target.value as Difficulty })}
                      className="h-9 rounded-lg border border-border bg-card px-2 text-sm"
                    >
                      {difficulties.map((d) => (
                        <option key={d}>{d}</option>
                      ))}
                    </select>
                    <select
                      aria-label="Категория"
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
                  <p className="text-sm leading-snug font-medium text-pretty">{step.title}</p>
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
                      aria-label={`Редактировать шаг «${step.title}»`}
                    >
                      <Pencil className="size-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => onChange(steps.filter((s) => s.id !== step.id))}
                      className="inline-flex size-8 items-center justify-center rounded-lg text-muted-foreground hover:bg-destructive/10 hover:text-destructive"
                      aria-label={`Удалить шаг «${step.title}»`}
                    >
                      <Trash2 className="size-4" />
                    </button>
                  </>
                )}
              </div>
            </li>
          )
        })}
        {(!steps || steps.length === 0) && (
          <li className="rounded-xl border border-dashed border-border p-6 text-center text-sm text-muted-foreground">
            План пуст — добавьте шаг или попросите ИИ пересчитать траекторию.
          </li>
        )}
      </ol>

      <div className="flex flex-col gap-3 border-t border-border pt-4 lg:flex-row">
        <button
          type="button"
          onClick={addStep}
          className="inline-flex h-11 shrink-0 items-center justify-center gap-1.5 rounded-xl border border-border bg-card px-4 text-sm font-medium hover:bg-muted"
        >
          <Plus className="size-4" aria-hidden="true" />
          Добавить свой шаг
        </button>
        <form
          className="flex flex-1 flex-col gap-2 sm:flex-row"
          onSubmit={(e) => {
            e.preventDefault()
            runRecalc()
          }}
        >
          <label htmlFor="recalc-input" className="sr-only">
            Запрос на пересчёт плана
          </label>
          <input
            id="recalc-input"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && (e.nativeEvent.isComposing || e.keyCode === 229)) e.preventDefault()
            }}
            placeholder="Например: замени вуз на колледж или добавь олимпиады"
            className="h-11 flex-1 rounded-xl border border-border bg-card px-4 text-sm outline-none placeholder:text-muted-foreground focus:border-primary/50 focus:ring-3 focus:ring-primary/10"
          />
          <button
            type="submit"
            disabled={!prompt.trim() || recalculating}
            className="inline-flex h-11 shrink-0 items-center justify-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
          >
            {recalculating ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : null}
            {recalculating ? 'Пересчитываю…' : '✨ Пересчитать план с ИИ'}
          </button>
        </form>
      </div>
      <p className="min-h-5 text-xs text-primary" aria-live="polite">
        {status}
      </p>
    </section>
  )
}
