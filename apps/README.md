# TypeBook 精选应用

每个精选应用都是可以运行的工作区。可以在[应用库](https://app.typebook.fun/apps)直接打开，也可以下载下表里的 ZIP，在[工作区](https://app.typebook.fun/workspaces)点「导入工作区」。每位学习者拥有独立的副本和存档。

| 官方工作区 | 简体中文 | English | 日本語 |
| --- | --- | --- | --- |
| 故事书 | [下载](../workspaces/storybooks/zh-CN.typebook.zip) | [Download](../workspaces/storybooks/en.typebook.zip) | [ダウンロード](../workspaces/storybooks/ja.typebook.zip) |
| 英语侦探社 | [下载](../workspaces/casebook/zh-CN.typebook.zip) | [Download](../workspaces/casebook/en.typebook.zip) | [ダウンロード](../workspaces/casebook/ja.typebook.zip) |
| 英语出发站 | [下载](../workspaces/field-trip/zh-CN.typebook.zip) | [Download](../workspaces/field-trip/en.typebook.zip) | [ダウンロード](../workspaces/field-trip/ja.typebook.zip) |
| 英语随听台 | [下载](../workspaces/airwaves/zh-CN.typebook.zip) | [Download](../workspaces/airwaves/en.typebook.zip) | [ダウンロード](../workspaces/airwaves/ja.typebook.zip) |
| 码头英语一日游 | [下载](../workspaces/harbor-english/zh-CN.typebook.zip) | [Download](../workspaces/harbor-english/en.typebook.zip) | [ダウンロード](../workspaces/harbor-english/ja.typebook.zip) |

「码头英语一日游」串联听广播、买船票和给朋友回信三个课时。课程引用两个完整的应用和一篇短文。点工作区的启动按钮可直接练习听力。打开课程可以按顺序学习，或调整课时安排。

| 应用 | 第一次可以试试 | 完整源文件 |
| --- | --- | --- |
| [故事书](storybooks/README.md) | 读完灯塔旁的故事，改写结尾，给新结尾配图 | [中文](storybooks/zh-CN.html) · [English](storybooks/en.html) · [日本語](storybooks/ja.html) |
| 英语侦探社 | 比对三份证词和三条记录，找出 a quarter past six 对应的时间 | [中文](casebook/zh-CN.html) · [English](casebook/en.html) · [日本語](casebook/ja.html) |
| 英语出发站 | 买船票，解决自行车上船的问题，用自己的话问清出发时间 | [中文](field-trip/zh-CN.html) · [English](field-trip/en.html) · [日本語](field-trip/ja.html) |
| 英语随听台 | 收听码头晨间广播，按听到的顺序拼短语，单独重练错句 | [中文](airwaves/zh-CN.html) · [English](airwaves/en.html) · [日本語](airwaves/ja.html) |

## 从一个可用的例子开始

直接在 TypeBook 里试用示例，无需请求模型。普通浏览器可以查看静态源码，操作按钮依赖 TypeBook 的宿主环境。每个应用都可以按主题和难度生成一整组新内容。模型收到的指令和字段可在发送前查看。生成成功后，学习者确认才替换当前内容。需要保留旧内容时先保存一份。

- 用 `data-tb="ask"`、`data-fields` 和 `data-then` 指定生成动作。字段只包含本次需要的文本。模型只返回数据。隔离规则先检查 `TypeBook.result` 的结构和边界，通过后整体更新状态。
- 应用用 `data-tb="keep"` 保存一份命名作品，用 `data-tb="works"` 打开自己的列表。资料库里的普通网页只保留源文件。复制应用或引用源码时，个人填写的内容、图片和进度留在原应用。
- 朗读和跟打只用当前英文句子。听力和对话示例在答题之后给出发音或用法提示，练习过程不需要逐句调用模型。
- 视觉设计从实际任务出发。书页、案卷、船票和电台分别采用适合阅读、比对、对话和听辨的布局。设计思路参考 [Gemini Frontend Design](https://github.com/google-gemini/demolab/tree/5fea8df7114d443f147665f2c9917889361c1444/skills/gemini-frontend-design)，这里的图形和交互由 TypeBook 独立实现。

## 应用里的文件、数据和操作

- 每个应用使用一份 HTML 入口。宿主读取 `<main data-tb="app" data-state-file="data.json">`，检查初始 JSON 对象，再加载这个应用的本地进度。新建副本和重置后使用初始值。页面加载不会执行自定义规则。
- `data.json` 保存首个示例和控件初始值。其余练习放在 `examples.json`。隔离规则可以在用户操作后用 `TypeBook.files.json("examples.json")` 读取它。图片用 `<img data-asset="cover.png" alt="">`，规则也能用 `TypeBook.files.ref("cover.png")` 取得图片标识。只允许读取该应用已打包的文件。
- 在 `<script type="text/typebook">` 内，读取 `TypeBook.action` 区分操作，使用 `TypeBook.storage.load()` 和 `TypeBook.storage.save(next)` 读写当前应用的状态。命名作品、生成的图片、阅读进度和会话归用户所有。官方包只含公开原件、初始数据和文件。
- `data-tb` 按钮把朗读、跟打、保存作品和模型请求交给平台。目录中的 `hooks` 描述按钮和规则使用的功能，不授予权限。用户确认模型请求后，返回的数据才会交给指定的 `data-then` 操作。
- 工作区的 `entry` 指向资源清单内的应用标识。导入时会为应用分配新的本机 ID 和可用地址，课时、文件和入口跟随新副本。个人工作区也能从名称旁的菜单导出为同样的 ZIP。向官方目录提交时请使用公开源文件重新生成，勿提交个人存档。

## 修改与发布

每款应用的 `cover.svg` 是列表封面，`cover.png` 是在应用中使用的 320 × 162 像素图片。编辑 `data.json.in` 和可选的 `examples.json.in` 来替换示例。可以在 `workspaces/<slug>/course.json` 中编排应用、课时和阅读材料。

编辑对应目录的 `app.html.in`，用 `⟦English|简体中文|日本語⟧` 标记界面文案，`@lang@` 标记语言。调整 `apps/featured.json` 的版本号和简介，再执行以下命令。

```sh
python3 tools/featured_apps.py --write
python3 tools/rebuild_skills.py --write
python3 tools/rebuild_skills.py --check
python3 tools/verify.py
python3 -m unittest discover -s tests
```

[应用目录](../catalogs/apps.json)逐语言记录源文件的相对路径、长度和 SHA-256。[工作区目录](../catalogs/workspaces.json)记录可下载的三语包及其校验值。平台按固定提交校验源文件、目录和工作区包。
