<div align="center">

# 📊 Simple Filter Stocks

### 基于巴菲特选股法的 A股 / 美股股票筛选工具

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
![A股](https://img.shields.io/badge/市场-A股-red.svg)
![美股](https://img.shields.io/badge/市场-美股-blue.svg)

> 用巴菲特的五条硬性财务标准，从全市场自动筛出真正优质的公司，并可推送到企业微信 / 飞书。

[功能特性](#-功能特性) · [筛选标准](#-筛选标准) · [快速开始](#-快速开始) · [配置说明](#️-配置说明)

</div>

## 📌 项目简介

`simple_filter_stocks` 是一个**价值投资筛选器**：从 A股和美股市场抽样一批股票，用巴菲特式的五条硬性财务标准（盈利能力、财务稳健、现金流质量）逐只打分，筛出符合条件的标的，再借助 AI（Gemini / OpenAI）补全舆情、风险、买点等分析，生成报告并推送。

> 🙏 **致谢**：本项目基于开源项目 [ZhuLinsen/daily_stock_analysis](https://github.com/ZhuLinsen/daily_stock_analysis) 改编，复用了其 AI 分析、多渠道推送等能力，并在此基础上聚焦于「巴菲特选股法筛选」这一核心场景。

## ✨ 功能特性

| 能力 | 说明 |
|------|------|
| 🎯 巴菲特筛选 | 五条硬性财务标准自动打分，过滤劣质标的 |
| 🌏 双市场 | A股（AkShare）+ 美股（yfinance / FMP） |
| 🤖 AI 增强 | Gemini / OpenAI 补全舆情、风险、利好、买点 |
| 📊 历史财务 | 连续 5 年 ROE、毛利率、现金流、负债结构 |
| 📱 多渠道推送 | 企业微信、飞书、Telegram、邮件等 |
| 🔧 灵活入口 | 全市场抽样 / 自定义股票池 / 测试模式 |

## 📊 筛选标准

只有**同时满足**以下五条硬性标准的股票才会入选（阈值均可在 `.env` 调整）：

| # | 标准 | 默认阈值 | 环境变量 |
|---|------|---------|---------|
| 1 | 综合得分 | ≥ 75 | `BUFFETT_MIN_SCORE` |
| 2 | 连续 5 年 ROE | ≥ 15% | `BUFFETT_MIN_ROE_5Y` |
| 3 | 资产负债率 | ≤ 40% | `BUFFETT_MAX_DEBT_TO_EQUITY` |
| 4 | 有息负债 / EBITDA | ≤ 3.0 | `BUFFETT_MAX_INTEREST_DEBT_TO_EBITDA` |
| 5 | 经营现金流 / 净利润 | ≥ 1.0 | `BUFFETT_MIN_OCF_TO_NET_INCOME` |

## 🚀 快速开始

### 1. 环境准备

```bash
git clone https://github.com/greedyblank/simple_filter_stocks.git
cd simple_filter_stocks
pip install -r requirements.txt
```

### 2. 配置环境变量

在项目根目录创建 `.env` 文件，填入下方 [配置说明](#️-配置说明) 中的关键项（AI Key、推送 Webhook 等）。

### 3. 运行筛选

三种入口，按需选择：

```bash
# ① 自定义股票池（最常用）
python buffett_custom.py --stocks 600519,AAPL,000858
python buffett_custom.py --stocks 600519,AAPL --names "贵州茅台,Apple"
python buffett_custom.py --file stocks.txt     # 从文件读取（每行"代码"或"代码,名称"）
python buffett_custom.py                        # 交互式输入

# ② 全市场抽样（正式）—— A股、美股各随机抽 100 支
python buffett_main.py

# ③ 测试模式 —— 各抽 10 支，快速验证
python buffett_test.py
```

筛选结果写入报告文件，并按配置推送到通知渠道。

## 🛠 技术栈与数据源

| 类型 | 支持 |
|------|------|
| 语言 | Python 3.10+ |
| A股数据 | AkShare（含历史 ROE）、Tushare |
| 美股数据 | yfinance、FMP（Financial Modeling Prep） |
| AI 模型 | Gemini（默认）、OpenAI 兼容 API |
| 推送 | 企业微信、飞书、Telegram、邮件、PushPlus 等 |

## ⚙️ 配置说明

在项目根目录 `.env` 中配置（均从环境变量读取，详见 `src/config.py`）：

```ini
# —— 巴菲特筛选 ——
BUFFETT_FILTER_ENABLED=true            # 启用筛选
BUFFETT_SAMPLE_SIZE=100                # 每个市场抽样数量（buffett_main 用）
BUFFETT_MIN_SCORE=75.0
BUFFETT_MIN_ROE_5Y=15.0
BUFFETT_MAX_DEBT_TO_EQUITY=40.0
BUFFETT_MAX_INTEREST_DEBT_TO_EBITDA=3.0
BUFFETT_MIN_OCF_TO_NET_INCOME=1.0

# —— AI 分析（至少配一个）——
GEMINI_API_KEY=your_gemini_key
# OPENAI_API_KEY=...
# OPENAI_BASE_URL=https://api.openai.com/v1

# —— 数据源（可选）——
TUSHARE_TOKEN=your_tushare_token       # A股增强数据
FMP_API_KEY=your_fmp_key               # 美股增强数据

# —— 推送（按需）——
WECHAT_WEBHOOK_URL=...
FEISHU_WEBHOOK_URL=...

# —— 代理（国内访问美股/AI 接口建议配置）——
HTTP_PROXY=http://127.0.0.1:7897
HTTPS_PROXY=http://127.0.0.1:7897
```

> 美股数据（yfinance）对频率敏感，已内置请求间隔、批次等待、本地缓存与指数退避；如遇限流，配置代理或等待 IP 解封后重试。

## 📁 项目结构

```
├── buffett_main.py        # 全市场抽样筛选入口
├── buffett_test.py        # 测试模式入口（各 10 支）
├── buffett_custom.py      # 自定义股票池入口
├── src/
│   ├── config.py                   # 配置管理（环境变量加载）
│   ├── buffett_analyzer.py         # 巴菲特评分 / 评级
│   └── services/buffett_service.py # 筛选流程编排
├── data_provider/         # 数据源封装（AkShare / yfinance / FMP）
├── stocks.txt             # 自定义股票池示例
└── docs/                  # 文档
```

## 📄 License

[MIT](LICENSE) · 本项目基于 [ZhuLinsen/daily_stock_analysis](https://github.com/ZhuLinsen/daily_stock_analysis) 改编，保留其版权声明。

<div align="center">

⭐ 如果对你有帮助，欢迎 Star

</div>
