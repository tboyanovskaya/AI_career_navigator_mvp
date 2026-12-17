'use client'

import { useEffect, useState } from 'react'
import { Moon, Sun } from 'lucide-react'
import { cn } from '@/lib/utils'

type Props = {
  className?: string
}

export function ThemeToggle({ className }: Props) {
  const [isDark, setIsDark] = useState(false)
  const [mounted, setMounted] = useState(false)

  useEffect(() => {
    const root = document.documentElement
    const saved = localStorage.getItem('theme')
    const prefersDark =
      saved === 'dark' ||
      (!saved && window.matchMedia('(prefers-color-scheme: dark)').matches)

    if (prefersDark) {
      root.classList.add('dark')
      setIsDark(true)
    }
    setMounted(true)
  }, [])

  const toggleTheme = () => {
    const root = document.documentElement
    const next = !isDark
    root.classList.toggle('dark', next)
    localStorage.setItem('theme', next ? 'dark' : 'light')
    setIsDark(next)
  }

  if (!mounted) {
    // чтобы не было рассинхрона гидратации — рендерим заглушку того же размера
    return (
      <button
        type="button"
        aria-label="Переключить тему"
        className={cn(
          'inline-flex size-8 items-center justify-center rounded-lg border border-border bg-card',
          className,
        )}
      />
    )
  }

  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={isDark ? 'Включить светлую тему' : 'Включить тёмную тему'}
      title={isDark ? 'Светлая тема' : 'Тёмная тема'}
      className={cn(
        'inline-flex size-8 items-center justify-center rounded-lg border border-border bg-card text-muted-foreground transition-colors hover:bg-muted hover:text-foreground',
        className,
      )}
    >
      {isDark ? <Sun className="size-4" /> : <Moon className="size-4" />}
    </button>
  )
}