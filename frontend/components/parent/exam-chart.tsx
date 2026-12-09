'use client'

import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { examTargets } from '@/lib/data'

export function ExamChart() {
  return (
    <div
      className="h-64 w-full"
      role="img"
      aria-label={examTargets.map((e) => `${e.exam}: сейчас ${e.current}, цель ${e.target}`).join('; ')}
    >
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={examTargets} layout="vertical" margin={{ left: 8, right: 16 }} barGap={4}>
          <CartesianGrid horizontal={false} stroke="var(--border)" />
          <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11, fill: 'var(--muted-foreground)' }} />
          <YAxis
            type="category"
            dataKey="exam"
            width={110}
            tick={{ fontSize: 11, fill: 'var(--foreground)' }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip contentStyle={{ borderRadius: 10, border: '1px solid var(--border)', fontSize: 12 }} />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="current" name="Сейчас" fill="#99d5cd" radius={[0, 4, 4, 0]} barSize={10} />
          <Bar dataKey="target" name="Цель" fill="var(--primary)" radius={[0, 4, 4, 0]} barSize={10} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
