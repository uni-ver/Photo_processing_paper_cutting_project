import { useState } from 'react'
import { api } from '../api/client'
import { Panel } from '../components/Panel'
import { StubBadge } from '../components/StubBadge'
import { downloadDataUrl, downloadText } from '../lib/image'
import { useProject } from '../store/useProject'
import { DEFAULT_PAPER_COLOR } from '../types/project'

export function ExportStage() {
  const { project, setBusy, setError, pushOp } = useProject()
  const [svg, setSvg] = useState('')
  const [png, setPng] = useState('')
  const [note, setNote] = useState('')
  const [stubbed, setStubbed] = useState(false)
  const [scale, setScale] = useState(2)

  const active =
    project.layers.find((l) => l.layerId === project.activeLayerId) ?? project.layers[0] ?? null
  const color = active?.paperColor ?? DEFAULT_PAPER_COLOR

  const exportSvg = async () => {
    if (!active) return
    setError(null)
    setBusy('正在导出 SVG…')
    try {
      const res = await api.exportSvg(active.maskDataUrl, project.canvas.pxPerMm, color)
      setSvg(res.svg)
      setNote(res.note)
      setStubbed(res.stubbed)
      downloadText(res.filename, res.svg, 'image/svg+xml')
      pushOp({ tool: 'export.svg', label: '导出 SVG', params: {}, stubbed: res.stubbed })
    } catch (err) {
      setError(String(err))
    } finally {
      setBusy(null)
    }
  }

  const exportPng = async () => {
    if (!active) return
    setError(null)
    setBusy('正在导出 PNG…')
    try {
      const res = await api.exportPng(active.maskDataUrl, color, scale)
      setPng(res.dataUrl)
      setNote(res.note)
      setStubbed(res.stubbed)
      downloadDataUrl(res.filename, res.dataUrl)
      pushOp({ tool: 'export.png', label: '导出 PNG', params: { scale }, stubbed: res.stubbed })
    } catch (err) {
      setError(String(err))
    } finally {
      setBusy(null)
    }
  }

  const exportProject = () => {
    downloadText(
      `${project.meta.name}.papercut.json`,
      JSON.stringify(project, null, 2),
      'application/json',
    )
    pushOp({ tool: 'export.project', label: '导出工程 JSON', params: {}, stubbed: false })
  }

  if (!active) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-[#a3968a]">
        没有可导出的图层
      </div>
    )
  }

  return (
    <div className="grid h-full grid-cols-[1fr_360px] gap-4 p-4">
      <div className="flex flex-col gap-3">
        <Panel title="导出预览" right={<StubBadge show={stubbed} />} className="flex-1">
          <div className="flex h-full items-center justify-center rounded bg-[#14110f]">
            {png ? (
              <img src={png} alt="PNG 预览" className="max-h-96 object-contain" />
            ) : svg ? (
              <pre className="max-h-96 w-full overflow-auto p-3 text-[11px] text-[#a3968a]">{svg}</pre>
            ) : (
              <span className="text-xs text-[#7a6f66]">选择右侧的导出格式</span>
            )}
          </div>
        </Panel>
        {note && <p className="text-[11px] text-[#7a6f66]">{note}</p>}
      </div>

      <div className="flex flex-col gap-3">
        <Panel title="导出格式">
          <div className="flex flex-col gap-2">
            <button
              onClick={exportSvg}
              className="rounded bg-[#c8102e] px-3 py-2 text-left text-xs text-white hover:bg-[#a50e26]"
            >
              SVG 矢量切割稿
              <span className="block text-[11px] opacity-80">
                物理尺寸 {project.canvas.width / project.canvas.pxPerMm} ×{' '}
                {project.canvas.height / project.canvas.pxPerMm} mm
              </span>
            </button>
            <button
              onClick={exportPng}
              className="rounded bg-white/10 px-3 py-2 text-left text-xs text-[#f2e9dc] hover:bg-white/15"
            >
              PNG 海报
              <span className="block text-[11px] text-[#a3968a]">当前 {scale}× 缩放</span>
            </button>
            <button
              onClick={exportProject}
              className="rounded bg-white/10 px-3 py-2 text-left text-xs text-[#f2e9dc] hover:bg-white/15"
            >
              工程 JSON
              <span className="block text-[11px] text-[#a3968a]">含图层、参数与操作日志</span>
            </button>
            <div className="rounded border border-dashed border-white/10 p-2 text-[11px] text-[#7a6f66]">
              待实现：GIF / WebM 循环动画导出、A4 排版 PDF、DXF、切割路径
            </div>
          </div>
        </Panel>

        <Panel title="参数">
          <label className="block text-xs text-[#a3968a]">
            PNG 缩放
            <select
              value={scale}
              onChange={(e) => setScale(Number(e.target.value))}
              className="mt-1 w-full rounded border border-white/10 bg-[#14110f] p-1.5 text-sm text-[#f2e9dc]"
            >
              <option value={1}>1×</option>
              <option value={2}>2×</option>
              <option value={4}>4×</option>
            </select>
          </label>
        </Panel>
      </div>
    </div>
  )
}
