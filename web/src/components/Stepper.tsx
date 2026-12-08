import { STEPS, useProject, type StepId } from '../store/useProject'

export function Stepper() {
  const step = useProject((s) => s.step)
  const setStep = useProject((s) => s.setStep)

  return (
    <nav className="flex items-center gap-1 border-b border-white/10 bg-[#181512] px-4 py-2">
      {STEPS.map((s, i) => {
        const active = s.id === step
        return (
          <button
            key={s.id}
            onClick={() => setStep(s.id as StepId)}
            title={s.hint}
            className={`group flex items-center gap-2 rounded-md px-3 py-1.5 text-left transition ${
              active ? 'bg-[#c8102e]/20 text-[#ffd9d9]' : 'text-[#a3968a] hover:bg-white/5'
            }`}
          >
            <span
              className={`flex h-5 w-5 items-center justify-center rounded-full text-[11px] ${
                active ? 'bg-[#c8102e] text-white' : 'bg-white/10 text-[#a3968a]'
              }`}
            >
              {i + 1}
            </span>
            <span className="text-sm">{s.label.replace(/^[①-⑤]\s*/, '')}</span>
          </button>
        )
      })}
    </nav>
  )
}
