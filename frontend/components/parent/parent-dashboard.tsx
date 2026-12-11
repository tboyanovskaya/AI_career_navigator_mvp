'use client'

import {
  AlertTriangle,
  BadgeCheck,
  Download,
  ExternalLink,
  Eye,
  FileText,
  FileType2,
} from 'lucide-react'
import type { RoadmapStep } from '@/lib/data'
import { getExportUrl } from '@/lib/api'

type Props = {
  roadmap: (RoadmapStep & { url?: string })[]
  sessionId: string
  summary?: string
  professions?: any[]
  userProfile?: any
}

export function ParentDashboard({ roadmap, sessionId, summary, professions = [], userProfile }: Props) {
  const safeRoadmap = Array.isArray(roadmap) ? roadmap : []

  const freeSteps = safeRoadmap.filter((s) =>
    /бесплат|бюджет|олимпиад/i.test(`${s.category} ${s.title}`),
  ).length

  const pitfalls: string[] = Array.from(
    new Set(
      (professions || [])
        .flatMap((p: any) =>
          Array.isArray(p.pitfalls) ? p.pitfalls : p.pitfalls ? [p.pitfalls] : [],
        )
        .filter(Boolean),
    ),
  ).slice(0, 5)

  return (
    <div className="mx-auto flex w-full max-w-4xl flex-col gap-5 p-4 md:p-6">
      {/* Шапка режима */}
      <div className="flex items-center gap-2 rounded-xl border border-border bg-mint px-4 py-2.5 text-xs font-semibold text-mint-foreground">
        <Eye className="size-3.5 shrink-0 text-primary" aria-hidden="true" />
        Режим просмотра (Родитель / Профориентолог) · сессия #{sessionId}
      </div>

      {/* Заголовок + кнопки экспорта */}
      <header className="flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
        <div className="flex min-w-0 flex-col gap-1">
          <h1 className="text-xl font-bold tracking-tight md:text-2xl">
            Образовательная траектория ({userProfile?.grade || 'школьник'})
          </h1>
          <p className="text-sm leading-relaxed text-muted-foreground">
            Цель: {userProfile?.target_level || 'Вуз / ССУЗ'} · Предметы:{' '}
            {userProfile?.subjects || 'определены в ходе интервью'}
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap gap-2">
          <a
            href={getExportUrl(sessionId, 'PDF')}
            download
            aria-label="Скачать отчёт в PDF"
            className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-primary-foreground shadow-card hover:bg-primary/90"
          >
            <FileText className="size-4" aria-hidden="true" />
            Скачать отчёт (PDF)
          </a>
          <a
            href={getExportUrl(sessionId, 'DOCX')}
            download
            aria-label="Скачать отчёт в Word (DOCX)"
            className="inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-border bg-card px-5 text-sm font-semibold text-foreground shadow-card hover:bg-muted"
          >
            <FileType2 className="size-4" aria-hidden="true" />
            Скачать в Word (DOCX)
          </a>
        </div>
      </header>

      {/* Аргументация ИИ */}
      {summary && (
        <section className="rounded-2xl border border-border bg-card p-4 shadow-card">
          <h2 className="flex items-center gap-2 text-sm font-semibold">
            <BadgeCheck className="size-4 text-primary" aria-hidden="true" />
            💡 Аргументация выбора ИИ-наставника
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-muted-foreground text-pretty">{summary}</p>
        </section>
      )}

      {/* Карточки статистики */}
      <div className="grid gap-3 sm:grid-cols-3">
        <div className="flex flex-col gap-1 rounded-2xl border border-border bg-card p-4 shadow-card">
          <span className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">
            Бесплатных возможностей и олимпиад в плане
          </span>
          <span className="text-2xl font-bold text-foreground">
            {freeSteps} <span className="text-sm font-medium text-muted-foreground">из {safeRoadmap.length}</span>
          </span>
          <span className="text-xs text-muted-foreground">кружки, олимпиады РСОШ и бюджетные программы</span>
        </div>

        <div className="flex flex-col gap-1 rounded-2xl border border-border bg-card p-4 shadow-card">
          <span className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">
            Формат бюджета
          </span>
          <span className="text-sm font-semibold text-foreground">
            {userProfile?.budget || 'Только бесплатные курсы и бюджет'}
          </span>
          <span className="text-xs text-muted-foreground">пилотный регион: г. Новосибирск</span>
        </div>

        <div className="flex flex-col gap-1 rounded-2xl border border-border bg-card p-4 shadow-card">
          <span className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">
            Шагов в маршруте
          </span>
          <span className="text-2xl font-bold text-foreground">{safeRoadmap.length}</span>
          <span className="text-xs text-muted-foreground">сформированы ИИ и доступны для редактирования</span>
        </div>
      </div>

      {/* Маршрут */}
      <section className="flex flex-col gap-3">
        <h2 className="text-base font-semibold">Рекомендуемый маршрут ученика</h2>

        {safeRoadmap.length > 0 ? (
          <ol className="flex flex-col gap-2">
            {safeRoadmap.map((s, idx) => (
              <li
                key={s.id ?? idx}
                className="flex items-start gap-3 rounded-xl border border-border bg-card p-3 shadow-card"
              >
                <span className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                  {idx + 1}
                </span>
                <div className="flex min-w-0 flex-1 flex-col gap-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm leading-snug font-medium text-pretty">{s.title}</p>
                    {s.url && s.url.startsWith('http') && (
                      <a
                        href={s.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 rounded-md bg-mint px-2 py-0.5 text-xs font-medium text-primary hover:underline"
                      >
                        Сайт <ExternalLink className="size-3" aria-hidden="true" />
                      </a>
                    )}
                  </div>
                  <p className="text-xs text-muted-foreground">{s.period}</p>
                  <div className="flex flex-wrap gap-1.5">
                    <span className="rounded-md border border-border px-2 py-0.5 text-[11px] font-medium text-muted-foreground">
                      {s.category}
                    </span>
                    <span className="rounded-md bg-mint px-2 py-0.5 text-[11px] font-medium text-mint-foreground">
                      {s.difficulty}
                    </span>
                  </div>
                </div>
              </li>
            ))}
          </ol>
        ) : (
          <p className="rounded-xl border border-dashed border-border bg-card px-4 py-6 text-center text-sm text-muted-foreground">
            Траектория пока не сформирована. Попросите ученика завершить интервью и нажать «Сформировать траекторию».
          </p>
        )}
      </section>

      {/* Типичные ошибки */}
      <section className="flex flex-col gap-3">
        <h2 className="flex items-center gap-2 text-base font-semibold">
          <AlertTriangle className="size-4 text-primary" aria-hidden="true" />
          Типичные ошибки при поступлении
        </h2>

        {pitfalls.length > 0 ? (
          <ul className="flex flex-col gap-1.5">
            {pitfalls.map((p) => (
              <li
                key={p}
                className="flex items-start gap-2 rounded-lg border border-border bg-card px-3 py-2 text-sm leading-relaxed text-muted-foreground"
              >
                <span className="mt-1 size-1.5 shrink-0 rounded-full bg-primary" aria-hidden="true" />
                <span className="text-pretty">{p}</span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="flex items-start gap-2 rounded-xl border border-dashed border-border bg-card px-4 py-4 text-sm text-muted-foreground">
            <Download className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
            Сформируйте траекторию в кабинете ученика, чтобы увидеть разбор ошибок по выбранному направлению.
          </p>
        )}
      </section>

      {/* Дисклеймер */}
      <p className="rounded-xl bg-muted/70 px-4 py-3 text-xs leading-relaxed text-muted-foreground">
        ℹ️ Примечание: рекомендации сформированы ИИ на основе ответов ученика. Окончательный выбор пути остаётся за
        учеником и родителями.
      </p>
    </div>
  )
}