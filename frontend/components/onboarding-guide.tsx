'use client'

import { useEffect, useState } from 'react'
import {
  ArrowRight,
  Compass,
  FileCheck2,
  FileDown,
  GraduationCap,
  HelpCircle,
  MessageSquareText,
  Sparkles,
  X,
} from 'lucide-react'

type Props = {
  forceOpen?: boolean
  onCloseForce?: () => void
}

const TOUR_STEPS = [
  {
    step: 1,
    badge: 'Шаг 1 из 4 · Левая панель',
    title: 'Укажи профиль и прикрепи достижения',
    text: 'В панели слева выбери свой класс, цель (Вуз или Колледж), любимые предметы из списка и при желании перетащи туда грамоты, дипломы или выписку с оценками (PDF, DOCX, TXT) — ИИ учтёт их при подборе.',
    highlight: '👈 Смотри в панель «Профиль и портфолио» слева',
  },
  {
    step: 2,
    badge: 'Шаг 2 из 4 · Центральный чат',
    title: 'Ответь на 4–5 вопросов ИИ-наставника',
    text: 'Расскажи в чате, какие задачи тебе нравятся и чем увлекаешься в свободное время. Можешь писать своими словами или нажимать готовые кнопки-подсказки над полем ввода.',
    highlight: '💬 Напиши первый ответ в строку ввода ниже',
  },
  {
    step: 3,
    badge: 'Шаг 3 из 4 · Генерация и редактор',
    title: 'Сформируй и настрой свою траекторию',
    text: 'После 4–5 ответов нажми зелёную кнопку «🚀 Сформировать персональную траекторию». Откроется вкладка «2. Траектория и редактор» с графиком склонностей, топ-3 профессиями и конструктором шагов.',
    highlight: '🗺️ В плане можно менять шаги и пересчитывать маршрут с ИИ',
  },
  {
    step: 4,
    badge: 'Шаг 4 из 4 · Для семьи и скачивания',
    title: 'Поделись с родителями или скачай PDF',
    text: 'В верхней шапке можно переключиться в «Режим родителя / педагога» с проходными баллами и бюджетом, а во вкладке «3. Экспорт и шеринг» — скопировать персональную ссылку или скачать отчёт в PDF и DOCX.',
    highlight: '📤 Готово! Можно начинать диалог',
  },
]

export function OnboardingGuide({ forceOpen, onCloseForce }: Props) {
  // mode: 'hidden' | 'welcome' | 'tour'
  const [mode, setMode] = useState<'hidden' | 'welcome' | 'tour'>('hidden')
  const [tourIndex, setTourIndex] = useState(0)

  useEffect(() => {
    // Если открыли по прямой ссылке с готовой сессией (?session_id=...), не перекрываем экран сразу
    const params = new URLSearchParams(window.location.search)
    const hasExistingSession = Boolean(params.get('session_id'))
    const seen = localStorage.getItem('trajectory_onboarding_seen')

    if (!seen && !hasExistingSession) {
      setMode('welcome')
    }
  }, [])

  useEffect(() => {
    if (forceOpen) {
      setTourIndex(0)
      setMode('welcome')
    }
  }, [forceOpen])

  const finishOnboarding = () => {
    localStorage.setItem('trajectory_onboarding_seen', 'true')
    setMode('hidden')
    onCloseForce?.()
  }

  const startTour = () => {
    localStorage.setItem('trajectory_onboarding_seen', 'true')
    setTourIndex(0)
    setMode('tour')
  }

  if (mode === 'hidden') return null

  // 1. ГЛАВНЫЙ ПРИВЕТСТВЕННЫЙ ЭКРАН
  if (mode === 'welcome') {
    return (
      <div
        className="fixed inset-0 z-50 flex items-center justify-center bg-foreground/45 p-4 backdrop-blur-xs"
        role="dialog"
        aria-modal="true"
        aria-labelledby="welcome-title"
      >
        <div className="relative flex max-h-[92vh] w-full max-w-2xl flex-col overflow-y-auto rounded-3xl border border-border bg-card p-6 shadow-2xl md:p-8">
          <button
            type="button"
            onClick={finishOnboarding}
            className="absolute top-5 right-5 inline-flex size-8 items-center justify-center rounded-full text-muted-foreground hover:bg-muted hover:text-foreground"
            aria-label="Закрыть приветственное окно"
          >
            <X className="size-4" />
          </button>

          <div className="flex items-center gap-3">
            <span className="flex size-12 items-center justify-center rounded-2xl bg-primary text-primary-foreground shadow-card">
              <Compass className="size-6" aria-hidden="true" />
            </span>
            <div>
              <span className="inline-block rounded-full border border-primary/20 bg-mint px-2.5 py-0.5 text-xs font-semibold text-mint-foreground">
                ИИ-помощник для школьников 8–11 классов · Новосибирск
              </span>
              <h2 id="welcome-title" className="mt-1 text-xl font-bold tracking-tight md:text-2xl">
                Траектория.ИИ — навигатор будущей профессии
              </h2>
            </div>
          </div>

          <p className="mt-4 text-sm leading-relaxed text-muted-foreground md:text-base">
            Забудь про скучные тесты на 100 вопросов. Наш ИИ-наставник поможет разобраться в твоих сильных сторонах и
            соберёт <strong className="text-foreground">понятный пошаговый план развития</strong> на учебный год.
          </p>

          <div className="mt-5 grid gap-3 sm:grid-cols-2">
            <div className="flex items-start gap-3 rounded-2xl border border-border bg-background/70 p-3.5">
              <MessageSquareText className="mt-0.5 size-5 shrink-0 text-primary" />
              <div>
                <h3 className="text-sm font-semibold">Живое интервью с ИИ</h3>
                <p className="mt-0.5 text-xs leading-relaxed text-muted-foreground">
                  4–5 умных вопросов вместо шаблонных анкет — подстраиваются под твои ответы.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3 rounded-2xl border border-border bg-background/70 p-3.5">
              <FileCheck2 className="mt-0.5 size-5 shrink-0 text-primary" />
              <div>
                <h3 className="text-sm font-semibold">Учёт грамот и оценок</h3>
                <p className="mt-0.5 text-xs leading-relaxed text-muted-foreground">
                  Загрузи дипломы или выписку (PDF, DOCX, TXT) — ИИ учтёт твои реальные достижения.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3 rounded-2xl border border-border bg-background/70 p-3.5">
              <GraduationCap className="mt-0.5 size-5 shrink-0 text-primary" />
              <div>
                <h3 className="text-sm font-semibold">Курсы и вузы Новосибирска</h3>
                <p className="mt-0.5 text-xs leading-relaxed text-muted-foreground">
                  Подбор бесплатных кружков, олимпиад, колледжей и вузов с разбором ошибок ЕГЭ/ОГЭ.
                </p>
              </div>
            </div>

            <div className="flex items-start gap-3 rounded-2xl border border-border bg-background/70 p-3.5">
              <FileDown className="mt-0.5 size-5 shrink-0 text-primary" />
              <div>
                <h3 className="text-sm font-semibold">Конструктор и отчёт в PDF</h3>
                <p className="mt-0.5 text-xs leading-relaxed text-muted-foreground">
                  Редактируй шаги, пересчитывай план с ИИ и делись ссылкой или PDF с родителями.
                </p>
              </div>
            </div>
          </div>

          <div className="mt-6 flex flex-col gap-2.5 sm:flex-row sm:items-center">
            <button
              type="button"
              onClick={startTour}
              className="inline-flex h-12 flex-1 items-center justify-center gap-2 rounded-xl bg-primary px-6 text-base font-semibold text-primary-foreground shadow-card transition-colors hover:bg-primary/90"
            >
              <Sparkles className="size-4" />
              🚀 Начинаем (показать подсказки)
            </button>
            <button
              type="button"
              onClick={finishOnboarding}
              className="inline-flex h-12 items-center justify-center rounded-xl border border-border bg-card px-4 text-sm font-medium text-muted-foreground hover:bg-muted hover:text-foreground"
            >
              Сразу к чату
            </button>
          </div>
        </div>
      </div>
    )
  }

  // 2. ПОШАГОВЫЕ ПОДСКАЗКИ ПО ИНТЕРФЕЙСУ (ПЛАВАЮЩАЯ КАРТОЧКА ВНИЗУ ЭКРАНА)
  const current = TOUR_STEPS[tourIndex]
  const isLast = tourIndex === TOUR_STEPS.length - 1

  return (
    <div className="fixed right-4 bottom-4 left-4 z-50 mx-auto max-w-xl animate-in fade-in slide-in-from-bottom-4 duration-200">
      <div className="rounded-2xl border-2 border-primary/40 bg-card p-5 shadow-2xl">
        <div className="flex items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-mint px-3 py-1 text-xs font-semibold text-mint-foreground">
            <HelpCircle className="size-3.5 text-primary" />
            {current.badge}
          </span>
          <button
            type="button"
            onClick={finishOnboarding}
            className="text-xs font-medium text-muted-foreground hover:text-foreground"
          >
            Закрыть ×
          </button>
        </div>

        <h3 className="mt-2.5 text-base font-bold text-foreground">{current.title}</h3>
        <p className="mt-1 text-sm leading-relaxed text-muted-foreground">{current.text}</p>

        <div className="mt-3 rounded-lg bg-muted/70 px-3 py-2 text-xs font-medium text-foreground">
          {current.highlight}
        </div>

        <div className="mt-4 flex items-center justify-between">
          <div className="flex gap-1.5">
            {TOUR_STEPS.map((s, idx) => (
              <span
                key={s.step}
                className={`h-1.5 rounded-full transition-all ${
                  idx === tourIndex ? 'w-6 bg-primary' : 'w-2 bg-border'
                }`}
              />
            ))}
          </div>

          <div className="flex items-center gap-2">
            {tourIndex > 0 && (
              <button
                type="button"
                onClick={() => setTourIndex((i) => i - 1)}
                className="rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-muted-foreground hover:bg-muted"
              >
                Назад
              </button>
            )}
            <button
              type="button"
              onClick={() => {
                if (isLast) {
                  finishOnboarding()
                } else {
                  setTourIndex((i) => i + 1)
                }
              }}
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-1.5 text-xs font-semibold text-primary-foreground hover:bg-primary/90"
            >
              {isLast ? 'Понятно, поехали!' : 'Далее'}
              {!isLast && <ArrowRight className="size-3.5" />}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}