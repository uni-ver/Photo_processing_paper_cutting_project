export function StubBadge({ show = true, label = '占位实现' }: { show?: boolean; label?: string }) {
  if (!show) return null
  return (
    <span
      title="该功能只有占位实现，用于打通流程；正式算法待负责人补齐"
      className="inline-flex shrink-0 items-center rounded border border-amber-500/40 bg-amber-500/10 px-1.5 py-0.5 text-[10px] leading-none text-amber-300"
    >
      {label}
    </span>
  )
}
