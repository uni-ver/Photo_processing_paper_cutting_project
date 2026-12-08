# 剪纸工作台（骨架版）

照片 / 文字描述 → 剪纸图案 → 工作台（折叠·裁剪·展开·旋转·平移·挖洞）→ 3D 分层灯箱 + 循环动画 → 导出。

**当前是骨架版本**：总流程已经端到端跑通，但所有业务算法都是占位实现（界面上标"占位实现 / 待实现"）。
这样 4 个人可以并行认领模块，不会互相阻塞。

## 快速开始

```bash
# 1. 后端（Python 3.11+，已验证 3.13）
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
# 接口文档：http://127.0.0.1:8000/docs

# 2. 前端（Node 20+）
cd web
npm install
npm run dev
# 打开 http://127.0.0.1:5173
```

或直接运行 `bash scripts/dev.sh`（同时拉起前后端）。

## 验证

```bash
cd backend && python -m pytest tests -q     # 端到端冒烟测试（7 项）
cd web && npm run typecheck                  # 类型检查
cd web && npm run build                      # 生产构建
```

## 目录

```
backend/
  app/
    main.py            FastAPI 入口
    schemas.py         数据契约（与前端 types/project.ts 对应）
    config.py          画布尺寸、纸色、CORS
    core/
      mask.py          掩码编解码
      stage.py         阶段基类
      registry.py      阶段注册表 + 占位回退
      pipeline.py      无界面总流程（冒烟测试/批量跑案例用）
    stages/            10 个算法阶段（run 留空，stub 可跑通）
    routers/           HTTP 路由（只做解析→调用→返回）
  tests/test_smoke.py  端到端测试
web/
  src/
    types/project.ts   数据契约
    api/client.ts      后端调用唯一出口
    store/useProject.ts 全局状态 + 撤销/重做
    lib/               掩码编解码、文件与下载
    canvas/            画布渲染 + 工具注册表
    three/LightBox.tsx 3D 多层灯箱（原生 three.js）
    stages/            五个流程阶段面板
    components/        通用 UI
docs/
  前端方案选型.md
  数据契约与扩展指南.md
scripts/dev.sh
TODO.md                任务规划与分工
```

## 我要认领一个模块

见 [docs/数据契约与扩展指南.md](docs/数据契约与扩展指南.md) 第 4–6 节：

- **后端算法**：改 `backend/app/stages/*.py` 的 `run()`，填 `owner`，把 `implemented` 置 `True`。
- **前端工具**：在 `web/src/canvas/tools.ts` 追加一个工具对象。
- **3D 灯箱**：改 `web/src/three/LightBox.tsx`。

改完跑一遍 `pytest` + `npm run typecheck`。界面右上角的"后端阶段 x/10 已实现"会实时反映进度。

## 技术选型

前端：Vite 8 + React 19 + TypeScript + Tailwind CSS 4 + zustand + 原生 three.js（不用 R3F）。
理由与备选方案见 [docs/前端方案选型.md](docs/前端方案选型.md)。
