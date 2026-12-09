'use client'

import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer, Tooltip } from 'recharts'
import { radarData } from '@/lib/data'

export function AptitudeRadar() {
  return (
    <div className="h-72 w-full" role="img" aria-label={radarData.map((d) => `${d.axis}: ${d.value}`).join(', ')}>
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={radarData} outerRadius="72%">
          <PolarGrid stroke="var(--border)" />
          <PolarAngleAxis dataKey="axis" tick={{ fill: 'var(--foreground)', fontSize: 12 }} />
          <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
          <Tooltip
            formatter={(v) => [v, 'Балл']}
            contentStyle={{
              borderRadius: 10,
              border: '1px solid var(--border)',
              fontSize: 12,
              boxShadow: 'var(--shadow-card)',
            }}
          />
          <Radar
            dataKey="value"
            stroke="var(--primary)"
            fill="var(--primary)"
            fillOpacity={0.18}
            strokeWidth={2}
            dot={{ r: 3, fill: 'var(--primary)' }}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}
