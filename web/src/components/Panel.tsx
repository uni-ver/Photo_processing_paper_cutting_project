import type { ReactNode } from 'react'

interface Props {
  title: string
  right?: ReactNode
  children: ReactNode
  className?: string
}

export function Panel({ title, right, children, className = '' }: Props) {
  return (
    <section
      className={`rounded-lg border border-white/10 bg-[#1b1714]/90 p-3 ${className}`}
    >
      <header className="mb-2 flex items-center justify-between gap-2">
        <h3 className="text-xs font-medium tracking-wide text-[#c9bcae]">{title}</h3>
        {right}
      </header>
      {children}
    </section>
  )
}
