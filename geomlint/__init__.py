"""geom-lint：把「先画参考线、再挪元素」变成可回归的几何谓词。

上游 pritamux/gridlines 用视觉比对找歪掉的地方；这里把参考线落成
guides.json，把判定落成带 id 的规则，让生成式出图可以进 CI。
"""

__version__ = "0.1.0"
