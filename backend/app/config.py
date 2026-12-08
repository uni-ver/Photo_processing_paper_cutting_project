"""全局配置。新增配置项请集中放这里，避免散落在各阶段。"""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]

# 掩码画布边长（PDF 建议 1024 或 1536）
CANVAS_SIZE = 1024

DEFAULT_PAPER_COLOR = "#c8102e"

# 允许的前端来源（Vite 默认端口）
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
]
