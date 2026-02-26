#!/bin/bash

# 股票分析启动脚本
# 使用方法: ./run_analysis.sh

echo "🚀 启动股票分析系统..."
echo ""

# 设置代理环境变量
export HTTP_PROXY=http://127.0.0.1:7897
export HTTPS_PROXY=http://127.0.0.1:7897
export NO_PROXY="qyapi.weixin.qq.com,work.weixin.qq.com,open.feishu.cn,127.0.0.1,localhost"

# 进入项目目录
cd "$(dirname "$0")"

# 运行分析
echo "⏰ 开始分析..."
python3 main.py

# 分析完成后打开报告
echo ""
echo "📊 分析完成！打开报告..."
open reports/

echo "✅ 完成！"
