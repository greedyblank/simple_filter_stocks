# 📖 使用说明

## 🚀 快速启动

### 方法 1：使用脚本（推荐）

```bash
cd /Users/yuhaitong/Documents/CCWorkspace/daily_stock_analysis/daily_stock_analysis
./run_analysis.sh
```

**优点：**
- ✅ 自动设置代理
- ✅ 自动打开报告
- ✅ 无需记忆长命令

### 方法 2：手动运行

```bash
cd /Users/yuhaitong/Documents/CCWorkspace/daily_stock_analysis/daily_stock_analysis

HTTP_PROXY=http://127.0.0.1:7897 \
HTTPS_PROXY=http://127.0.0.1:7897 \
NO_PROXY="qyapi.weixin.qq.com,work.weixin.qq.com,open.feishu.cn,127.0.0.1,localhost" \
python3 main.py
```

## 📊 查看结果

### 1. 企业微信推送
分析完成后会自动推送到企业微信群 📱

### 2. 报告文件
```bash
# 打开报告目录
open reports/

# 查看最新个股分析
open reports/report_20260215.md

# 查看最新大盘复盘
open reports/market_review_20260215.md
```

### 3. 历史记录
```bash
# 查看数据库
sqlite3 data/stock_analysis.db

# 查看日志
tail -100 logs/stock_analysis_20260215.log
```

## ⚙️ 配置定时任务

编辑 `.env` 文件：
```bash
SCHEDULE_ENABLED=true
SCHEDULE_TIME=18:00
```

## 🔄 更新配置

```bash
# 编辑配置文件
vim .env

# 测试配置
python3 test_env.py

# 测试推送
python3 test_env.py --notify

# 测试 LLM
HTTP_PROXY=http://127.0.0.1:7897 \
HTTPS_PROXY=http://127.0.0.1:7897 \
python3 test_env.py --llm
```

## 📱 通知渠道

已配置：
- ✅ 企业微信：正常
- ⚠️ 飞书：已注释（Webhook Token 无效）

可配置：
- 邮件：EMAIL_SENDER, EMAIL_PASSWORD
- Telegram：TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
- PushPlus：PUSHPLUS_TOKEN
