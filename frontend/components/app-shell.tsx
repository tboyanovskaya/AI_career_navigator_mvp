'use client'

import { useEffect, useState } from 'react'
import { AppHeader } from '@/components/app-header'
import { ProfileSidebar } from '@/components/profile-sidebar'
import { StudentWorkspace } from '@/components/student/student-workspace'
import { ParentDashboard } from '@/components/parent/parent-dashboard'
import { OnboardingGuide } from '@/components/onboarding-guide'
import {
  initialRoadmap,
  professions as defaultProfessions,
  radarData as defaultRadar,
  type RoadmapStep,
  type Role,
} from '@/lib/data'
import {
  createOrLoadSession,
  generateRoadmapApi,
  recalculateRoadmapApi,
  saveManualRoadmapApi,
  sendChatMessage,
  uploadPortfolioFile,
} from '@/lib/api'

export function AppShell() {
  const [role, setRole] = useState<Role>('student')
  const [sessionId, setSessionId] = useState<string>('loading...')
  const [isReadOnlyLink, setIsReadOnlyLink] = useState(false)
  const [requestsUsed, setRequestsUsed] = useState(0)
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false)
  const [helpOpen, setHelpOpen] = useState(false)
  const [signature, setSignature] = useState('')

  const [userProfile, setUserProfile] = useState({
    grade: '9 класс',
    target_level: 'Пока не определился',
    subjects: '',
    budget: 'Только бесплатные курсы и бюджет',
    portfolio_text: '',
    portfolio_filename: '',
  })

  const [messages, setMessages] = useState<{ id: string; author: 'ai' | 'student'; text: string }[]>([])
  const [summary, setSummary] = useState<string>('')
  const [radar, setRadar] = useState(defaultRadar)
  const [professions, setProfessions] = useState(defaultProfessions)
  const [roadmap, setRoadmap] = useState<(RoadmapStep & { url?: string })[]>(initialRoadmap)
  const [rawRoadmapJson, setRawRoadmapJson] = useState<any>(null)

  const applyBackendRoadmap = (data: any) => {
    setRawRoadmapJson(data)
    if (data.summary) setSummary(data.summary)

    if (data.skills_radar) {
      setRadar(
        Object.entries(data.skills_radar).map(([axis, value]) => ({
          axis,
          value: Number(value) || 50,
        })),
      )
    }

    if (Array.isArray(data.top_professions) && data.top_professions.length > 0) {
      setProfessions(
        data.top_professions.map((p: any) => ({
          title: p.title,
          match: Number(p.match_percent) || 85,
          exams: p.exams || 'По профилю направления',
          description: p.reason || '',
          scope: p.scope || null, // <-- добавлено для бейджа «Широкое / Прикладное»
          pitfalls: Array.isArray(p.typical_mistakes)
            ? p.typical_mistakes
            : [p.typical_mistakes || 'Недостаточная подготовка к профильным предметам'],
        })),
      )
    }

    if (Array.isArray(data.roadmap_steps)) {
      setRoadmap(
        data.roadmap_steps.map((s: any, idx: number) => ({
          id: `step-${idx}-${Date.now()}`,
          title: s.title,
          period: s.description || 'В течение учебного года',
          url: s.url || '',
          difficulty: (['Базовый', 'Средний', 'Продвинутый'].includes(s.difficulty)
            ? s.difficulty
            : 'Средний') as any,
          category: (['Бесплатный курс', 'Олимпиада', 'Вуз / ССУЗ'].includes(s.category)
            ? s.category
            : 'Бесплатный курс') as any,
        })),
      )
    }
  }

  useEffect(() => {
    const params = new URLSearchParams(window.location.search)
    const urlSid = params.get('session_id')
    const isReadOnly = params.get('mode') === 'readonly'

    if (isReadOnly) {
      setIsReadOnlyLink(true)
      setRole('parent')
    }

    createOrLoadSession(urlSid)
      .then((sess) => {
        setSessionId(sess.session_id)
        setRequestsUsed(sess.request_count || 0)

        const nextUrl = isReadOnly
          ? `?session_id=${sess.session_id}&mode=readonly`
          : `?session_id=${sess.session_id}`
        if (!urlSid || urlSid !== sess.session_id) {
          window.history.replaceState({}, '', nextUrl)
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
            })),
          )
        }
        if (sess.roadmap_data && sess.roadmap_data.roadmap_steps) {
          applyBackendRoadmap(sess.roadmap_data)
        }
      })
      .catch((err) => {
        console.error('Ошибка инициализации сессии:', err)
      })
  }, [])

  const handleSendMessage = async (text: string) => {
    if (isReadOnlyLink) return
    const tempId = `s-${Date.now()}`
    setMessages((prev) => [...prev, { id: tempId, author: 'student', text }])
    const res = await sendChatMessage(sessionId, text, userProfile)
    setRequestsUsed(res.request_count)
    setMessages((prev) => [...prev, { id: `a-${Date.now()}`, author: 'ai', text: res.reply }])
  }

  const handleGenerateRoadmap = async () => {
    if (isReadOnlyLink) return
    const res = await generateRoadmapApi(sessionId, userProfile)
    setRequestsUsed(res.request_count)
    applyBackendRoadmap(res.roadmap_data)
  }

  const handleRecalculateRoadmap = async (prompt: string) => {
    if (isReadOnlyLink) return
    const payload = rawRoadmapJson || {
      summary,
      top_professions: professions,
      roadmap_steps: roadmap.map((s, idx) => ({
        step_number: idx + 1,
        category: s.category,
        title: s.title,
        difficulty: s.difficulty,
        description: s.period,
        url: s.url || '',
      })),
    }
    const res = await recalculateRoadmapApi(sessionId, payload, prompt, userProfile)
    setRequestsUsed(res.request_count)
    applyBackendRoadmap(res.roadmap_data)
  }

  const handleManualRoadmapChange = (nextSteps: (RoadmapStep & { url?: string })[]) => {
    setRoadmap(nextSteps)
    if (rawRoadmapJson && sessionId !== 'loading...') {
      const updated = {
        ...rawRoadmapJson,
        roadmap_steps: nextSteps.map((s, idx) => ({
          step_number: idx + 1,
          category: s.category,
          title: s.title,
          difficulty: s.difficulty,
          description: s.period,
          url: s.url || '',
        })),
      }
      setRawRoadmapJson(updated)
      saveManualRoadmapApi(sessionId, userProfile, updated)
    }
  }

  const handleFileUpload = async (file: File) => {
    if (isReadOnlyLink) return
    const res = await uploadPortfolioFile(sessionId, file)
    setUserProfile((prev) => ({
      ...prev,
      portfolio_text: res.portfolio_text,
      portfolio_filename: res.filename,
    }))
  }

  return (
    <div className="flex min-h-screen flex-col">
      {!isReadOnlyLink && <OnboardingGuide forceOpen={helpOpen} onCloseForce={() => setHelpOpen(false)} />}

      <AppHeader
        role={role}
        onRoleChange={(nextRole) => {
          if (!isReadOnlyLink) setRole(nextRole)
        }}
        requestsUsed={requestsUsed}
        sessionId={sessionId}
        isReadOnlyLink={isReadOnlyLink}
        onOpenMobileSidebar={() => setMobileSidebarOpen(true)}
        onOpenHelp={() => setHelpOpen(true)}
      />

      <div className="mx-auto flex w-full max-w-screen-2xl flex-1">
        {!isReadOnlyLink && (
          <ProfileSidebar
            open={sidebarOpen}
            onToggle={() => setSidebarOpen((v) => !v)}
            mobileOpen={mobileSidebarOpen}
            onCloseMobile={() => setMobileSidebarOpen(false)}
            userProfile={userProfile}
            onProfileChange={setUserProfile}
            onFileUpload={handleFileUpload}
            hasRoadmap={Boolean(rawRoadmapJson)}
            onApplySidebarChanges={() =>
              handleRecalculateRoadmap(
                `Обнови маршрут с учётом новых параметров профиля: класс ${userProfile.grade}, цель: ${userProfile.target_level}, бюджет: ${userProfile.budget}, предметы: ${userProfile.subjects || 'по диалогу'}`,
              )
            }
          />
        )}

        <main className="min-w-0 flex-1 px-4 py-6 md:px-8">
          {role === 'student' && !isReadOnlyLink ? (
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
              onRoadmapChange={handleManualRoadmapChange}
              requestsLeft={20 - requestsUsed}
              portfolioFilename={userProfile.portfolio_filename}
              signature={signature}
              onSignatureChange={setSignature}
            />
          ) : (
            <ParentDashboard
              roadmap={roadmap}
              sessionId={sessionId}
              summary={summary}
              professions={professions}
              userProfile={userProfile}
            />
          )}
        </main>
      </div>
    </div>
  )
}