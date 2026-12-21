# 《经纬卷宗》本地一键分发与流量复盘面板（Windows 安装与使用指南）

## 1. 安全红线（严禁提交到 Git）
根目录 `.gitignore` 已强制忽略以下本地运行资产：
- `publisher/.venv/`
- `publisher/cookies/`（各平台登录态 Cookie）
- `publisher/metrics.db`（本地 SQLite 复盘数据库）
- `publisher/publish_log.json`（本地预检与分发日志）
- `publisher/social-auto-upload/`（第三方上传器克隆目录）
- `publisher/*.mp4`、`publisher/*.csv`、`publisher/*.xlsx`

## 2. Windows 一键初始化（PowerShell）
```powershell
cd "D:\vscode\gemini project\shortvideo"

# 1) 创建独立虚拟环境并安装依赖
python -m venv publisher\.venv
.\publisher\.venv\Scripts\python.exe -m pip install --upgrade pip
.\publisher\.venv\Scripts\pip.exe install -r publisher\requirements.txt

# 2) 克隆 social-auto-upload 并安装其依赖
git clone https://github.com/dreammis/social-auto-upload.git publisher\social-auto-upload
.\publisher\.venv\Scripts\pip.exe install -r publisher\social-auto-upload\requirements.txt

# 3) 安装 Playwright Chromium 浏览器内核
.\publisher\.venv\Scripts\playwright.exe install chromium
```

## 3. 启动面板
```powershell
.\publisher\.venv\Scripts\streamlit.exe run publisher\app.py
```
启动后浏览器自动打开 `http://localhost:8501`。

## 4. Safe Mode 说明
- 面板左侧边栏 **默认开启 Safe Mode**；
- Safe Mode 下点击分发按钮只会做：文件存在性校验、标题与三行文案格式检查、Cookie 状态检查、本地日志落盘，**绝不会误发视频**；
- 确认所有 Cookie 已放置在 `publisher/cookies/`（`douyin_uploader.json`、`bilibili_uploader.json`、`tencent_uploader.json`、`xhs_uploader.json`）且成片/文案核对无误后，再手动关闭 Safe Mode 执行真实分发。

## 5. 流量复盘
- 切换到 **📊 流量复盘** Tab：
  - 支持直接手动快录各平台数据；
  - 支持直接拖拽上传创作者后台导出的 `.csv` / `.xlsx` 报表；
  - 也可用命令行测试 Playwright 抓取器：`.\publisher\.venv\Scripts\python.exe publisher\fetch_metrics_playwright.py --platform 抖音`（默认 `--dry-run` 安全模式）。
