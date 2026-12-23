# 故事书 · Storybooks

[中文](zh-CN.html) · [English](en.html) · [日本語](ja.html) · [多语言模板](app.html.in)

[下载中文工作区](../../workspaces/storybooks/zh-CN.typebook.zip)后，在 TypeBook 的工作区页面导入。打开应用编辑器，可修改 `data.json` 里的绘本、封面标题和初始页，或替换 `cover.png`。

《The Little Light》是一本能立即翻阅的四页绘本。每页的插画用内联 SVG 绘制。尝试翻到第三页，找出之前没有出现过的纸船，再点朗读或跟打。

点击“写新书”可以从空白页开始，也能给出故事点子、难度和页数，让文本模型一次写完整本。画面描述和全书画风都可以改。点本页的绘图按钮，确认发送内容后再生成插图。书架保存命名副本，当前工作稿能继续改写。

## 把自己的应用接到排版编辑器

1. 在当前状态里保留一个 `book` 对象，包含 `title`、`visualStyle` 和 `pages`。每页有英文 `text`，可以附上 `translationZh`、`illustrationPrompt` 和 `imageKey`。译文沿用平台的字段名，实际语言随学习者设置。
2. 让 `imageKey` 指向本应用的顶层插图字段，例如 `art1`。图片由平台管理，无需将图像编码或密钥交给模型。
3. 用 `data-tb="publish-book" data-from="book"` 请求创建独立排版副本，再用 `data-tb="books"` 返回这个应用的排版稿列表。用户确认后才能创建副本。进阶编辑器可以调整页面、管理配图和导出视频。
4. 应用和排版稿各自保存。示例书在网页中绘制的 SVG 属于界面，导入排版稿的是英文、译文、画面提示和已生成的插图。
