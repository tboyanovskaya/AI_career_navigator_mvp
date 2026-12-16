'use client'

import { useEffect, useRef, useState } from 'react'
import { Bot, Loader2, Send } from 'lucide-react'
import { cn } from '@/lib/utils'
import { quickReplies, type ChatMessage } from '@/lib/data'

type Props = {
  messages: ChatMessage[]
  onSendMessage: (text: string) => Promise<void>
  onGenerateRoadmap: () => Promise<void>
  requestsLeft: number
  onGenerateSuccess: () => void
}

export function InterviewTab({
  messages,
  onSendMessage,
  onGenerateRoadmap,
  requestsLeft,
  onGenerateSuccess,
}: Props) {
  const [input, setInput] = useState('')
  const [thinking, setThinking] = useState(false)
  const [generating, setGenerating] = useState(false)
  const listRef = useRef<HTMLDivElement>(null)

  const safeMessages = Array.isArray(messages) ? messages : []
  const lastAiMsg = [...safeMessages].reverse().find((m) => m.author === 'ai')?.text || ''
  const readyToGenerate = /сформировать персональную траекторию/i.test(lastAiMsg)

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, thinking])

  const send = async (text: string) => {
    const value = text.trim()
    if (!value || thinking) return
    setInput('')
    setThinking(true)
    try {
      await onSendMessage(value)
    } catch (e: any) {
      console.error('Ошибка отправки:', e)
      alert(`Ошибка: ${e?.message || JSON.stringify(e)}`)
    } finally {
      setThinking(false)
    }
  }

  const generate = async () => {
    if (generating) return
    setGenerating(true)
    try {
      await onGenerateRoadmap()
      onGenerateSuccess()
    } catch (e: any) {
      console.error('Ошибка генерации:', e)
      alert(`Ошибка генерации: ${e?.message || JSON.stringify(e)}`)
    } finally {
      setGenerating(false)
    }
  }

  return (
    <section className="flex flex-col overflow-hidden rounded-2xl border border-border bg-card shadow-card">
      <div className="flex items-center gap-3 border-b border-border px-5 py-3.5">
        <span className="flex size-9 items-center justify-center rounded-full bg-mint text-primary">
          <Bot className="size-5" aria-hidden="true" />
        </span>
        <div className="flex flex-col">
          <h2 className="text-sm font-semibold">ИИ-наставник (GigaChat)</h2>
          <p className="text-xs text-muted-foreground">Отвечай свободно — правильных ответов нет</p>
        </div>
        <span className="ml-auto rounded-full bg-muted px-2.5 py-1 text-xs text-muted-foreground">
          Осталось запросов: {requestsLeft}
        </span>
      </div>

      <div
        ref={listRef}
        className="flex h-[420px] flex-col gap-4 overflow-y-auto bg-background/60 px-4 py-5 md:px-6"
        aria-live="polite"
      >
        {safeMessages.map((m) => (
          <div key={m.id} className={cn('flex gap-2.5', m.author === 'student' && 'flex-row-reverse')}>
            {m.author === 'ai' ? (
              <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground">
                <Bot className="size-4" aria-hidden="true" />
              </span>
            ) : (
              <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-secondary text-xs font-semibold text-secondary-foreground">
                Я
              </span>
            )}
            <div
              className={cn(
                'max-w-[78%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed',
                m.author === 'ai'
                  ? 'rounded-tl-sm border border-border bg-card'
                  : 'rounded-tr-sm bg-primary text-primary-foreground',
              )}
            >
              {m.text}
            </div>
          </div>
        ))}
        {thinking && (
          <div className="flex items-center gap-2 pl-10 text-xs text-muted-foreground">
            <Loader2 className="size-3.5 animate-spin" aria-hidden="true" />
            GigaChat печатает ответ…
          </div>
        )}
      </div>

      <div className="flex flex-col gap-3 border-t border-border px-4 py-4 md:px-6">
        <div className="flex flex-wrap gap-2">
          {(quickReplies || []).map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => send(q)}
              disabled={thinking}
              className="rounded-full border border-primary/25 bg-mint px-3 py-1.5 text-xs font-medium text-mint-foreground transition-colors hover:border-primary/50 disabled:opacity-50"
            >
              {q}
            </button>
          ))}
        </div>

        <form
          className="flex items-center gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            send(input)
          }}
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Расскажи о себе, своих интересах и любимых занятиях…"
            className="h-11 flex-1 rounded-xl border border-border bg-card px-4 text-sm outline-none placeholder:text-muted-foreground focus:border-primary/50"
          />
          <button
            type="submit"
            disabled={!input.trim() || thinking}
            className="inline-flex size-11 items-center justify-center rounded-xl border border-border bg-card text-primary transition-colors hover:bg-mint disabled:opacity-40"
          >
            <Send className="size-4" />
          </button>
        </form>

        <button
          type="button"
          onClick={generate}
          disabled={generating}
          className={cn(
            'inline-flex h-12 items-center justify-center gap-2 rounded-xl bg-primary px-6 text-sm font-semibold text-primary-foreground shadow-card transition-all hover:bg-primary/90 disabled:opacity-80',
            readyToGenerate && 'ring-4 ring-primary/30',
          )}
        >
          {generating ? (
            <>
              <Loader2 className="size-4 animate-spin" aria-hidden="true" />
              GigaChat-3-Pro подбирает профессии и вузы Новосибирска…
            </>
          ) : (
            '🚀 Сформировать персональную траекторию'
          )}
        </button>
      </div>
    </section>
  )
}
