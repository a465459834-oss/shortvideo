"""《异常坐标》统一渲染引擎（引擎层，只写一次）。

三层架构：
  引擎层 engine/            逐帧截图/时间轴/字幕/合成/响度/探针/质检
  组件层 engine/components/ scene_kit.js 组件库 + registry.json 参数 schema
  数据层 data/episodes/*/episode.json  每集一份配置，换数据即新一集
"""
__version__ = "1.0.0"
