/**
 * 工作台工具注册表。
 *
 * 新增工具 = 在 TOOLS 里追加一个对象，界面会自动出现按钮与参数面板。
 *
 * 当前状态：除 view.pan（视图平移，属画布基础设施）外，
 * 所有会改变作品内容的工具都是**占位实现**——事件已接通、参数已暴露、
 * 操作会记入日志，但真正的算法留给负责人实现。
 */

export interface ToolParam {
  key: string
  label: string
  type: 'number' | 'select'
  min?: number
  max?: number
  step?: number
  options?: { label: string; value: string }[]
  defaultValue: number | string
}

export interface ToolContext {
  /** 当前活动图层的掩码缓冲（255=纸）。工具直接原地修改它。 */
  mask: Uint8Array
  width: number
  height: number
  /** 指针在掩码坐标系中的位置（可能超出边界）。 */
  point: { x: number; y: number } | null
  params: Record<string, unknown>
  /** 记录一条操作日志。 */
  log: (label: string, params?: Record<string, unknown>) => void
  /** 把当前缓冲写回项目（会进入撤销栈）。 */
  commit: () => void
  redraw: () => void
}

export type ToolGroup = 'fold' | 'cut' | 'transform' | 'view'

export interface Tool {
  id: string
  label: string
  group: ToolGroup
  hint: string
  /** true = 占位实现，界面会显示"待实现"徽标。 */
  stubbed: boolean
  /** 给负责人的实现提示。 */
  todo?: string
  params?: ToolParam[]
  onPointerDown?: (ctx: ToolContext) => void
  onPointerMove?: (ctx: ToolContext) => void
  onPointerUp?: (ctx: ToolContext) => void
  /** 一次性动作（旋转/平移/展开等），由参数面板的"应用"按钮触发。 */
  onApply?: (ctx: ToolContext) => void
}

export const TOOL_GROUPS: { id: ToolGroup; label: string }[] = [
  { id: 'fold', label: '折叠与展开' },
  { id: 'cut', label: '裁剪与镂空' },
  { id: 'transform', label: '变换' },
  { id: 'view', label: '视图' },
]

const FOLD_OPTIONS = [
  { label: '2 折', value: '2' },
  { label: '4 折', value: '4' },
  { label: '8 折', value: '8' },
  { label: '16 折', value: '16' },
]

/** 占位工具的统一行为：手势结束或点击"应用"时，只写一条日志。 */
function stubHandlers(label: string) {
  return {
    onPointerUp: (ctx: ToolContext) =>
      ctx.log(`[待实现] ${label}`, { ...ctx.params, point: ctx.point }),
    onApply: (ctx: ToolContext) => ctx.log(`[待实现] ${label}`, ctx.params),
  }
}

export const TOOLS: Tool[] = [
  {
    id: 'fold.fold',
    label: '折叠',
    group: 'fold',
    hint: '把当前画布按 n 折收拢成一个扇区，之后只在扇区内裁剪',
    stubbed: true,
    todo: '确定折叠轴与扇区范围；折叠后只保留扇区掩码，展开时再合并',
    params: [{ key: 'n', label: '折叠数', type: 'select', options: FOLD_OPTIONS, defaultValue: '8' }],
    ...stubHandlers('折叠'),
  },
  {
    id: 'fold.unfold',
    label: '展开',
    group: 'fold',
    hint: '按 D_n 群把扇区旋转 + 镜像展开成完整团花',
    stubbed: true,
    todo: 'D_n 群矩阵变换实时复制拼接；展开后合并成整图并做一次孤岛检查',
    params: [{ key: 'n', label: '折叠数', type: 'select', options: FOLD_OPTIONS, defaultValue: '8' }],
    ...stubHandlers('展开'),
  },
  {
    id: 'cut.scissors',
    label: '裁剪',
    group: 'cut',
    hint: '沿手绘路径剪开，路径一侧的纸被剪掉',
    stubbed: true,
    todo: '闭合路径 → 判断内外 → 掩码置 0；注意保持主体连通',
    params: [
      {
        key: 'closed',
        label: '闭合路径',
        type: 'select',
        options: [
          { label: '是', value: 'true' },
          { label: '否', value: 'false' },
        ],
        defaultValue: 'true',
      },
    ],
    ...stubHandlers('裁剪'),
  },
  {
    id: 'cut.punch',
    label: '挖洞',
    group: 'cut',
    hint: '在纸面上打一个形状孔（圆 / 方 / 水滴 / 月牙）',
    stubbed: true,
    todo: '按形状模板在掩码上置 0；孔径不得小于最小镂空尺寸',
    params: [
      {
        key: 'shape',
        label: '形状',
        type: 'select',
        options: [
          { label: '圆', value: 'circle' },
          { label: '方', value: 'square' },
          { label: '水滴', value: 'drop' },
          { label: '月牙', value: 'crescent' },
        ],
        defaultValue: 'circle',
      },
      { key: 'size', label: '尺寸(px)', type: 'number', min: 4, max: 120, step: 1, defaultValue: 24 },
    ],
    ...stubHandlers('挖洞'),
  },
  {
    id: 'cut.brush',
    label: '补纸',
    group: 'cut',
    hint: '画笔把镂空补回纸面',
    stubbed: true,
    todo: '笔刷半径内掩码置 255；笔刷半径不得小于最小线宽',
    params: [{ key: 'radius', label: '半径(px)', type: 'number', min: 1, max: 60, step: 1, defaultValue: 8 }],
    ...stubHandlers('补纸'),
  },
  {
    id: 'cut.erase',
    label: '擦除',
    group: 'cut',
    hint: '橡皮把纸面擦成镂空',
    stubbed: true,
    todo: '笔刷半径内掩码置 0；擦除后需重新做连通性检查',
    params: [{ key: 'radius', label: '半径(px)', type: 'number', min: 1, max: 60, step: 1, defaultValue: 8 }],
    ...stubHandlers('擦除'),
  },
  {
    id: 'cut.bridge',
    label: '连接线',
    group: 'cut',
    hint: '在两处纸面之间手动拉一根连接桥',
    stubbed: true,
    todo: '两点之间画线并加粗到最小线宽；与自动补桥共用同一套桥数据结构',
    params: [{ key: 'width', label: '线宽(px)', type: 'number', min: 2, max: 40, step: 1, defaultValue: 8 }],
    ...stubHandlers('连接线'),
  },
  {
    id: 'cut.stamp',
    label: '纹样印章',
    group: 'cut',
    hint: '盖一个传统纹样（锯齿纹 / 月牙纹 / 圆点纹 / 云纹）',
    stubbed: true,
    todo: '参数化纹样模板 → 掩码置 0；后续可做沿轮廓自动排列',
    params: [
      {
        key: 'pattern',
        label: '纹样',
        type: 'select',
        options: [
          { label: '锯齿纹', value: 'sawtooth' },
          { label: '月牙纹', value: 'crescent' },
          { label: '圆点纹', value: 'dot' },
          { label: '云纹', value: 'cloud' },
        ],
        defaultValue: 'sawtooth',
      },
      { key: 'size', label: '尺寸(px)', type: 'number', min: 8, max: 200, step: 1, defaultValue: 48 },
      { key: 'density', label: '密度', type: 'number', min: 1, max: 10, step: 1, defaultValue: 3 },
    ],
    ...stubHandlers('纹样印章'),
  },
  {
    id: 'transform.rotate',
    label: '旋转',
    group: 'transform',
    hint: '绕画布中心旋转',
    stubbed: true,
    todo: '仿射变换 + 二值重采样（最近邻），注意保持掩码尺寸',
    params: [{ key: 'angle', label: '角度(°)', type: 'number', min: -180, max: 180, step: 1, defaultValue: 15 }],
    ...stubHandlers('旋转'),
  },
  {
    id: 'transform.translate',
    label: '平移',
    group: 'transform',
    hint: '整体平移画布内容',
    stubbed: true,
    todo: '平移后空白区域保持镂空；注意不要移出画布',
    params: [
      { key: 'dx', label: 'dx(px)', type: 'number', min: -512, max: 512, step: 1, defaultValue: 0 },
      { key: 'dy', label: 'dy(px)', type: 'number', min: -512, max: 512, step: 1, defaultValue: 0 },
    ],
    ...stubHandlers('平移'),
  },
  {
    id: 'view.pan',
    label: '平移视图',
    group: 'view',
    hint: '拖动查看画布（不改变作品内容）',
    stubbed: false,
  },
]

export function getTool(id: string): Tool | null {
  return TOOLS.find((t) => t.id === id) ?? null
}

export function defaultParamsOf(tool: Tool): Record<string, unknown> {
  const out: Record<string, unknown> = {}
  for (const p of tool.params ?? []) out[p.key] = p.defaultValue
  return out
}
