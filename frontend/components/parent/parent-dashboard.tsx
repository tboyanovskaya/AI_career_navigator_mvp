'use client'

import { useState } from 'react'
import { AlertTriangle, BadgeCheck, Download, Eye, Loader2, Wallet } from 'lucide-react'
import { examTargets, institutions, professions, type RoadmapStep } from '@/lib/data'
import { ExamChart } from '@/components/parent/exam-chart'

export function ParentDashboard({ roadmap }: { roadmap: RoadmapStep[] }) {
  const [downloading, setDownloading] = useState(false)
  const totalBudget = institutions.reduce((sum, i) => sum + i.budgetPlaces, 0)
  const freeSteps = roadmap.filter((s) => /бесплат|бюджет/i.test(s.title)).length
  const examSum = examTargets.reduce((s, e) => s + e.current, 0)
  const pitfalls = Array.from(new Set(professions.flatMap((p) => p.pitfalls))).slice(0, 5)

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div className="flex flex-col gap-1.5">
          <span className="inline-flex w-fit items-center gap-1.5 rounded-full bg-muted px-2.5 py-1 text-xs font-medium text-muted-foreground">
            <Eye className="size-3.5" aria-hidden="true" />
            Только просмотр · сессия #a8f92c
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-balance md:text-3xl">Траектория ученика 10 класса</h1>
          <p className="text-sm leading-relaxed text-muted-foreground">
            Направление: IT и анализ данных · Цель: бюджет вуза в Новосибирске
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            setDownloading(true)
            setTimeout(() => setDownloading(false), 1400)
          }}
          className="inline-flex h-12 items-center justify-center gap-2 rounded-xl bg-primary px-6 text-sm font-semibold text-primary-foreground shadow-card hover:bg-primary/90"
        >
          {downloading ? <Loader2 className="size-4 animate-spin" aria-hidden="true" /> : <Download className="size-4" aria-hidden="true" />}
          {downloading ? 'Формируем PDF…' : 'Скачать PDF для семьи'}
        </button>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="flex flex-col gap-1 rounded-2xl border border-border bg-card p-5 shadow-card">
          <span className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
            <Wallet className="size-4 text-primary" aria-hidden="true" />
            Бюджетных мест по профилю
          </span>
          <span className="font-heading text-2xl font-bold">{totalBudget}</span>
          <span className="text-xs text-muted-foreground">в 4 проверенных учреждениях</span>
        </div>
        <div className="flex flex-col gap-1 rounded-2xl border border-border bg-card p-5 shadow-card">
          <span className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
            <BadgeCheck className="size-4 text-primary" aria-hidden="true" />
            Бесплатных шагов в плане
          </span>
          <span className="font-heading text-2xl font-bold">
            {freeSteps} из {roadmap.length}
          </span>
          <span className="text-xs text-muted-foreground">курсы, смены и бюджетное обучение</span>
        </div>
        <div className="flex flex-col gap-1 rounded-2xl border border-border bg-card p-5 shadow-card">
          <span className="flex items-center gap-2 text-xs font-medium text-muted-foreground">
            <AlertTriangle className="size-4 text-warning" aria-hidden="true" />
            Прогноз суммы ЕГЭ
          </span>
          <span className="font-heading text-2xl font-bold">{examSum} баллов</span>
          <span className="text-xs text-muted-foreground">цель для ФИТ НГУ — 262+</span>
        </div>
      </div>

      <div className="grid gap-6 xl:grid-cols-5">
        <section className="flex min-w-0 flex-col gap-3 rounded-2xl border border-border bg-card p-5 shadow-card xl:col-span-2">
          <h2 className="text-base font-semibold">Баллы ЕГЭ: сейчас и цель</h2>
          <ExamChart />
          <p className="text-xs leading-relaxed text-muted-foreground">
            Текущие значения — оценка по пробным экзаменам и школьным оценкам. Наибольший разрыв — по информатике.
          </p>
        </section>

        <section className="flex flex-col gap-3 rounded-2xl border border-border bg-card p-5 shadow-card min-w-0 xl:col-span-3">
          <h2 className="text-base font-semibold">Проверенные учреждения Новосибирска</h2>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[520px] text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th scope="col" className="py-2 pr-3 font-medium">Учреждение и программа</th>
                  <th scope="col" className="py-2 pr-3 font-medium">Тип</th>
                  <th scope="col" className="py-2 pr-3 text-right font-medium">Бюджет</th>
                  <th scope="col" className="py-2 text-right font-medium">Проходной</th>
                </tr>
              </thead>
              <tbody>
                {institutions.map((i) => (
                  <tr key={i.name} className="border-b border-border last:border-0">
                    <td className="py-3 pr-3">
                      <div className="flex items-center gap-1.5 font-medium">
                        <BadgeCheck className="size-3.5 shrink-0 text-primary" aria-label="Проверено" />
                        {i.name}
                      </div>
                      <div className="text-xs text-muted-foreground">{i.program}</div>
                    </td>
                    <td className="py-3 pr-3">
                      <span className="rounded-md bg-muted px-2 py-0.5 text-xs">{i.type}</span>
                    </td>
                    <td className="py-3 pr-3 text-right tabular-nums">{i.budgetPlaces}</td>
                    <td className="py-3 text-right tabular-nums">
                      {i.type === 'ССУЗ' ? `ср. балл ${i.passingScore.toLocaleString('ru-RU')}` : i.passingScore}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-xs text-muted-foreground">
            Ориентир по итогам прошлой приёмной кампании; актуальные данные — на сайтах приёмных комиссий.
          </p>
        </section>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="flex flex-col gap-3 rounded-2xl border border-border bg-card p-5 shadow-card">
          <h2 className="text-base font-semibold">План ученика</h2>
          <ol className="flex flex-col gap-2">
            {roadmap.map((s, idx) => (
              <li key={s.id} className="flex gap-3 rounded-xl bg-background p-3">
                <span className="flex size-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                  {idx + 1}
                </span>
                <div className="flex flex-col gap-0.5">
                  <span className="text-sm font-medium">{s.title}</span>
                  <span className="text-xs text-muted-foreground">
                    {s.period} · {s.category}
                  </span>
                </div>
              </li>
            ))}
          </ol>
        </section>

        <section className="flex flex-col gap-3 rounded-2xl border border-warning/25 bg-warning-soft p-5">
          <h2 className="flex items-center gap-2 text-base font-semibold text-warning-foreground">
            <AlertTriangle className="size-4" aria-hidden="true" />
            Типичные ошибки при поступлении
          </h2>
          <ul className="flex flex-col gap-2.5">
            {pitfalls.map((p) => (
              <li key={p} className="flex gap-2 text-sm leading-relaxed text-warning-foreground">
                <span aria-hidden="true">•</span>
                {p}
              </li>
            ))}
          </ul>
          <p className="mt-auto text-xs leading-relaxed text-warning-foreground/80">
            Совет: обсудите с ребёнком 2–3 запасных программы и приоритеты подачи заявлений заранее, до июня.
          </p>
        </section>
      </div>
    </div>
  )
}
