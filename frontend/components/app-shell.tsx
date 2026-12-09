'use client'

import { useEffect, useState } from 'react'
import { AppHeader } from '@/components/app-header'
import { ProfileSidebar } from '@/components/profile-sidebar'
import { StudentWorkspace } from '@/components/student/student-workspace'
import { ParentDashboard } from '@/components/parent/parent-dashboard'
import { initialRoadmap, professions as defaultProfessions, radarData as defaultRadar, type RoadmapStep, type Role } from '@/lib/data'
import { createOrLoadSession, generateRoadmapApi, recalculateRoadmapApi, sendChatMessage, uploadPortfolioFile } from '@/lib/api'

export function AppShell() {
  const [role, setRole] = useState<Role>('student')
  const [sessionId, setSessionId] = useState<string>('loading...')
  const [requestsUsed, setRequestsUsed] = useState(0)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false)

  // Профиль ученика (без навязывания математики и информатики по умолчанию!)
  const [userProfile, setUserProfile] = useState({
    grade: '9 класс',
    target_level: 'Пока не определился',
    subjects: '',
    budget: 'Только бесплатные курсы и бюджет',
    portfolio_text: '',
    portfolio_filename: '',
  })

  // Состояние чата и сгенерированной траектории
  const [messages, setMessages] = useState<{ id: string; author: 'ai' | 'student'; text: string }[]>([])
  const [summary, setSummary] = useState<string>('')
  const [radar, setRadar] = useState(defaultRadar)
  const [professions, setProfessions] = useState(defaultProfessions)
  const [roadmap, setRoadmap] = useState<RoadmapStep[]>(initialRoadmap)
  const [rawRoadmapJson, setRawRoadmapJson] = useState<any>(null)

  // Загрузка или создание сессии при открытии страницы
  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const urlSid = params.get('session_id')
    createOrLoadSession(urlSid).then((sess) => {
      setSessionId(sess.session_id)
      setRequestsUsed(sess.request_count || 0)
      if (!urlSid || urlSid !== sess.session_id) {
        window.history.replaceState({}, '', `?session_id=${sess.session_id}`)
      }
      if (sess.user_profile) {
        setUserProfile((prev) => ({ ...prev, ...sess.user_profile }))
      }
      if (sess.chat_history && sess.chat_history.length > 0) {
        setMessages(
          sess.chat_history.map((m: any, i: number) => ({
            id: `msg-${i}`,
            author: m.role === 'assistant' ? 'ai' : 'student',
            text: m.content,
          }))
        )
      }
      if (sess.roadmap_data && sess.roadmap_data.roadmap_steps) {
        applyBackendRoadmap(sess.roadmap_data)
      }
    })
  }, [])

  // Преобразование JSON от GigaChat в формат карточек v0.dev
  const applyBackendRoadmap = (data: any) => {
    setRawRoadmapJson(data)
    if (data.summary) setSummary(data.summary)

    if (data.skills_radar) {
      setRadar(
        Object.entries(data.skills_radar).map(([axis, value]) => ({
          axis,
          value: Number(value) || 50,
        }))
      )
    }

    if (Array.isArray(data.top_professions) && data.top_professions.length > 0) {
      setProfessions(
        data.top_professions.map((p: any) => ({
          title: p.title,
          match: Number(p.match_percent) || 85,
          exams: p.exams || 'По профилю направления',
          description: p.reason || '',
          pitfalls: Array.isArray(p.typical_mistakes)
            ? p.typical_mistakes
            : [p.typical_mistakes || 'Недостаточная подготовка к профильным предметам'],
        }))
      )
    }

    if (Array.isArray(data.roadmap_steps)) {
      setRoadmap(
        data.roadmap_steps.map((s: any, idx: number) => ({
          id: `step-${idx}-${Date.now()}`,
          title: s.title,
          period: s.description || 'В течение учебного года',
          difficulty: (['Базовый', 'Средний', 'Продвинутый'].includes(s.difficulty) ? s.difficulty : 'Средний') as any,
          category: (['Бесплатный курс', 'Олимпиада', 'Вуз / ССУЗ'].includes(s.category) ? s.category : 'Бесплатный курс') as any,
        }))
      )
    }
  }

  const handleSendMessage = async (text: string) => {
    const tempId = `s-${Date.now()}`
    setMessages((prev) => [...prev, { id: tempId, author: 'student', text }])
    const res = await sendChatMessage(sessionId, text, userProfile)
    setRequestsUsed(res.request_count)
    setMessages((prev) => [...prev, { id: `a-${Date.now()}`, author: 'ai', text: res.reply }])
  }

  const handleGenerateRoadmap = async () => {
    const res = await generateRoadmapApi(sessionId, userProfile)
    setRequestsUsed(res.request_count)
    applyBackendRoadmap(res.roadmap_data)
  }

  const handleRecalculateRoadmap = async (prompt: string) => {
    const payload = rawRoadmapJson || { summary, roadmap_steps: roadmap }
    const res = await recalculateRoadmapApi(sessionId, payload, prompt)
    setRequestsUsed(res.request_count)
    applyBackendRoadmap(res.roadmap_data)
  }

  const handleFileUpload = async (file: File) => {
    const res = await uploadPortfolioFile(sessionId, file)
    setUserProfile((prev) => ({
      ...prev,
      portfolio_text: res.portfolio_text,
      portfolio_filename: res.filename,
    }))
  }

  return (
    <div className="flex min-h-screen flex-col">
      <AppHeader
        role={role}
        onRoleChange={setRole}
        requestsUsed={requestsUsed}
        sessionId={sessionId}
        onOpenMobileSidebar={() => setMobileSidebarOpen(true)}
      />
      <div className="mx-auto flex w-full max-w-screen-2xl flex-1">
        <ProfileSidebar
          open={sidebarOpen}
          onToggle={() => setSidebarOpen((v) => !v)}
          mobileOpen={mobileSidebarOpen}
          onCloseMobile={() => setMobileSidebarOpen(false)}
          userProfile={userProfile}
          onProfileChange={setUserProfile}
          onFileUpload={handleFileUpload}
        />
        <main className="min-w-0 flex-1 px-4 py-6 md:px-8">
          {role === 'student' ? (
            <StudentWorkspace
              sessionId={sessionId}
              messages={messages}
              onSendMessage={handleSendMessage}
              onGenerateRoadmap={handleGenerateRoadmap}
              onRecalculateRoadmap={handleRecalculateRoadmap}
              summary={summary}
              radar={radar}
              professions={professions}
              roadmap={roadmap}
              onRoadmapChange={setRoadmap}
              requestsLeft={20 - requestsUsed}
              portfolioFilename={userProfile.portfolio_filename}
            />
          ) : (
            <ParentDashboard roadmap={roadmap} sessionId={sessionId} summary={summary} />
          )}
        </main>
      </div>
    </div>
  )
}
