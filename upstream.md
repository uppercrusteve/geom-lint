# 上游

## 来源

- repo: pritamux/gridlines
  took: 把参考线排在元素之前、以及「改歪了要能被证伪」的思路
  license: MIT

- repo: cathrynlavery/diagram-design
  took: 禁令写成能直接 grep 的字符串，而不是形容词
  license: MIT

## 许可

两条上游都是 MIT，允许搬代码。两个仓库都没逐行搬：规则表、评分、CLI 全为本项目自写，只在思路层对齐。

因此不附上游 LICENSE；若日后粘贴其脚本，需要在同目录补 `LICENSE.upstream` 并在 README 注明。

## 改了什么

上游靠肉眼比稿，或靠一句「别重叠」的说明。这里改成显式坐标 + 七条带编号的谓词：参考线先由 `guides.json` 固定，元素只能引用列名，规则 G101–G107 逐条判越界、压线、重叠、跨栏、节奏断裂。扣分与退出码也归本项目。
