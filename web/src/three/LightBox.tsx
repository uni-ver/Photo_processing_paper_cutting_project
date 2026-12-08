/**
 * 3D 多层纸雕灯箱（原生 three.js，受控组件）。
 *
 * 复用方式：把已有的原生 Three.js 代码搬进这里即可，
 * 对外只暴露 props，不在渲染循环里读 React 状态。
 *
 * 已接通：图层掩码 → CanvasTexture → 多层平面；层间距/拉开/摆动；
 *         背光色温与亮度；鼠标拖拽旋转、滚轮缩放。
 * 待实现：宣纸纤维纹理、层间投影、真实透光衰减、边缘高光、木质相框材质。
 */

import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import type { Layer } from '../types/project'
import { loadImage, maskToImageData, type MaskBuffer } from '../lib/mask'

interface Props {
  layers: Layer[]
  /** 背光色温（K） */
  colorTemp: number
  /** 背光亮度 0~2 */
  brightness: number
  /** 层间距系数 */
  spacing: number
  /** 一键拉开 */
  exploded: boolean
  /** 摆动 */
  swing: boolean
}

function kelvinToRgb(kelvin: number): [number, number, number] {
  const t = kelvin / 100
  let r: number
  let g: number
  let b: number
  if (t <= 66) {
    r = 255
    g = 99.4708025861 * Math.log(t) - 161.1195681661
    b = t <= 19 ? 0 : 138.5177312231 * Math.log(t - 10) - 305.0447927307
  } else {
    r = 329.698727446 * Math.pow(t - 60, -0.1332047592)
    g = 288.1221695283 * Math.pow(t - 60, -0.0755148492)
    b = 255
  }
  const clamp = (v: number) => Math.min(255, Math.max(0, v)) / 255
  return [clamp(r), clamp(g), clamp(b)]
}

/** 掩码 data URL → 带透明通道的贴图。 */
async function maskTexture(dataUrl: string, color: string): Promise<THREE.CanvasTexture> {
  const img = await loadImage(dataUrl)
  const width = img.naturalWidth
  const height = img.naturalHeight
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new Error('无法创建 2D 上下文')
  ctx.drawImage(img, 0, 0)
  const src = ctx.getImageData(0, 0, width, height)
  const mask = new Uint8Array(width * height)
  for (let i = 0; i < mask.length; i++) mask[i] = src.data[i * 4] > 127 ? 255 : 0
  const buffer: MaskBuffer = { mask, width, height }
  ctx.putImageData(maskToImageData(buffer, color), 0, 0)

  const texture = new THREE.CanvasTexture(canvas)
  texture.colorSpace = THREE.SRGBColorSpace
  texture.needsUpdate = true
  return texture
}

export function LightBox({ layers, colorTemp, brightness, spacing, exploded, swing }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const [webglError, setWebglError] = useState<string | null>(null)

  const threeRef = useRef<{
    renderer: THREE.WebGLRenderer
    scene: THREE.Scene
    camera: THREE.PerspectiveCamera
    controls: OrbitControls
    stack: THREE.Group
    frame: THREE.Group
    back: THREE.Mesh
    planes: THREE.Mesh[]
  } | null>(null)

  const paramsRef = useRef({ swing, spacing, exploded })
  paramsRef.current = { swing, spacing, exploded }

  // ---- 初始化场景 ----
  useEffect(() => {
    const container = containerRef.current
    if (!container) return

    let renderer: THREE.WebGLRenderer
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true })
    } catch (err) {
      setWebglError('当前环境无法创建 WebGL 上下文')
      return
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    renderer.setSize(container.clientWidth, container.clientHeight)
    container.appendChild(renderer.domElement)

    const scene = new THREE.Scene()
    scene.background = new THREE.Color('#14110f')

    const camera = new THREE.PerspectiveCamera(
      35,
      container.clientWidth / Math.max(container.clientHeight, 1),
      0.1,
      100,
    )
    camera.position.set(0, 0, 3)

    const controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true
    controls.enablePan = false

    scene.add(new THREE.AmbientLight('#ffffff', 0.75))
    const key = new THREE.DirectionalLight('#fff2e0', 1.1)
    key.position.set(1.5, 2, 3)
    scene.add(key)

    const stack = new THREE.Group()
    scene.add(stack)

    // 背光板（TODO: 换成真实的光源衰减与光晕）
    const back = new THREE.Mesh(
      new THREE.PlaneGeometry(1.06, 1.06),
      new THREE.MeshBasicMaterial({ color: '#ffb46b' }),
    )
    scene.add(back)

    // 相框占位（TODO: 木质材质 + 倒角 + 厚度）
    const frame = new THREE.Group()
    scene.add(frame)

    threeRef.current = { renderer, scene, camera, controls, stack, frame, back, planes: [] }

    let raf = 0
    const start = performance.now()
    const tick = () => {
      const t = (performance.now() - start) / 1000
      const p = paramsRef.current
      if (p.swing) stack.rotation.y = Math.sin(t * 0.9) * 0.35
      else stack.rotation.y *= 0.9
      controls.update()
      renderer.render(scene, camera)
      raf = requestAnimationFrame(tick)
    }
    tick()

    const observer = new ResizeObserver(() => {
      const w = container.clientWidth
      const h = Math.max(container.clientHeight, 1)
      renderer.setSize(w, h)
      camera.aspect = w / h
      camera.updateProjectionMatrix()
    })
    observer.observe(container)

    return () => {
      cancelAnimationFrame(raf)
      observer.disconnect()
      controls.dispose()
      renderer.dispose()
      renderer.domElement.remove()
      threeRef.current = null
    }
  }, [])

  // ---- 图层 → 平面 ----
  useEffect(() => {
    const ctx = threeRef.current
    if (!ctx) return
    let cancelled = false

    for (const mesh of ctx.planes) {
      ctx.stack.remove(mesh)
      mesh.geometry.dispose()
      const mat = mesh.material as THREE.MeshStandardMaterial
      mat.map?.dispose()
      mat.dispose()
    }
    ctx.planes = []

    const build = async () => {
      const meshes: THREE.Mesh[] = []
      for (const layer of layers) {
        if (cancelled) return
        const texture = await maskTexture(layer.maskDataUrl, layer.paperColor)
        const img = texture.image as HTMLCanvasElement
        const aspect = img.height / img.width
        const material = new THREE.MeshStandardMaterial({
          map: texture,
          transparent: true,
          side: THREE.DoubleSide,
          // 用自发光近似"透光"，lightIntensity 来自图层数据
          emissive: new THREE.Color(layer.paperColor),
          emissiveMap: texture,
          emissiveIntensity: 0.35 * layer.lightIntensity,
          roughness: 0.9,
        })
        const mesh = new THREE.Mesh(new THREE.PlaneGeometry(1, aspect), material)
        mesh.userData = { zDepth: layer.zDepth, aspect }
        meshes.push(mesh)
      }
      if (cancelled) return
      for (const mesh of meshes) ctx.stack.add(mesh)
      ctx.planes = meshes
      layout()
    }

    const layout = () => {
      const p = paramsRef.current
      const gap = 0.06 * p.spacing * (p.exploded ? 2.6 : 1)
      const maxDepth = layers.reduce((m, l) => Math.max(m, l.zDepth), 0)
      for (const mesh of ctx.planes) {
        mesh.position.z = -(mesh.userData.zDepth as number) * gap
      }
      const depth = maxDepth * gap + 0.12
      ctx.back.position.z = -maxDepth * gap - 0.05
      ctx.back.scale.set(1, (ctx.planes[0]?.userData.aspect as number) ?? 1, 1)

      // 相框：四条边
      for (const child of [...ctx.frame.children]) {
        ctx.frame.remove(child)
        ;(child as THREE.Mesh).geometry.dispose()
      }
      const aspect = (ctx.planes[0]?.userData.aspect as number) ?? 1
      const bar = 0.05
      const wood = new THREE.MeshStandardMaterial({ color: '#5b3a25', roughness: 0.7 })
      const bars: [number, number, number, number, number, number][] = [
        [0, aspect / 2 + bar / 2, -depth / 2, 1 + bar * 2, bar, depth],
        [0, -aspect / 2 - bar / 2, -depth / 2, 1 + bar * 2, bar, depth],
        [-1 / 2 - bar / 2, 0, -depth / 2, bar, aspect, depth],
        [1 / 2 + bar / 2, 0, -depth / 2, bar, aspect, depth],
      ]
      for (const [x, y, z, w, h, d] of bars) {
        const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), wood)
        mesh.position.set(x, y, z)
        ctx.frame.add(mesh)
      }
    }

    build().catch((err) => console.error(err))
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [layers])

  // ---- 背光 ----
  useEffect(() => {
    const ctx = threeRef.current
    if (!ctx) return
    const [r, g, b] = kelvinToRgb(colorTemp)
    const mat = ctx.back.material as THREE.MeshBasicMaterial
    mat.color.setRGB(r * brightness, g * brightness, b * brightness)
  }, [colorTemp, brightness])

  // ---- 层间距 / 拉开 ----
  useEffect(() => {
    const ctx = threeRef.current
    if (!ctx) return
    const gap = 0.06 * spacing * (exploded ? 2.6 : 1)
    const maxDepth = layers.reduce((m, l) => Math.max(m, l.zDepth), 0)
    for (const mesh of ctx.planes) {
      mesh.position.z = -(mesh.userData.zDepth as number) * gap
    }
    ctx.back.position.z = -maxDepth * gap - 0.05
  }, [spacing, exploded, layers])

  if (webglError) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-[#a3968a]">
        {webglError}
      </div>
    )
  }

  return <div ref={containerRef} className="h-full w-full" />
}
