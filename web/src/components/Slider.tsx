interface Props {
  label: string
  value: number
  min: number
  max: number
  step: number
  onChange: (value: number) => void
  format?: (value: number) => string
}

export function Slider({ label, value, min, max, step, onChange, format }: Props) {
  return (
    <label className="block">
      <div className="mb-1 flex items-center justify-between text-xs text-[#a3968a]">
        <span>{label}</span>
        <span className="tabular-nums text-[#f2e9dc]">{format ? format(value) : value}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="h-1.5 w-full cursor-pointer appearance-none rounded-full bg-white/10 accent-[#c8102e]"
      />
    </label>
  )
}
