# 展示页部署说明

> 目标：把 `website/` 目录部署为可访问的静态网站。
> 本文给出 GitHub Pages 与 Cloudflare Pages 两种方式，命令均可直接复制。
> 展示页为纯静态 HTML/CSS/JS，无 CDN、无外部字体，可离线打开。

---

## 0. 先本地预览

在 `algo_demo` 目录下启动本地静态服务器，浏览器访问提示的地址：

```bash
# 进入网站目录
cd website

# Python 自带静态服务器，默认端口 8000
python -m http.server 8000
```

然后浏览器打开 <http://localhost:8000/>。也可以直接双击 `website/index.html` 打开，功能相同（截图放大同样可用）。

预览检查清单：

- 手机宽度与桌面宽度下排版都正常；
- 四张截图可点击放大，Esc 或点关闭可退出；
- 页面无任何外链资源请求（离线可用）。

---

## 1. 方式一：GitHub Pages

### 1.1 前置条件

- 已有 GitHub 账号；
- 本机已安装 `git`；
- 建议把整个 `algo_demo` 仓库推送到 GitHub（展示页在 `website/` 子目录）。

### 1.2 推送到 GitHub

```bash
# 在 algo_demo 目录初始化并提交（若已是 git 仓库可跳过 init）
cd algo_demo
git add .
git commit -m "docs: 添加算法演示系统展示页"

# 关联远程仓库并推送（替换为你的仓库地址）
git remote add origin https://github.com/你的用户名/algo_demo.git
git branch -M main
git push -u origin main
```

### 1.3 用 GitHub Actions 发布 website/ 子目录

在仓库新建工作流文件 `.github/workflows/pages.yml`：

```yaml
name: Deploy website to GitHub Pages

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: true

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      - name: Setup Pages
        uses: actions/configure-pages@v5
      - name: Upload artifact
        uses: actions/upload-pages-artifact@v3
        with:
          path: website
      - name: Deploy to GitHub Pages
        id: deployment
        uses: actions/deploy-pages@v4
```

提交并推送后：

```bash
git add .github/workflows/pages.yml
git commit -m "ci: 添加 GitHub Pages 部署工作流"
git push
```

然后到仓库 **Settings → Pages**，把 **Source** 设为 **GitHub Actions**。之后每次 push 到 `main` 都会自动发布，访问地址形如 `https://你的用户名.github.io/algo_demo/`。

### 1.4 备选：不建工作流，直接用分支发布

若不想用 Actions，可把 `website/` 内容发布到 `gh-pages` 分支：

```bash
# 在 algo_demo 目录，把 website 内容推到 gh-pages 分支
git subtree push --prefix website origin gh-pages
```

再到 **Settings → Pages**，Source 选择 **Deploy from a branch**，分支选 `gh-pages`、目录选 `/ (root)`。

---

## 2. 方式二：Cloudflare Pages

### 2.1 前置条件

- 已有 Cloudflare 账号；
- 代码已推送到 GitHub / GitLab（推荐），或准备用命令行直传。

### 2.2 通过 Git 集成部署（推荐）

1. 登录 Cloudflare 控制台，进入 **Workers & Pages → Create → Pages → Connect to Git**。
2. 选择你的 `algo_demo` 仓库。
3. 构建设置填写：

   | 配置项 | 值 |
   |---|---|
   | Framework preset | None |
   | Build command | （留空） |
   | Build output directory | `website` |

4. 点击 **Save and Deploy**。发布后访问形如 `https://algo-demo.pages.dev/` 的地址。
5. 之后向仓库 push 即可自动重新部署。

### 2.3 通过 Wrangler 命令行直传

适合没有 Git 仓库或想手动发布的情况。先安装 Wrangler：

```bash
# 全局安装 Wrangler（Node.js 工具）
npm install -g wrangler

# 登录 Cloudflare（浏览器授权）
wrangler login
```

在 `algo_demo` 目录执行发布：

```bash
# 把 website/ 目录发布到 Cloudflare Pages（项目名可自定义）
wrangler pages deploy website --project-name algo-demo
```

首次执行会提示创建项目，按提示确认即可。完成后会输出访问地址，形如 `https://algo-demo.pages.dev/`。

---

## 3. 部署后自检

| 检查项 | 说明 |
|---|---|
| 首屏两个按钮 | `href` 占位符是否已替换为真实下载地址 |
| 截图放大 | 点击任意截图可放大，Esc 可关闭 |
| 离线可用 | 断网后刷新，页面样式与图片仍正常 |
| 移动端 | 用浏览器开发者工具切换到手机宽度检查排版 |
| 校验值 | SHA256 占位是否已填入本机构建产物的真实值 |

---

## 4. 需要替换的占位符

部署前请在 `website/index.html` 中替换以下占位内容：

| 占位 | 位置 | 替换为 |
|---|---|---|
| `data-placeholder="exe"` 的 `href="#"` | 首屏“下载 exe”按钮 | exe 的真实下载地址 |
| `data-placeholder="source"` 的 `href="#"` | 首屏“查看源码包”按钮 | 源码包的真实下载地址 |
| `data-placeholder="sha256"` | 下载区校验值 | 本机构建产物的 SHA256 |
| `data-placeholder="author"` | 页脚作者 | 你的姓名/学号 |
