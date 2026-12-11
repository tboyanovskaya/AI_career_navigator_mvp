'use client'

import { useState } from 'react'
import { cn } from '@/lib/utils'
import type { ChatMessage, RoadmapStep } from '@/lib/data'
import { InterviewTab } from '@/components/student/interview-tab'
import { TrajectoryTab } from '@/components/student/trajectory-tab'
import { ExportTab } from '@/components/student/export-tab'

type Tab = 'interview' | 'trajectory' | 'export'

const tabs: { value: Tab; label: string }[] = [
  { value: 'interview', label: '💬 1. Интервью с ИИ' },
  { value: 'trajectory', label: '🗺️ 2. Траектория и редактор' },
  { value: 'export', label: '📤 3. Экспорт и отправка' },
]

type Props = {
  sessionId: string
  messages: ChatMessage[]
  onSendMessage: (text: string) => Promise<void>
  onGenerateRoadmap: () => Promise<void>
  onRecalculateRoadmap: (prompt: string) => Promise<void>
  summary: string
  radar: { axis: string; value: number }[]
  professions: any[]
  roadmap: (RoadmapStep & { url?: string })[]
  onRoadmapChange: (steps: (RoadmapStep & { url?: string })[]) => void
  requestsLeft: number
  portfolioFilename?: string
  signature: string
  onSignatureChange: (val: string) => void
}

export function StudentWorkspace({
  sessionId,
  messages,
  onSendMessage,
  onGenerateRoadmap,
  onRecalculateRoadmap,
  summary,
  radar,
  professions,
  roadmap,
  onRoadmapChange,
  requestsLeft,
  portfolioFilename,
  signature,
  onSignatureChange,
}: Props) {
  const [tab, setTab] = useState<Tab>('interview')

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-1">
        <h1 className="text-2xl font-bold tracking-tight text-balance md:text-3xl">Твоя карьерная траектория</h1>
        <p className="text-sm leading-relaxed text-muted-foreground text-pretty">
          Пройди короткое интервью — ИИ-наставник подберёт профессии и соберёт план с реальными курсами, олимпиадами и
          вузами Новосибирска.
        </p>
      </div>

      <div role="tablist" aria-label="Разделы кабинета" className="flex gap-1 overflow-x-auto border-b border-border">
        {tabs.map((t) => (
          <button
            key={t.value}
            role="tab"
            type="button"
            id={`tab-${t.value}`}
            aria-selected={tab === t.value}
            aria-controls={`panel-${t.value}`}
            onClick={() => setTab(t.value)}
            className={cn(
              '-mb-px shrink-0 border-b-2 px-3 py-2.5 text-sm font-medium whitespace-nowrap transition-colors',
              tab === t.value
                ? 'border-primary text-foreground'
                : 'border-transparent text-muted-foreground hover:text-foreground',
            )}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`}>
        {tab === 'interview' && (
          <InterviewTab
            messages={messages}
            onSendMessage={onSendMessage}
            onGenerateRoadmap={onGenerateRoadmap}
            requestsLeft={requestsLeft}
            onGenerateSuccess={() => setTab('trajectory')}
          />
        )}
        {tab === 'trajectory' && (
          <TrajectoryTab
            summary={summary}
            radar={radar}
            professions={professions}
            roadmap={roadmap}
            onRoadmapChange={onRoadmapChange}
            onRecalculateRoadmap={onRecalculateRoadmap}
            messagesCount={(messages || []).filter((m) => m.author === 'student').length}
            portfolioFilename={portfolioFilename}
          />
        )}
        {tab === 'export' && (
          <ExportTab sessionId={sessionId} signature={signature} onSignatureChange={onSignatureChange} />
        )}
      </div>
    </div>
  )
}
