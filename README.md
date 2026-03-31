# wechat-browser-publisher

> 通过浏览器自动化，一键将 HTML 文章发布到微信公众号草稿箱。无需认证、无需 API 权限。

## 原理

使用 `agent-browser`（Playwright 内核）模拟人工操作：
1. 自动打开微信公众号后台
2. 等待微信扫码登录（自动检测登录状态）
3. 跳转到图文编辑页
4. 填入标题
5. 注入 HTML 内容到富文本编辑器
6. 点击保存 → 文章进入草稿箱

## 前置条件

```bash
# 安装 agent-browser（基于 Playwright）
npm install -g agent-browser
agent-browser install   # 下载 Chrome 浏览器（约 150MB）
```

- 无需公众号认证
- 无需 IP 白名单
- 无需 App ID / App Secret

## 使用方法

```bash
cd scripts

# 基本用法（自动提取 HTML 中的 <h1> 作为标题）
python publish.py "D:\path\to\article.html"

# 指定标题
python publish.py "D:\path\to\article.html" "自定义标题"
```

## 工作流程

```
运行脚本
  → 自动打开 mp.weixin.qq.com
  → 等待扫码登录（用手机微信扫二维码）
  → 自动进入图文编辑页
  → 自动填标题 + 粘贴 HTML 内容
  → 自动点击「保存」→ 文章进入草稿箱
```

登录一次后，后续运行会复用 Cookie，无需重复扫码。

## 输入 HTML 规范

- 包含 `<h1>` 作为文章标题
- 样式使用内联 `style="..."`，不依赖外部 CSS
- 不含 `<script>` 标签
- 图片建议为网络 URL（本地图片需在编辑器中手动替换）

## 目录结构

```
wechat-browser-publisher/
├── SKILL.md           # WorkBuddy Skill 说明文档
├── README.md          # 本文件
└── scripts/
    └── publish.py     # 发布脚本（Python）
```

## 系统要求

- Windows（PowerShell / cmd）
- Python 3.8+
- Node.js 18+（用于 agent-browser）
