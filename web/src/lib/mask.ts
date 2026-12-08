/**
 * 掩码编解码与渲染。
 *
 * 约定：mask 是 Uint8Array，长度 = width * height，255 = 纸，0 = 镂空。
 * 与后端传输时统一用 PNG data URL。
 */

export interface MaskBuffer {
  mask: Uint8Array
  width: number
  height: number
}

export function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = () => reject(new Error('图片加载失败'))
    img.src = src
  })
}

/** data URL → 掩码缓冲。size 给定时会缩放到 size×size。 */
export async function maskFromDataUrl(dataUrl: string, size?: number): Promise<MaskBuffer> {
  const img = await loadImage(dataUrl)
  const width = size ?? img.naturalWidth
  const height = size ?? img.naturalHeight
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new Error('无法创建 2D 上下文')
  ctx.imageSmoothingEnabled = false
  ctx.drawImage(img, 0, 0, width, height)
  const { data } = ctx.getImageData(0, 0, width, height)
  const mask = new Uint8Array(width * height)
  for (let i = 0; i < mask.length; i++) mask[i] = data[i * 4] > 127 ? 255 : 0
  return { mask, width, height }
}

/** 掩码缓冲 → PNG data URL（灰度，255=纸）。 */
export function maskToDataUrl({ mask, width, height }: MaskBuffer): string {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new Error('无法创建 2D 上下文')
  const imageData = ctx.createImageData(width, height)
  for (let i = 0; i < mask.length; i++) {
    const v = mask[i]
    imageData.data[i * 4] = v
    imageData.data[i * 4 + 1] = v
    imageData.data[i * 4 + 2] = v
    imageData.data[i * 4 + 3] = 255
  }
  ctx.putImageData(imageData, 0, 0)
  return canvas.toDataURL('image/png')
}

/** 掩码 → 上色后的 RGBA（纸处不透明，镂空处透明），用于画布与 3D 贴图。 */
export function maskToImageData(
  { mask, width, height }: MaskBuffer,
  color: string,
  alpha = 255,
): ImageData {
  const imageData = new ImageData(width, height)
  const [r, g, b] = hexToRgb(color)
  for (let i = 0; i < mask.length; i++) {
    const on = mask[i] > 127
    imageData.data[i * 4] = r
    imageData.data[i * 4 + 1] = g
    imageData.data[i * 4 + 2] = b
    imageData.data[i * 4 + 3] = on ? alpha : 0
  }
  return imageData
}

export function hexToRgb(color: string): [number, number, number] {
  const c = color.replace('#', '')
  if (c.length !== 6) return [200, 16, 46]
  return [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16), parseInt(c.slice(4, 6), 16)]
}

/** 全镂空的空掩码。 */
export function emptyMask(size: number): MaskBuffer {
  return { mask: new Uint8Array(size * size), width: size, height: size }
}
