'use client'

import { Check, Compass, Eye, HelpCircle, Link2, PanelLeft, PlusCircle, RotateCcw, Sparkles } from 'lucide-react'
import { cn } from '@/lib/utils'
import { AI_LIMIT, type Role } from '@/lib/data'
import { useCopy } from '@/hooks/use-copy'
import { ThemeToggle } from '@/components/theme-toggle'

type Props = {
  role: Role
  onRoleChange: (role: Role) => void
  requestsUsed: number
  sessionId: string
  isReadOnlyLink?: boolean
  onOpenMobileSidebar: () => void
  onOpenHelp: () => void
}

const roles: { value: Role; label: string; short: string }[] = [
  { value: 'student', label: '🎒 Кабинет ученика', short: '🎒 Ученик' },
  { value: 'parent', label: '👨‍👩‍👧 Режим родителя / педагога', short: '👨‍👩‍👧 Родитель' },
]

export function AppHeader({
  role,
  onRoleChange,
  requestsUsed,
  sessionId,
  isReadOnlyLink = false,
  onOpenMobileSidebar,
  onOpenHelp,
}: Props) {
  const { copied, copy } = useCopy()
  const nearLimit = requestsUsed >= AI_LIMIT - 3

  const shareUrl =
    typeof window !== 'undefined'
      ? `${window.location.origin}/?session_id=${sessionId}&mode=readonly`
      : `?session_id=${sessionId}&mode=readonly`

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-card/90 backdrop-blur">
      <div className="mx-auto flex max-w-screen-2xl flex-wrap items-center gap-3 px-4 py-3 md:px-8">
        {!isReadOnlyLink && (
          <button
            type="button"
            onClick={onOpenMobileSidebar}
            className="inline-flex size-9 items-center justify-center rounded-lg border border-border text-muted-foreground hover:bg-muted lg:hidden"
            aria-label="Открыть профиль и портфолио"
          >
            <PanelLeft className="size-4" />
          </button>
        )}

        <div className="flex items-center gap-2.5">
          <span className="flex size-9 items-center justify-center rounded-xl bg-primary text-primary-foreground">
            <Compass className="size-5" aria-hidden="true" />
          </span>
          <div className="flex flex-col leading-tight sm:flex-row sm:items-center sm:gap-2.5">
            <span className="font-heading text-lg font-bold tracking-tight">Траектория.ИИ</span>
            <span className="w-fit rounded-full border border-primary/20 bg-mint px-2 py-0.5 text-[11px] font-medium text-mint-foreground">
              Пилот: г. Новосибирск
            </span>
          </div>
        </div>

        {isReadOnlyLink ? (
          <div className="order-last flex w-full items-center justify-center gap-2 rounded-xl border border-primary/25 bg-mint px-3.5 py-1.5 text-xs font-semibold text-mint-foreground md:order-none md:mx-auto md:w-auto">
            <Eye className="size-3.5 text-primary" />
            Режим просмотра для родителя и профориентолога (только чтение)
          </div>
        ) : (
          <div
            role="radiogroup"
            aria-label="Режим просмотра"
            className="order-last flex w-full rounded-xl border border-border bg-muted p-1 md:order-none md:mx-auto md:w-auto"
          >
            {roles.map((r) => (
              <button
                key={r.value}
                type="button"
                role="radio"
                aria-checked={role === r.value}
                onClick={() => onRoleChange(r.value)}
                className={cn(
                  'flex-1 rounded-lg px-3 py-1.5 text-sm font-medium transition-colors md:flex-none',
                  role === r.value
                    ? 'bg-card text-foreground shadow-card'
                    : 'text-muted-foreground hover:text-foreground',
                )}
              >
                <span className="hidden sm:inline">{r.label}</span>
                <span className="sm:hidden">{r.short}</span>
              </button>
            ))}
          </div>
        )}

        <div className="ml-auto flex items-center gap-2 md:ml-0">
          <ThemeToggle />

          <div className="hidden items-center gap-1 rounded-lg border border-border bg-card py-1 pr-1 pl-2.5 sm:flex">
            <span className="text-xs text-muted-foreground">
              Сессия: <span className="font-mono font-medium text-foreground">#{sessionId}</span>
            </span>
            <button
              type="button"
              onClick={() => copy(shareUrl)}
              className="inline-flex size-6 items-center justify-center rounded-md text-muted-foreground hover:bg-muted hover:text-foreground"
              aria-label={copied ? 'Ссылка скопирована' : 'Скопировать ссылку для семьи'}
              title="Скопировать ссылку только для чтения"
            >
              {copied ? <Check className="size-3.5 text-primary" /> : <Link2 className="size-3.5" />}
            </button>
          </div>

          <button
            type="button"
            onClick={() => {
              window.location.href = window.location.origin
            }}
            title={isReadOnlyLink ? 'Создать свою собственную траекторию' : 'Начать новую сессию с нуля'}
            className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-border bg-card px-2.5 text-xs font-medium text-muted-foreground hover:bg-muted hover:text-foreground"
          >
            {isReadOnlyLink ? (
              <>
                <PlusCircle className="size-3.5 text-primary" aria-hidden="true" />
                <span>Пройти самому</span>
              </>
            ) : (
              <>
                <RotateCcw className="size-3.5" aria-hidden="true" />
                <span className="hidden xl:inline">Новая сессия</span>
              </>
            )}
          </button>

          {!isReadOnlyLink && (
            <>
              <button
                type="button"
                onClick={onOpenHelp}
                title="Как пользоваться сервисом (подсказки)"
                className="inline-flex size-8 items-center justify-center rounded-lg border border-border bg-card text-muted-foreground hover:bg-muted hover:text-foreground"
                aria-label="Открыть подсказки"
              >
                <HelpCircle className="size-4" />
              </button>

              <div
                className={cn(
                  'flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium',
                  nearLimit
                    ? 'border-warning/30 bg-warning-soft text-warning-foreground'
                    : 'border-primary/20 bg-mint text-mint-foreground',
                )}
                aria-live="polite"
              >
                <Sparkles className="size-3.5" aria-hidden="true" />
                Запросы ИИ: {requestsUsed} / {AI_LIMIT}
              </div>
            </>
          )}
        </div>
      </div>
    </header>
  )
}