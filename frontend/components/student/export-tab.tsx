'use client'

import { Check, Copy, Link2, ShieldCheck, UserCheck } from 'lucide-react'
import { useCopy } from '@/hooks/use-copy'
import { DownloadCard } from '@/components/download-card'

type Props = {
  sessionId: string
  signature: string
  onSignatureChange: (val: string) => void
}

export function ExportTab({ sessionId, signature, onSignatureChange }: Props) {
  const { copied, copy } = useCopy()

  const shareUrl =
    typeof window !== 'undefined'
      ? `${window.location.origin}/?session_id=${sessionId}&mode=readonly`
      : `?session_id=${sessionId}&mode=readonly`

  return (
    <div className="grid gap-6 lg:grid-cols-5">
      <section className="flex flex-col gap-4 rounded-2xl border border-border bg-card p-5 shadow-card lg:col-span-3">
        <h2 className="flex items-center gap-2 text-base font-semibold">
          <Link2 className="size-4 text-primary" aria-hidden="true" />
          Персональная ссылка для семьи и педагога
        </h2>
        <div className="flex flex-col gap-2 sm:flex-row">
          <label htmlFor="share-url" className="sr-only">
            Ссылка на сессию
          </label>
          <input
            id="share-url"
            readOnly
            value={shareUrl}
            onFocus={(e) => e.target.select()}
            className="h-11 flex-1 rounded-xl border border-border bg-background px-4 font-mono text-sm"
          />
          <button
            type="button"
            onClick={() => copy(shareUrl)}
            className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-primary-foreground hover:bg-primary/90"
          >
            {copied ? <Check className="size-4" aria-hidden="true" /> : <Copy className="size-4" aria-hidden="true" />}
            <span aria-live="polite">{copied ? 'Скопировано' : 'Скопировать'}</span>
          </button>
        </div>
        <p className="text-sm leading-relaxed text-muted-foreground text-pretty">
          По этой ссылке траектория сразу откроется в <strong className="text-foreground">режиме только для чтения</strong>{' '}
          (кабинет родителя / профориентолога) — изменить шаги или переписку по ней нельзя.
        </p>
        <div className="flex items-start gap-2 rounded-xl bg-mint p-3 text-xs leading-relaxed text-mint-foreground">
          <ShieldCheck className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          В базе данных не хранятся ФИО — персональные данные ученика защищены.
        </div>
      </section>

      <section className="flex flex-col gap-4 lg:col-span-2">
        <h2 className="text-base font-semibold">Скачать отчёт</h2>

        <div className="flex flex-col gap-1.5 rounded-2xl border border-border bg-card p-4 shadow-card">
          <label htmlFor="report-signature" className="flex items-center gap-1.5 text-xs font-semibold text-foreground">
            <UserCheck className="size-3.5 text-primary" />
            Подпись для документа (необязательно)
          </label>
          <input
            id="report-signature"
            type="text"
            value={signature}
            onChange={(e) => onSignatureChange(e.target.value)}
            placeholder="Например: Иванов Иван, 10А класс"
            className="h-9 rounded-lg border border-border bg-background px-3 text-sm outline-none focus:border-primary/50"
          />
          <span className="text-[11px] text-muted-foreground">
            Добавится только в шапку скачанного файла и не сохранится на сервере.
          </span>
        </div>

        <DownloadCard
          format="PDF"
          title="Скачать отчет в PDF"
          hint="Для печати и школьного портфолио"
          sessionId={sessionId}
          signature={signature}
        />
        <DownloadCard
          format="DOCX"
          title="Скачать отчет в DOCX"
          hint="Редактируемый документ Word"
          sessionId={sessionId}
          signature={signature}
        />
      </section>
    </div>
  )
}
