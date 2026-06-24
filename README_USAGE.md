# 📖 使用说明

## 🚀 快速启动

### 自定义股票筛选（推荐）

```bash
# 命令行指定股票
python buffett_custom.py --stocks 600519,AAPL,000858

# 带名称
python buffett_custom.py --stocks 600519,AAPL --names "贵州茅台,Apple"

# 从文件读取（stocks.txt，每行"代码"或"代码,名称"）
python buffett_custom.py --file stocks.txt

# 交互式输入
python buffett_custom.py
```

### 全市场抽样 / 测试

```bash
python buffett_main.py    # A股 + 美股各抽 100 支
python buffett_test.py    # 各抽 10 支（快速验证）
```

### 配置代理（国内推荐）

终端命令默认不走系统代理，需显式指定（端口换成你本地代理的实际端口）：

```bash
HTTP_PROXY=http://127.0.0.1:7897 HTTPS_PROXY=http://127.0.0.1:7897 \
NO_PROXY="qyapi.weixin.qq.com,work.weixin.qq.com,open.feishu.cn,127.0.0.1,localhost" \
python buffett_custom.py --file stocks.txt
```

也可在 `.env` 中配置 `HTTP_PROXY` / `HTTPS_PROXY` / `YFINANCE_PROXY`，程序会自动读取。

## 🔧 `buffett_custom.py` 参数

| 参数 | 说明 |
|------|------|
| `--stocks` | 股票代码列表，逗号分隔 |
| `--names` | 股票名称列表，逗号分隔（可选，与 `--stocks` 对应） |
| `--file` | 从文件读取股票列表 |
| `--min-score` | 覆盖最低综合得分 |
| `--max-results` | 最多返回结果数 |
| `--no-notify` | 仅生成报告，不推送 |

## 📊 查看结果

- **推送**：分析完成后按 `.env` 配置推送到企业微信 / 飞书等
- **报告文件**：`buffett_filter_report*.txt`、`reports/` 目录
- **日志**：`buffett_filter*.log`

## ⚙️ 配置与环境检查

关键配置项见 [README.md](README.md#️-配置说明)。检查环境是否就绪：

```bash
python test_env.py            # 检查环境变量加载
python test_env.py --notify   # 测试推送通道
python test_env.py --llm      # 测试 AI（Gemini/OpenAI）连通性
```

## 📱 通知渠道

在 `.env` 中按需配置（可同时启用多个）：

- 企业微信：`WECHAT_WEBHOOK_URL`
- 飞书：`FEISHU_WEBHOOK_URL`
- Telegram：`TELEGRAM_BOT_TOKEN` + `TELEGRAM_CHAT_ID`
- 邮件：`EMAIL_SENDER` + `EMAIL_PASSWORD` + `EMAIL_RECEIVERS`
