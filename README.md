# geom-lint

把「版面歪了」变成一组能进 CI 的几何谓词。给一张带显式坐标的 HTML/SVG，它按事先固定的参考线逐条判：边缘有没有落在列上、文字有没有离基线、间距是不是节奏的整数倍、块有没有压进 gutter、有没有不明重叠、有没有出画布。每条都指到元素、报出像素差，最后给分和退出码。

## 做什么

生成式出图最常见的返工是「看着歪」——元素差几像素、基线飘、卡片间距不齐。人眼能看出来，但没有判据，改完还是歪，而且下次重生成再歪一遍。

这个工具把 `pritamux/gridlines` 的「先画参考线，再找歪掉的东西，再挪」的顺序固化成三段：

1. `guides.json` 先声明画布、列、行、基线、节奏单位。参考线必须在看元素之前定好，否则规则会跟着元素走。
2. 元素用 `data-box="x,y,w,h"`（或 SVG 的 `x/y/width/height`）给出自己的盒子。不跑 CSS 布局引擎——生成器本来就知道自己的坐标，让检查器去猜盒模型只会把不确定性搬进判据。
3. 规则逐条判，输出 `规则id + 元素 + 差多少像素`，按 `error/warn` 扣分。

规则：

| id | 级别 | 判什么 |
|---|---|---|
| G101 | error | `data-snap="col"` 的元素，左/中/右边缘都不在列上（超过 tolerance） |
| G102 | error | `data-snap="row"` 的元素，上/下边缘不在行上 |
| G103 | error | `data-role="text\|caption"` 的文字底边离基线超过 tolerance |
| G104 | warn | 同一 `data-flow` 组内相邻块间距不是 `unit` 的整数倍 |
| G105 | warn | 任意元素边缘不落在任何列上（整幅铺满的除外） |
| G106 | error | 两个盒子重叠且没有 `data-overlap="allow"` 或同 `data-group` |
| G107 | error | 盒子出画布 |

跳过噪声是设计的一部分：没标 `data-snap` 的元素不会被 G101/G102 抓，容器不会被 G106 抓。误报多，人就会关掉工具。

## 怎么跑

只依赖 Python 3.8+ 标准库。

```bash
# 从栅格参数推一份 guides.json
python -m geomlint --print-guides --width 1280 --height 800 --cols 12 --margin 40 --gutter 24 > guides.json

# 检查
python -m geomlint page.html -g guides.json

# 机器可读 + 不因错误失败（只出报告）
python -m geomlint page.html -g guides.json --json --fail-on never

# 只跑某几条规则
python -m geomlint page.html -g guides.json --rules escape,overlap
```

`-` 从 stdin 读。退出码：`0` 无问题（或 `--fail-on never`），`1` 触到门限，`2` 输入/参考线坏了。

分数是 `100 - 12×error - 5×warn`（下限 0），A≥90 B≥75 C≥60 D≥40。分数看趋势，门限管拦截，别拿分数当验收。

测试：

```bash
python -m unittest discover -s . -t .
```

## 上游

来源是 `pritamux/gridlines`（MIT）：它的 skill 让 agent 在界面上画参考线、找出没对齐的项、逐条挪正。这里借鉴的是**顺序**——参考线先于元素、先判定再修改。仓库地址与逐条对照见 `upstream.md`。

未借鉴它的具体脚本，代码全部重写。

## 许可

本项目 MIT，见 `LICENSE`。上游 `pritamux/gridlines` 也是 MIT，借鉴思路无需额外条件；没有搬运上游代码，因此没有附带上游 LICENSE。

## 原创

上游只做到「让 agent 看着截图去比对」，判据活在提示词和视觉里；这里把参考线落成 `guides.json`、把「歪」落成七条带 id 的像素谓词和退出码，同一份产出可以重复跑、可以进 CI、可以作为回归门禁——上游给的是手法，我们给的是判据。
