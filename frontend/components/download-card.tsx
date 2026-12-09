'use client'

import { Download, FileText, FileType2 } from 'lucide-react'
import { getExportUrl } from '@/lib/api'

type Props = { format: 'PDF' | 'DOCX'; title: string; hint: string; sessionId: string }

export function DownloadCard({ format, title, hint, sessionId }: Props) {
  const Icon = format === 'PDF' ? FileText : FileType2

  return (
    <a
      href={getExportUrl(sessionId, format)}
      download
      className="group flex items-center gap-4 rounded-2xl border border-border bg-card p-4 text-left shadow-card transition-colors hover:border-primary/40"
    >
      <span className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-mint text-primary">
        <Icon className="size-6" aria-hidden="true" />
      </span>
      <span className="flex min-w-0 flex-1 flex-col gap-0.5">
        <span className="text-sm font-semibold">{title}</span>
        <span className="text-xs text-muted-foreground">{hint}</span>
      </span>
      <span className="flex size-9 shrink-0 items-center justify-center rounded-lg border border-border text-muted-foreground group-hover:text-primary">
        <Download className="size-4" aria-hidden="true" />
      </span>
    </a>
  )
}
