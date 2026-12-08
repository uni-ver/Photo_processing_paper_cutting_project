import { useEffect, useState } from 'react'
import { api } from '../api/client'
import { Panel } from '../components/Panel'
import { Slider } from '../components/Slider'
import { StubBadge } from '../components/StubBadge'
import { LightBox } from '../three/LightBox'
import { useProject } from '../store/useProject'
import { DEFAULT_PAPER_COLOR } from '../types/project'

type Tab = '3d' | 'anim'

export function ShowcaseStage() {
  const { project, update, commit, setLayers, setBusy, setError, pushOp } = useProject()
  const [tab, setTab] = useState<Tab>('3d')

  // 3D 灯箱参数（对照参考效果图的五项）
  const [colorTemp, setColorTemp] = useState(3200)
  const [brightness, setBrightness] = useState(1)
  const [spacing, setSpacing] = useState(1.6)
  const [exploded, setExploded] = useState(false)
  const [swing, setSwing] = useState(false)
  const [nLayers, setNLayers] = useState(4)

  // 动画
  const [nFrames, setNFrames] = useState(project.animation.nFrames)
  const [fps, setFps] = useState(project.animation.fps)
  const [amplitude, setAmplitude] = useState(8)
  const [frames, setFrames] = useState<string[]>([])
  const [frameNote, setFrameNote] = useState('')
  const [frameStubbed, setFrameStubbed] = useState(false)
  const [cursor, setCursor] = useState(0)
  const [playing, setPlaying] = useState(false)

  const active =
    project.layers.find((l) => l.layerId === project.activeLayerId) ?? project.layers[0] ?? null

  useEffect(() => {
    if (!playing || frames.length === 0) return
    const timer = setInterval(() => setCursor((c) => (c + 1) % frames.length), 1000 / fps)
    return () => clearInterval(timer)
  }, [playing, frames.length, fps])

  const split = async () => {
    if (!active) return
    setError(null)
    setBusy('正在拆分图层…')
    try {
      commit()
      const res = await api.splitLayers(active.maskDataUrl, nLayers)
      setLayers(res.layers)
      pushOp({ tool: 'layers.split', label: `拆分为 ${nLayers} 层`, params: { nLayers }, stubbed: res.stubbed })
    } catch (err) {
      setError(String(err))
    } finally {
      setBusy(null)
    }
  }

  const generateFrames = async () => {
    if (!active) return
    setError(null)
    setBusy('正在生成循环帧…')
    try {
      const res = await api.animateFrames({
        maskDataUrl: active.maskDataUrl,
        pins: project.animation.pins,
        targets: project.animation.targets.map((t) => ({ ...t, amplitude })),
        nFrames,
        fps,
      })
      setFrames(res.frames)
      setFrameNote(res.note)
      setFrameStubbed(res.stubbed)
      setCursor(0)
      setPlaying(true)
      update((p) => {
        p.animation = { ...p.animation, nFrames, fps }
      })
      pushOp({ tool: 'animate.frames', label: `生成 ${nFrames} 帧循环动画`, params: { nFrames, fps }, stubbed: res.stubbed })
    } catch (err) {
      setError(String(err))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="grid h-full grid-cols-[1fr_320px] gap-4 p-4">
      <div className="flex flex-col gap-3">
        <div className="flex gap-2">
          <button
            onClick={() => setTab('3d')}
            className={`rounded px-3 py-1.5 text-xs ${
              tab === '3d' ? 'bg-[#c8102e] text-white' : 'bg-white/10 text-[#a3968a]'
            }`}
          >
            3D 纸雕灯箱
          </button>
          <button
            onClick={() => setTab('anim')}
            className={`rounded px-3 py-1.5 text-xs ${
              tab === 'anim' ? 'bg-[#c8102e] text-white' : 'bg-white/10 text-[#a3968a]'
            }`}
          >
            循环动画
          </button>
        </div>

        <div className="flex-1 overflow-hidden rounded-lg border border-white/10 bg-[#14110f]">
          {tab === '3d' ? (
            <LightBox
              layers={project.layers}
              colorTemp={colorTemp}
              brightness={brightness}
              spacing={spacing}
              exploded={exploded}
              swing={swing}
            />
          ) : (
            <div className="flex h-full items-center justify-center">
              {frames.length > 0 ? (
                <img
                  src={frames[cursor]}
                  alt={`第 ${cursor + 1} 帧`}
                  className="max-h-full max-w-full object-contain"
                  style={{ imageRendering: 'pixelated' }}
                />
              ) : (
                <span className="text-xs text-[#7a6f66]">尚未生成帧，点击右侧"生成循环帧"</span>
              )}
            </div>
          )}
        </div>

        {tab === 'anim' && frames.length > 0 && (
          <div className="flex items-center gap-3">
            <button
              onClick={() => setPlaying((p) => !p)}
              className="rounded bg-white/10 px-3 py-1.5 text-xs text-[#f2e9dc] hover:bg-white/15"
            >
              {playing ? '暂停' : '播放'}
            </button>
            <input
              type="range"
              min={0}
              max={frames.length - 1}
              value={cursor}
              onChange={(e) => {
                setPlaying(false)
                setCursor(Number(e.target.value))
              }}
              className="h-1.5 flex-1 appearance-none rounded-full bg-white/10 accent-[#c8102e]"
            />
            <span className="text-xs tabular-nums text-[#a3968a]">
              {cursor + 1}/{frames.length}
            </span>
            <StubBadge show={frameStubbed} />
          </div>
        )}
      </div>

      <div className="flex flex-col gap-3 overflow-auto">
        {tab === '3d' ? (
          <>
            <Panel title="光影控制">
              <div className="flex flex-col gap-3">
                <Slider
                  label="背光色温"
                  value={colorTemp}
                  min={2000}
                  max={8000}
                  step={50}
                  onChange={setColorTemp}
                  format={(v) => `${v} K`}
                />
                <Slider
                  label="背光亮度"
                  value={brightness}
                  min={0}
                  max={2}
                  step={0.05}
                  onChange={setBrightness}
                  format={(v) => `${Math.round(v * 100)}%`}
                />
                <Slider
                  label="层间距"
                  value={spacing}
                  min={0.2}
                  max={4}
                  step={0.1}
                  onChange={setSpacing}
                  format={(v) => v.toFixed(2)}
                />
                <div className="flex gap-2">
                  <button
                    onClick={() => setExploded((v) => !v)}
                    className={`flex-1 rounded px-3 py-1.5 text-xs ${
                      exploded ? 'bg-[#c8102e] text-white' : 'bg-white/10 text-[#f2e9dc]'
                    }`}
                  >
                    一键拉开
                  </button>
                  <button
                    onClick={() => setSwing((v) => !v)}
                    className={`flex-1 rounded px-3 py-1.5 text-xs ${
                      swing ? 'bg-[#c8102e] text-white' : 'bg-white/10 text-[#f2e9dc]'
                    }`}
                  >
                    摆动：{swing ? '开' : '关'}
                  </button>
                </div>
                <p className="text-[11px] text-[#7a6f66]">拖拽旋转 · 滚轮缩放</p>
              </div>
            </Panel>

            <Panel title="分层">
              <div className="flex flex-col gap-3">
                <Slider label="层数" value={nLayers} min={2} max={8} step={1} onChange={setNLayers} />
                <button
                  onClick={split}
                  className="rounded bg-white/10 px-3 py-1.5 text-xs text-[#f2e9dc] hover:bg-white/15"
                >
                  重新分层
                </button>
                <p className="text-[11px] text-[#7a6f66]">
                  待实现：宣纸纹理、层间投影、真实透光衰减、木质相框材质
                </p>
              </div>
            </Panel>
          </>
        ) : (
          <Panel title="循环动画" right={<StubBadge show={frameStubbed} />}>
            <div className="flex flex-col gap-3">
              <Slider label="帧数" value={nFrames} min={2} max={24} step={1} onChange={setNFrames} />
              <Slider label="帧率" value={fps} min={1} max={30} step={1} onChange={setFps} format={(v) => `${v} fps`} />
              <Slider label="摆动幅度" value={amplitude} min={0} max={40} step={1} onChange={setAmplitude} />
              <div className="rounded bg-white/5 p-2 text-[11px] leading-relaxed text-[#7a6f66]">
                图钉 {project.animation.pins.length} 个 · 摆动点 {project.animation.targets.length} 个
                <br />
                待实现：在画布上点击拾取图钉与摆动点
              </div>
              <button
                onClick={generateFrames}
                className="rounded bg-[#c8102e] px-3 py-1.5 text-xs text-white hover:bg-[#a50e26]"
              >
                生成循环帧
              </button>
              {frameNote && <p className="text-[11px] text-[#7a6f66]">{frameNote}</p>}
            </div>
          </Panel>
        )}

        <Panel title="图层">
          <ul className="flex flex-col gap-1.5 text-xs text-[#a3968a]">
            {project.layers.map((l) => (
              <li key={l.layerId} className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-2">
                  <span
                    className="inline-block h-3 w-3 rounded-sm border border-white/20"
                    style={{ backgroundColor: l.paperColor || DEFAULT_PAPER_COLOR }}
                  />
                  {l.name || l.layerId}
                </span>
                <span>z = {l.zDepth}</span>
              </li>
            ))}
            {project.layers.length === 0 && <li className="text-[#7a6f66]">暂无图层</li>}
          </ul>
        </Panel>
      </div>
    </div>
  )
}
