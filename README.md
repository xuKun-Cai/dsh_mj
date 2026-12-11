# DSH 漫剧工作流控制台插件

一套 DeepSeek Harness (DSH) 插件 + 「小说 → 漫剧」工作流，可版本托管、跨电脑复用。

## 这个仓库里有什么

```
.
├── plugin/                  DSH 插件：会话内的「漫剧工作流控制台」标签页
│   ├── package.json         bundle 清单（稳定包名 @local/manju-workflow-console）
│   ├── cordis.patch.yml     注册 conversation.view 标签页
│   ├── client.js            开关 UI + localStorage 按会话持久化
│   ├── index.js             Host 入口（无操作）
│   ├── locale/              8 种语言
│   ├── icon.svg             原创图标
│   └── docs/DETAIL.md       插件详情页
└── novel-to-manju/           整套工作流源码
    ├── contracts/           9 个 JSON Schema（8 契约 + 策略）
    ├── policies/            全局 + 7 步骤策略模板
    ├── skills/              8 个独立 skill
    ├── projects/            黄金基线 + demo 项目
    └── docs/policy-guide.md 策略配置指南
```

## 安装插件（Windows / macOS 通用）

要求：DSH 桌面版。

1. 在本机 `git clone` 本仓库到任意目录。
2. 打开 DSH → **插件（Plugins）** → **添加插件（Add plugin）** → 选择本地目录 → 定位到本仓库的 `plugin/` 目录。
3. 在插件列表中启用 **漫剧工作流控制台**。
4. 重新打开会话，在会话标签栏出现 **漫剧工作流控制台** 标签页，即可看到全局策略与 7 个步骤的「使用 / 不使用」开关。

> 不依赖任何操作系统特定的路径、shell 命令或原生模块；插件是纯前端 JS + 本地存储，工作流脚本是纯 Python 标准库（视频合成可选 ffmpeg）。因此 Windows 与 macOS 都能用。

## 换电脑后如何恢复

1. 在新电脑安装 git 与 DSH，clone 本仓库。
2. 按上面的步骤把 `plugin/` 目录添加为本地插件并启用。
3. 需要工作流源码时，直接使用仓库里的 `novel-to-manju/` 目录；把它放到新电脑 DSH 工作区即可。

开关状态保存在浏览器 localStorage（按会话 id 隔离），不随仓库同步；换电脑后开关恢复为默认「使用」，可随时重新设置。

## 工作流用法

见 [novel-to-manju/README.md](novel-to-manju/README.md) 与 [novel-to-manju/docs/policy-guide.md](novel-to-manju/docs/policy-guide.md)。

## 许可

MIT，见 [LICENSE](LICENSE)。
