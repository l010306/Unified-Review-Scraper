# UnifiedReviewScraper - 统一评论爬虫框架

A modular, unified web scraping framework designed to extract product reviews from multiple e-commerce platforms, including Taobao and Olive Young. It features high-level abstractions, automated login management, and advanced Shadow DOM penetration to ensure robust data collection and structured output.

---

## 🏗️ 项目架构

项目采用面向对象的设计模式，通过 `BaseScraper` 实现逻辑复用：

```text
scraper/
├── main.py                 # 统一入口 (CLI)
├── requirements.txt        # 依赖列表
├── core/                   # 核心支撑包
│   ├── config.py           # 统一配置中心 (选择器、等待时间、路径)
│   ├── base_scraper.py     # 抽象基类 (处理初始化、保存数据、日志)
│   └── utils.py            # 共享工具 (随机等待、数据清洗、文本转换)
├── scrapers/               # 站点特定实现
│   ├── taobao.py           # 淘宝/天猫爬虫 (基于 Playwright)
│   ├── oliveyoung.py       # Olive Young 爬虫 (基于 Selenium + JS 穿透)
│   └── taobao_login.py     # 淘宝扫码登录工具
├── data/                   # [自动生成] 数据输出目录 (CSV/JSON/Excel)
└── logs/                   # [自动生成] 详细运行日志目录
```

---

## 🚀 快速上手

### 1. 环境准备

确保您的 Python 环境版本 >= 3.7，并安装必要的库和浏览器引擎：

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装 Playwright 的 Chromium 浏览器引擎 (仅淘宝爬虫需要)
playwright install chromium
```

### 2. 初始化淘宝登录 (仅淘宝抓取前需要)

运行登录模块，使用手机淘宝 APP 扫描弹出的二维码：

```bash
python3 -m scrapers.taobao_login
```
*登录成功后，状态将持久化到 `auth.json`，后续运行爬虫无需再次扫码（直到状态失效）。*

### 3. 使用 `main.py` 运行爬虫

框架提供统一的 CLI 接口，支持通过参数灵活控制。

#### 示例 A: 抓取淘宝评价
```bash
# 抓取 50 条数据，启用无头模式 (不显示窗口)
python3 main.py taobao --url "https://detail.tmall.com/item.htm?id=..." --count 50 --headless
```

#### 示例 B: 抓取 Olive Young 评价
```bash
# 抓取 20 条低分评价，显示浏览器窗口便于观察
python3 main.py oliveyoung --count 20
```

---

## 🖥️ 交互式界面 (GUI Usage)

框架提供了一个现代化的 Web 仪表盘，支持双层标签页（Tab）沉浸式操作，极大程度降低了非技术人员的使用门槛。

### 启动方式
```bash
# 启动 Streamlit 仪表盘
streamlit run gui.py
```
启动后，系统会自动在您的默认浏览器中打开配置页面 (`http://localhost:8501`)。

### 核心功能模块

#### ▸ 1. 抓取任务控制台 (Tab 1)
- **智能节点识别**：切换“淘宝/Olive Young”时，系统将自动带入预设网址。
- **自动反爬规避**：当选择淘宝时，系统会默认关闭“无头模式”并提供警告，防止因静默运行被淘宝极严的滑块系统卡死。建议您在弹出的窗口中手动完成验证。
- **辅助登录工具**：侧边栏新增了 **"📱 淘宝扫码重新登录"** 按钮，无需打断当前流程即可在后台呼出登录窗口完成授权。
- **全景日志监控**：界面内嵌实时终端流（Log Streaming），让您直观掌握进度和网络状态。

#### ▸ 2. 本地数据管理 (Tab 2)
- **多文件查阅**：下拉选择并在线查阅所有已被抓取的商品历史数据 (`.csv`)。
- **在线即时编辑**：内置 `st.data_editor`，您可以双击单元格删改内容，甚至直接在表格底部新增行。
- **直接写入存档**：提供“保存修改到文件”按钮，让清洗数据变得像使用 Excel 一样简单。
- **一键清理**：支持通过 GUI “彻底删除该文件”（将同步清理关联的 `.json` 和 `.xlsx` 格式）。

---
**通用参数说明：**
- `--url`: 目标商品详情页 URL (默认使用 `core/config.py` 中的预设)。
- `--count`: 抓取数量 (默认：淘宝 100，Olive Young 20)。
- `--output`: 自定义文件名前缀后缀。
- `--headless`: 是否开启无头模式。

---

## 🔑 核心技术亮点

### 淘宝/天猫 Scraper (`scrapers/taobao.py`)
- **Stealth 增强**：集成 `playwright-stealth` 模拟真实人类指纹。
- **动态交互**：自动切换“用户评价”标签，自动进入“全量评价模式”。
- **遮挡处理**：内置针对 `J_MIDDLEWARE_FRAME_WIDGET` 等遮挡元素的强制点击(`force=True`)与 JS 脚本点击双重保障逻辑。
- **全方位字段**：提取用户名（脱敏）、日期、评分、初评文本、初评图片、追评文本、追评图片、SKU 规格。

### Olive Young Scraper (`scrapers/oliveyoung.py`)
- **Shadow DOM 穿透**：通过递归 JavaScript 注入，实现了对 Web Components 深度封装内容的完整提取，攻克了普通 Selenium 无法访问的难题。
- **韩文清洗系统**：内置智能正则，自动剔除韩文评论中的“[选项信息]”、“举报按钮”、“有帮助数字”等杂质。
- **智能去重**：支持长页滚动中的实时数据去重。

---

## ⚙️ 配置中心 (`core/config.py`)

所有关键参数均可在此集中修改，无需触动核心代码：

- **通用设置**：`HEADLESS` (模式)、`USER_AGENTS` (指纹池)、`LOG_LEVEL` (日志级别)。
- **淘宝设置**：`PAGE_LOAD_WAIT` (加载等待)、各种动态 `SELECTORS` (如网站样式更新，可在此直接修改类名)。
- **Olive Young 设置**：`MIN_REVIEW_LENGTH` (长度过滤)、`SORT_MODE` (排序偏好：默认为低分优先，辅助竞品分析)。

---

## 📊 输出数据

抓取完成后，系统默认会在 `data/` 下生成以下三个文件：
- `.csv`: 标准 UTF-8 编码，适合数据导入。
- `.json`: 原始结构化数据，适合技术对接。
- `.xlsx`: 精美 Excel 格式，适合人工查阅。

---

## 🔒 风险提示与声明

1. **频率控制**：框架内已预设随机等待时间(`core/utils.py`)，但在抓取极端大量数据时，请在 `config.py` 中适当调大 `SCROLL_WAIT`。
2. **合规使用**：本工具仅供学习研究与个人分析使用，请严格遵守目标网站的 `robots.txt` 与服务条款，不得用于商业目的。
3. **数据安全**：请妥善保管 `auth.json` 文件。
