"""剪纸工作台后端。

导入 app 任意子模块时都会触发阶段注册（见下方 import），
因此 registry 在任何入口（HTTP 路由 / 无界面 pipeline）下都是完整的。
"""

from . import stages  # noqa: F401  导入即注册所有阶段
