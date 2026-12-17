'use client'

import { FileCheck2, MessageSquareText, Sparkles } from 'lucide-react'
import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip } from 'recharts'
import type { RoadmapStep } from '@/lib/data'
import { ProfessionCard } from '@/components/student/profession-card'
import { RoadmapBuilder } from '@/components/student/roadmap-builder'

type Props = {
  summary: string
  radar: { axis: string; value: number }[]
  professions: any[]
  roadmap: RoadmapStep[]
  onRoadmapChange: (steps: RoadmapStep[]) => void
  onRecalculateRoadmap: (prompt: string) => Promise<void>
  messagesCount: number
  portfolioFilename?: string
}

export function TrajectoryTab({
  summary,
  radar,
  professions,
  roadmap,
  onRoadmapChange,
  onRecalculateRoadmap,
  messagesCount,
  portfolioFilename,
}: Props) {
  const safeRadar = Array.isArray(radar) ? radar : []
  const safeProfessions = Array.isArray(professions) ? professions : []
  const safeRoadmap = Array.isArray(roadmap) ? roadmap : []

  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="flex flex-col gap-2 rounded-2xl border border-border bg-card p-5 shadow-card">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold">Профиль склонностей</h2>
            <span className="text-xs text-muted-foreground">шкала 0–100</span>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={safeRadar} outerRadius="72%">
                <PolarGrid stroke="var(--border)" />
                <PolarAngleAxis dataKey="axis" tick={{ fill: 'var(--foreground)', fontSize: 12 }} />
                <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
                <Tooltip
                  formatter={(v) => [v, 'Балл']}
                  contentStyle={{ borderRadius: 10, border: '1px solid var(--border)', fontSize: 12 }}
                />
                <Radar
                  dataKey="value"
                  stroke="var(--primary)"
                  fill="var(--primary)"
                  fillOpacity={0.18}
                  strokeWidth={2}
                  dot={{ r: 3, fill: 'var(--primary)' }}
                />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="flex flex-col gap-4 rounded-2xl border border-border bg-card p-5 shadow-card">
          <h2 className="flex items-center gap-2 text-base font-semibold">
            <Sparkles className="size-4 text-primary" aria-hidden="true" />
            Резюме ИИ-наставника
          </h2>
          <p className="text-sm leading-relaxed text-pretty">
            {summary ||
              'Пройди интервью во вкладке 1 и нажми «Сформировать персональную траекторию», чтобы получить индивидуальный разбор от GigaChat.'}
          </p>
          <div className="mt-auto flex flex-col gap-2 rounded-xl bg-mint p-3">
            <span className="text-xs font-semibold text-mint-foreground">На чём основан вывод</span>
            <div className="flex flex-wrap gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-md bg-card px-2 py-1 text-xs">
                <MessageSquareText className="size-3.5 text-primary" aria-hidden="true" />
                Интервью: {messagesCount} ответов
              </span>
              {portfolioFilename && (
                <span className="inline-flex items-center gap-1.5 rounded-md bg-card px-2 py-1 text-xs">
                  <FileCheck2 className="size-3.5 text-primary" aria-hidden="true" />
                  {portfolioFilename}
                </span>
              )}
            </div>
          </div>
        </section>
      </div>

      <section className="flex flex-col gap-4">
        <h2 className="text-lg font-semibold">Подходящие направления и профессии</h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {safeProfessions.map((p) => (
            <ProfessionCard key={p.title} {...p} />
          ))}
        </div>
      </section>

      <RoadmapBuilder steps={safeRoadmap} onChange={onRoadmapChange} onRecalculateApi={onRecalculateRoadmap} />
    </div>
  )
}