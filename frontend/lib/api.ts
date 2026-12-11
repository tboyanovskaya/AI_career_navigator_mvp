const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000'

export async function createOrLoadSession(sessionId?: string | null) {
  if (sessionId && sessionId !== 'loading...' && sessionId !== 'a8f92c') {
    try {
      const res = await fetch(`${API_BASE}/api/session/${sessionId}`)
      if (res.ok) {
        return await res.json()
      }
    } catch {
      // Если старая сессия не найдена, создаем новую ниже
    }
  }
  const res = await fetch(`${API_BASE}/api/session`, { method: 'POST' })
  if (!res.ok) {
    throw new Error('Не удалось подключиться к серверу FastAPI на порту 8000')
  }
  return await res.json()
}

export async function uploadPortfolioFile(sessionId: string, file: File) {
  const formData = new FormData()
  formData.append('file', file)
  const res = await fetch(`${API_BASE}/api/upload/${sessionId}`, {
    method: 'POST',
    body: formData,
  })
  if (!res.ok) {
    throw new Error('Ошибка при загрузке и распознавании файла')
  }
  return await res.json()
}

export async function sendChatMessage(sessionId: string, message: string, userProfile: any) {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      message,
      user_profile: userProfile,
    }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Ошибка при обращении к GigaChat')
  }
  return await res.json()
}

export async function generateRoadmapApi(sessionId: string, userProfile: any) {
  const res = await fetch(`${API_BASE}/api/roadmap/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      user_profile: userProfile,
    }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Ошибка генерации траектории')
  }
  return await res.json()
}

export async function recalculateRoadmapApi(
  sessionId: string,
  roadmapData: any,
  userEdits: string,
  userProfile: any = {},
) {
  const res = await fetch(`${API_BASE}/api/roadmap/recalculate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      roadmap_data: roadmapData,
      user_edits: userEdits,
      user_profile: userProfile,
    }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || 'Ошибка пересчета траектории')
  }
  return await res.json()
}

export async function saveManualRoadmapApi(sessionId: string, userProfile: any, roadmapData: any) {
  const res = await fetch(`${API_BASE}/api/roadmap/save`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      user_profile: userProfile,
      roadmap_data: roadmapData,
    }),
  })
  return res.ok
}

export function getExportUrl(sessionId: string, format: 'PDF' | 'DOCX', signature: string = '') {
  const query = signature.trim() ? `?signature=${encodeURIComponent(signature.trim())}` : ''
  return `${API_BASE}/api/export/${format.toLowerCase()}/${sessionId}${query}`
}
