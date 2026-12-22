# TypeBook Storybooks · 故事书

[打开故事书](https://app.typebook.fun/apps/storybooks) · [书架](src/views/StorybookShelf.vue) · [编辑器](src/components/StorybookEditor.vue) · [练习](src/components/StorybookPractice.vue)

从空白页写故事，或把学习伙伴生成的故事带进编辑器。逐页调整正文、译文、插画和人物，试读后排版、跟打或导出。没有配置模型时也能手写故事、上传插图和翻页阅读。

## Read the source

| Start here | What to look for |
| --- | --- |
| [Shelf](src/views/StorybookShelf.vue) and [workspace](src/components/StorybookWorkspace.vue) | Open a saved book, finish outstanding writes before switching and return to the last page. |
| [Editor](src/components/StorybookEditor.vue) and [story format](src/utils/storybook.ts) | Plan scenes, review model output and keep successful illustrations when retrying a batch. |
| [Translation](src/composables/useStoryTranslation.ts) | Review a proposed translation and discard a result if its source changed. |
| [Reading view](src/components/StorybookSpread.vue), [copying](src/components/StoryCopy.vue) and [practice](src/components/StorybookPractice.vue) | Reuse a page for listening, sentence practice or typing. |
| [Document storage](src/utils/storybookStorage.ts) and [app namespace](src/utils/records.ts) | Keep books, characters, art styles and the current reading position in this app's private workspace. |
| [Captions](src/utils/storybookCaptions.ts) and [video](src/utils/storybookVideo.ts) | Arrange narration, images and captions before local export. |

## How it runs

This is a reviewed first-party Vue application. TypeBook pins a release of the public resource repository, checks the manifest, package files and their combined digest, then compiles this source under `src/apps/storybooks`. The application host provides its layout, model requests, image picker, reading engine, storage and media services. `@/` resolves to the host's source root. No API keys or personal books belong here.

For a project you can copy and edit in the browser, start with [a web app template](../README.md). Web apps use approved `data-tb` controls and isolated rules. Importing a web page never installs Vue code, enables external scripts or gives it access to this workspace.
