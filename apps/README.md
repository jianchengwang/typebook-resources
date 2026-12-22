# TypeBook 精选应用

四款应用都由可复制的 HTML 和平台提供的操作组成。选一个喜欢的例子，在应用库点击“复制到我的应用”，给副本取名，再请学习伙伴修改。副本会获得独立的存储空间。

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

## 修改与发布

每款应用的 `cover.svg` 随源码一同发布。封面使用 320 × 162 的画布，只包含本地矢量图形。

编辑对应目录的 `app.html.in`，用 `⟦English|简体中文|日本語⟧` 标记界面文案，`@lang@` 标记语言。调整 `featured.json` 的版本号和简介，再执行以下命令。

```sh
python3 tools/featured_apps.py --write
python3 tools/rebuild_skills.py --write
python3 tools/rebuild_skills.py --check
python3 tools/verify.py
python3 -m unittest discover -s tests
```

[应用目录](../catalogs/apps.json)逐语言记录源文件的相对路径、长度和 SHA-256。平台按固定提交读取并校验源文件。
