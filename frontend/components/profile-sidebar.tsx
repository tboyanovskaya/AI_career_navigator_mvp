'use client'

import { useEffect, useRef, useState } from 'react'
import {
  CheckCircle2,
  ChevronsLeft,
  ChevronsRight,
  FileText,
  Loader2,
  Search,
  UploadCloud,
  UserRound,
  X,
} from 'lucide-react'
import { cn } from '@/lib/utils'

type Props = {
  open: boolean
  onToggle: () => void
  mobileOpen: boolean
  onCloseMobile: () => void
  userProfile: any
  onProfileChange: (profile: any) => void
  onFileUpload: (file: File) => Promise<void>
}

const grades = ['8', '9', '10', '11']

// Полный перечень школьных предметов (8–11 классы по ФГОС РФ)
const SCHOOL_SUBJECTS = [
  'Математика',
  'Алгебра',
  'Геометрия',
  'Вероятность и статистика',
  'Информатика',
  'Физика',
  'Астрономия',
  'Биология',
  'Химия',
  'Естествознание',
  'Экология',
  'Русский язык',
  'Литература',
  'Родной язык и литература',
  'Английский язык',
  'Немецкий язык',
  'Французский язык',
  'Китайский язык',
  'История',
  'Обществознание',
  'Право',
  'Экономика',
  'География',
  'ИЗО и черчение',
  'Мировая художественная культура (МХК)',
  'Музыка',
  'Труд (Технология)',
  'Основы безопасности и защиты Родины (ОБЗР)',
  'Физическая культура',
]

const goals = ['Вуз', 'ССУЗ (Колледж)', 'Пока не определился']

const budgets = [
  { value: 'Только бесплатные курсы и бюджет', label: 'Только бесплатные курсы и бюджет' },
  { value: 'Бесплатные + платные программы', label: 'Все программы' },
]

function SectionLabel({ children, htmlFor }: { children: React.ReactNode; htmlFor?: string }) {
  return (
    <label htmlFor={htmlFor} className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">
      {children}
    </label>
  )
}

function SidebarContent({
  userProfile,
  onProfileChange,
  onFileUpload,
}: {
  userProfile: any
  onProfileChange: (p: any) => void
  onFileUpload: (file: File) => Promise<void>
}) {
  const currentGrade = (userProfile?.grade || '9 класс').replace(' класс', '')
  const subjectsList: string[] = userProfile?.subjects
    ? String(userProfile.subjects)
        .split(',')
        .map((s: string) => s.trim())
        .filter(Boolean)
    : []

  const [query, setQuery] = useState('')
  const [dropdownOpen, setDropdownOpen] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const wrapperRef = useRef<HTMLDivElement>(null)

  // Закрываем выпадающий список при клике вне поля поиска
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
        setDropdownOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const updateSubjects = (next: string[]) => {
    onProfileChange({ ...userProfile, subjects: next.join(', ') })
  }

  // Фильтруем предметы строго по введенному тексту
  const filteredSubjects = SCHOOL_SUBJECTS.filter(
    (subj) =>
      !subjectsList.includes(subj) &&
      subj.toLowerCase().includes(query.trim().toLowerCase()),
  )

  const selectSubject = (subj: string) => {
    if (!subjectsList.includes(subj)) {
      updateSubjects([...subjectsList, subj])
    }
    setQuery('')
    setDropdownOpen(false)
  }

  const handleFiles = async (list: FileList | null) => {
    if (!list || list.length === 0) return
    const file = list[0]
    if (!/\.(pdf|docx|txt)$/i.test(file.name)) {
      alert('Поддерживаются только форматы PDF, DOCX и TXT')
      return
    }
    setUploading(true)
    try {
      await onFileUpload(file)
    } catch {
      alert('Не удалось распознать файл. Проверьте, запущен ли сервер FastAPI на порту 8000.')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-2">
        <SectionLabel>Класс</SectionLabel>
        <div className="grid grid-cols-4 gap-1 rounded-lg border border-border bg-muted p-1" role="radiogroup">
          {grades.map((g) => (
            <button
              key={g}
              type="button"
              onClick={() => onProfileChange({ ...userProfile, grade: `${g} класс` })}
              className={cn(
                'rounded-md py-1.5 text-sm font-medium transition-colors',
                currentGrade === g ? 'bg-card text-foreground shadow-card' : 'text-muted-foreground hover:text-foreground',
              )}
            >
              {g}
            </button>
          ))}
        </div>
      </div>

      <fieldset className="flex flex-col gap-2">
        <legend className="mb-2 text-xs font-semibold tracking-wide text-muted-foreground uppercase">Цель</legend>
        {goals.map((g) => (
          <label
            key={g}
            className={cn(
              'flex cursor-pointer items-center gap-2.5 rounded-lg border px-3 py-2 text-sm transition-colors',
              userProfile?.target_level === g
                ? 'border-primary/40 bg-mint text-mint-foreground'
                : 'border-border bg-card hover:bg-muted',
            )}
          >
            <input
              type="radio"
              name="goal"
              value={g}
              checked={userProfile?.target_level === g}
              onChange={() => onProfileChange({ ...userProfile, target_level: g })}
              className="accent-primary"
            />
            {g}
          </label>
        ))}
      </fieldset>

      <div className="flex flex-col gap-2" ref={wrapperRef}>
        <SectionLabel htmlFor="subject-search">Любимые предметы</SectionLabel>

        {/* Выбранные теги-чипсы */}
        {subjectsList.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {subjectsList.map((s: string) => (
              <span
                key={s}
                className="inline-flex items-center gap-1 rounded-md bg-mint py-1 pr-1.5 pl-2.5 text-xs font-medium text-mint-foreground"
              >
                {s}
                <button
                  type="button"
                  onClick={() => updateSubjects(subjectsList.filter((x: string) => x !== s))}
                  className="rounded p-0.5 hover:bg-primary/10"
                  aria-label={`Удалить предмет ${s}`}
                >
                  <X className="size-3" />
                </button>
              </span>
            ))}
          </div>
        )}

        {/* Поле строгого автодополнения */}
        <div className="relative">
          <div className="flex items-center rounded-lg border border-border bg-card px-2.5 focus-within:border-primary/50 focus-within:ring-3 focus-within:ring-primary/10">
            <Search className="mr-2 size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
            <input
              id="subject-search"
              type="text"
              value={query}
              onFocus={() => setDropdownOpen(true)}
              onChange={(e) => {
                setQuery(e.target.value)
                setDropdownOpen(true)
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault()
                  if (filteredSubjects.length > 0) {
                    selectSubject(filteredSubjects[0])
                  }
                } else if (e.key === 'Escape') {
                  setDropdownOpen(false)
                }
              }}
              placeholder="Начни вводить предмет…"
              className="h-9 w-full bg-transparent text-sm outline-none placeholder:text-muted-foreground"
              autoComplete="off"
            />
            {query && (
              <button
                type="button"
                onClick={() => setQuery('')}
                className="text-muted-foreground hover:text-foreground"
                aria-label="Очистить поиск"
              >
                <X className="size-3.5" />
              </button>
            )}
          </div>

          {dropdownOpen && (
            <ul
              role="listbox"
              className="absolute z-50 mt-1 max-h-48 w-full overflow-y-auto rounded-xl border border-border bg-card p-1 shadow-lg"
            >
              {filteredSubjects.length > 0 ? (
                filteredSubjects.map((subj) => (
                  <li key={subj}>
                    <button
                      type="button"
                      onClick={() => selectSubject(subj)}
                      className="flex w-full items-center rounded-lg px-2.5 py-1.5 text-left text-sm transition-colors hover:bg-mint hover:text-mint-foreground"
                    >
                      {subj}
                    </button>
                  </li>
                ))
              ) : (
                <li className="px-2.5 py-2 text-xs text-muted-foreground">
                  Предмет не найден в школьной программе
                </li>
              )}
            </ul>
          )}
        </div>
      </div>

      <fieldset className="flex flex-col gap-2">
        <legend className="mb-2 text-xs font-semibold tracking-wide text-muted-foreground uppercase">
          Формат и бюджет
        </legend>
        {budgets.map((b) => (
          <label key={b.value} className="flex cursor-pointer items-start gap-2.5 text-sm leading-snug">
            <input
              type="radio"
              name="budget"
              value={b.value}
              checked={userProfile?.budget === b.value}
              onChange={() => onProfileChange({ ...userProfile, budget: b.value })}
              className="mt-0.5 accent-primary"
            />
            {b.label}
          </label>
        ))}
      </fieldset>

      <div className="flex flex-col gap-2">
        <SectionLabel>Портфолио и оценки</SectionLabel>
        <button
          type="button"
          onClick={() => inputRef.current?.click()}
          onDragOver={(e) => {
            e.preventDefault()
            setDragging(true)
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => {
            e.preventDefault()
            setDragging(false)
            handleFiles(e.dataTransfer.files)
          }}
          className={cn(
            'flex flex-col items-center gap-1.5 rounded-xl border-2 border-dashed px-4 py-5 text-center transition-colors',
            dragging ? 'border-primary bg-mint' : 'border-border bg-card hover:border-primary/40 hover:bg-mint/50',
          )}
        >
          <UploadCloud className="size-6 text-primary" aria-hidden="true" />
          <span className="text-sm font-medium">Перетащите файл или выберите</span>
          <span className="text-xs text-muted-foreground">PDF, DOCX, TXT · до 10 МБ</span>
        </button>
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx,.txt"
          className="sr-only"
          onChange={(e) => {
            handleFiles(e.target.files)
            e.target.value = ''
          }}
        />

        {uploading && (
          <div className="flex items-center gap-2 rounded-lg border border-border bg-card px-2.5 py-2 text-xs text-muted-foreground">
            <Loader2 className="size-3.5 animate-spin text-primary" aria-hidden="true" />
            Извлекаем текст из документа…
          </div>
        )}

        {userProfile?.portfolio_filename && !uploading && (
          <div className="flex items-center gap-2 rounded-lg border border-border bg-card px-2.5 py-2 text-xs">
            <FileText className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
            <span className="min-w-0 flex-1 truncate font-medium">{userProfile.portfolio_filename}</span>
            <span className="inline-flex shrink-0 items-center gap-1 text-primary">
              <CheckCircle2 className="size-3.5" aria-hidden="true" />
              распознано
            </span>
          </div>
        )}
      </div>
    </div>
  )
}

export function ProfileSidebar({
  open,
  onToggle,
  mobileOpen,
  onCloseMobile,
  userProfile,
  onProfileChange,
  onFileUpload,
}: Props) {
  return (
    <>
      {/* Десктопный сайдбар */}
      <aside
        aria-label="Профиль и портфолио"
        className={cn(
          'sticky top-[61px] hidden h-[calc(100vh-61px)] shrink-0 border-r border-border bg-card transition-[width] duration-200 lg:block',
          open ? 'w-80' : 'w-14',
        )}
      >
        {open ? (
          <div className="flex h-full flex-col">
            <div className="flex items-center justify-between border-b border-border px-5 py-3.5">
              <h2 className="flex items-center gap-2 text-sm font-semibold">
                <UserRound className="size-4 text-primary" aria-hidden="true" />
                Профиль и портфолио
              </h2>
              <button
                type="button"
                onClick={onToggle}
                className="inline-flex size-7 items-center justify-center rounded-md text-muted-foreground hover:bg-muted"
                aria-label="Свернуть панель"
              >
                <ChevronsLeft className="size-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto px-5 py-5">
              <SidebarContent userProfile={userProfile} onProfileChange={onProfileChange} onFileUpload={onFileUpload} />
            </div>
          </div>
        ) : (
          <div className="flex h-full flex-col items-center gap-3 py-3.5">
            <button
              type="button"
              onClick={onToggle}
              className="inline-flex size-9 items-center justify-center rounded-md text-muted-foreground hover:bg-muted"
              aria-label="Развернуть панель"
            >
              <ChevronsRight className="size-4" />
            </button>
            <div className="flex flex-col items-center gap-2">
              <span className="inline-flex size-9 items-center justify-center rounded-full bg-mint text-mint-foreground">
                <UserRound className="size-4" aria-hidden="true" />
              </span>
            </div>
          </div>
        )}
      </aside>

      {/* Мобильная панель */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="absolute inset-0 bg-foreground/30 backdrop-blur-sm"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="absolute inset-y-0 left-0 flex w-80 max-w-[85vw] flex-col bg-card shadow-xl">
            <div className="flex items-center justify-between border-b border-border px-5 py-3.5">
              <h2 className="flex items-center gap-2 text-sm font-semibold">
                <UserRound className="size-4 text-primary" aria-hidden="true" />
                Профиль и портфолио
              </h2>
              <button
                type="button"
                onClick={onCloseMobile}
                className="inline-flex size-7 items-center justify-center rounded-md text-muted-foreground hover:bg-muted"
                aria-label="Закрыть панель"
              >
                <X className="size-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto px-5 py-5">
              <SidebarContent userProfile={userProfile} onProfileChange={onProfileChange} onFileUpload={onFileUpload} />
            </div>
          </div>
        </div>
      )}
    </>
  )
}