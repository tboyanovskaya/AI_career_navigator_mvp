'use client'

import { useState } from 'react'
import { CheckCircle2, Download, FileText, FileType2, Loader2 } from 'lucide-react'
import { getExportUrl } from '@/lib/api'

type Props = {
  format: 'PDF' | 'DOCX'
  title: string
  hint: string
  sessionId: string
  signature?: string
}

export function DownloadCard({ format, title, hint, sessionId, signature = '' }: Props) {
  const [loading, setLoading] = useState(false)
  const [done, setDone] = useState(false)
  const Icon = format === 'PDF' ? FileText : FileType2

  const handleDownload = async () => {
    if (loading) return
    setLoading(true)
    setDone(false)
    try {
      const url = getExportUrl(sessionId, format, signature)
      const res = await fetch(url)
      if (!res.ok) {
        const err = await res.json().catch(() => ({}))
        throw new Error(err.detail || 'Сначала сформируйте траекторию во вкладке 1')
      }
      const blob = await res.blob()
      const downloadUrl = window.URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = downloadUrl
      a.download = `trajectory_nsk_${sessionId}.${format.toLowerCase()}`
      document.body.appendChild(a)
      a.click()
      a.remove()
      window.URL.revokeObjectURL(downloadUrl)
      setDone(true)
    } catch (e: any) {
      alert(`Не удалось скачать ${format}: ${e?.message || 'проверьте сервер'}`)
    } finally {
      setLoading(false)
    }
  }

  return (
    <button
      type="button"
      onClick={handleDownload}
      disabled={loading}
      className="group flex w-full items-center gap-4 rounded-2xl border border-border bg-card p-4 text-left shadow-card transition-colors hover:border-primary/40 disabled:opacity-60"
    >
      <span className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-mint text-primary">
        <Icon className="size-6" aria-hidden="true" />
      </span>
      <span className="flex min-w-0 flex-1 flex-col gap-0.5">
        <span className="text-sm font-semibold">{title}</span>
        <span className="text-xs text-muted-foreground">
          {loading ? 'Формируем документ…' : done ? 'Файл скачан ✓' : hint}
        </span>
      </span>
      <span className="flex size-9 shrink-0 items-center justify-center rounded-lg border border-border text-muted-foreground group-hover:text-primary">
        {loading ? (
          <Loader2 className="size-4 animate-spin" />
        ) : done ? (
          <CheckCircle2 className="size-4 text-primary" />
        ) : (
          <Download className="size-4" />
        )}
      </span>
    </button>
  )
}
