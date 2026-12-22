# TypeBook 精选应用 · Featured apps

想看一个应用怎么做出来的，从下面选一个例子。点语言名可直接阅读完整 HTML。
在 TypeBook 里打开对应应用，可以操作控件、试错，再按自己的用途改写。

| 应用 | 适合从哪里开始 | 源码 |
| --- | --- | --- |
| [故事书](storybooks/README.md) | 从书架打开一本书，跟着编辑器看创作流程 | [官方应用包](storybooks/src/) |
| [七日小实验](seven-steps/) | 设一个目标，勾选七天，展开回顾 | [中文](seven-steps/zh-CN.html) · [English](seven-steps/en.html) · [日本語](seven-steps/ja.html) |
| [街角咖啡馆](cafe/) | 练习三轮点单，改写小票上的英文，还可选择润色或画饮品 | [中文](cafe/zh-CN.html) · [English](cafe/en.html) · [日本語](cafe/ja.html) |
| [三灯海湾](beacon-bay/) | 拨动开关，观察三盏灯和步数怎样变化 | [中文](beacon-bay/zh-CN.html) · [English](beacon-bay/en.html) · [日本語](beacon-bay/ja.html) |

## 试着改一处

**七日小实验**　找到 `data-bind="goal"`。输入框和回顾区使用同一个字段。
把提示改成“每天早餐后记一条观察”，保留字段名，再确认回顾里能看到输入的内容。
七个勾选框各有自己的字段，全部勾上时会出现一条新的提示。

**街角咖啡馆**　找到 `data-show="turn=1"`。把热巧克力换成一杯茶，
同步修改题意、选项、反馈、练习句和按钮里的 `data-text`。
先选错一次，再选对。展开回答，检查听到的和要跟打的英文是否一致。

**三灯海湾**　`101` 表示左右亮、中间灭。点“左灯＋中灯”会变成 `011`，
步数加一。此时存一个检查点，试一条新路线，再恢复。接着按“全部三盏”和
“中灯＋右灯”，检查三盏灯是否都亮了、步数是否为三。

## 从点单小票学会复用平台功能

打开[小票源码](cafe/zh-CN.html)，找到 `data-show="turn=4"`。试着把冰茶改成热牛奶。
即使没有配置模型，也可以直接修改示例句、跟打、回看前三轮回答。朗读需要可用的语音。

| 操作 | 读取 | 输出 |
| --- | --- | --- |
| 润色我的草稿 | `data-from="order"` 只取点单草稿 | 采用后写进 `data-result="reply"`，保留原草稿 |
| 听一听、跟打 | `data-from="reply"` 取当前英文句 | 使用刚改过的文字 |
| 画杯饮品 | `data-from="reply"` 只取当前英文句 | 采用后显示在 `<img data-bind="art">` 里，不需要外部图片地址 |

润色和插画均可跳过。点击后先检查要发送的内容。模型请求只组合按钮的 `data-text`、
一个换行和 `data-from` 指定的单个字段。看到结果后，再决定是否放到小票里。
应用控件放在同一个 `main data-tb="app"` 内，字段名只用顶层键。

## 运行与保存

三个 HTML 示例使用 TypeBook 的 `data-tb` 控件。直接打开源文件可以读到所有分支，
切换场景、朗读、跟打和恢复检查点由 TypeBook 提供。要保留使用进度，
请将应用添加到应用库。收藏页面源码与保存进度是两个独立操作。

故事书的入口是 `/apps/storybooks`。平台在构建时校验固定版本的官方包，
只编译这个指定包中的 Vue 和 TypeScript 源码。用户导入的 HTML 由页面控件处理，
不会被当作 Vue 或 JavaScript 源码编译执行。

## 维护与校验

1. 修改 [featured.json](featured.json) 中的顺序、描述或活动引用。故事书的名称也在这里。
2. 编辑对应语言的 HTML。`<title>` 同时决定目录和示例的标题。保持 UTF-8 无 BOM、
   LF 换行，文件以 `</html>` 结束。更改应用工坊的示例时更新技能包版本。
3. 在仓库根目录运行以下命令。构建器会把九份 HTML 原文写入
   [应用工坊](../skills/app-studio/skill.json) 对应的 `demo_i18n`，并更新
   [公开目录](../catalogs/apps.json) 和资源清单。生成的 HTML 字段无需手工编辑。

```sh
python3 tools/rebuild_skills.py --write
python3 tools/rebuild_skills.py --check
python3 tools/verify.py
python3 -m unittest discover -s tests -v
```

## Source guide

Each language link above opens a complete source document. Follow `data-bind`
in Seven small steps, `data-show` in Café conversations and `data-set` with
`data-add` in Beacon Bay. TypeBook supplies the page controls. Install an app
in the app library to retain its state across visits.

On the [café order slip](cafe/en.html), edit the sample and use the listen
and typing buttons. Both read the current `reply`. Optional model controls
read one field at a time. `ask` reads the `order` draft and offers a revised
`reply`. `image` reads that reply and offers an illustration for `art`.
The learner confirms each request before sending and chooses whether to
apply the result.

The [catalog](../catalogs/apps.json) lists each app by slug. A template points
to an App studio activity and has a source record for each language. Each
record includes the repository-relative path, byte length and SHA-256. The
template bytes are also embedded in the skill package for offline use.
Storybooks has a sorted list of source files. The platform verifies and
compiles this one pinned official package at build time. Imported HTML never
enters that build process.
