# FMP API 状态更新 - 2026年

> 更新日期：2026-03-02
> 状态：FMP 免费版 API 已停止对新用户开放

---

## 当前状态

FMP API 已在 **2025年8月31日** 后停止向免费用户和在该日期后注册的用户开放所有 API 端点。

### 错误信息

所有 API 请求都返回以下错误：

```json
{
  "Error Message": "Legacy Endpoint : Due to Legacy endpoints being no longer supported - This endpoint is only available for legacy users who have valid subscriptions prior August 31, 2025. Please visit our documentation page https://site.financialmodelingprep.com/developer/docs for our current APIs."
}
```

---

## 受影响的 API 端点

所有旧版 API 端点都已关闭：

| 端点 | 状态 | 说明 |
|------|------|------|
| `/api/v3/profile/{symbol}` | ❌ 关闭 | 公司概况 |
| `/api/v3/quote/{symbol}` | ❌ 关闭 | 实时报价 |
| `/api/v3/key-metrics/{symbol}` | ❌ 关闭 | 关键财务指标 |
| `/api/v3/ratios/{symbol}` | ❌ 关闭 | 财务比率 |
| `/api/company/profile/{symbol}` | ❌ 关闭 | 公司概况（旧版） |

**只有** 在 2025年8月31日**之前**有**付费订阅**的用户才能继续使用这些 API。

---

## 替代方案

### 方案1：使用代理 + yfinance（推荐，免费）

**优点**：
- 完全免费
- 数据来源广泛（Yahoo Finance）
- 支持全球市场

**缺点**：
- 需要代理服务器
- 有限流风险

**实施**：
项目已实现 yfinance 的限流控制（`data_provider/yfinance_fetcher.py`），只需配置代理即可使用。

```bash
# .env 配置
USE_PROXY=true
PROXY_HOST=127.0.0.1
PROXY_PORT=7897
```

---

### 方案2：Alpha Vantage（免费，额度小）

**免费额度**：25次/天

**如何获取 API Key**：
1. 访问 https://www.alphavantage.co/support/#api-key
2. 填写表单（姓名、邮箱、用途）
3. 等待 1-3 个工作日审核

**优点**：
- 完全免费
- 无需信用卡
- 数据质量高

**缺点**：
- 额度很小（25次/天）
- 需要等待审核

**适用场景**：测试、少量股票分析

---

### 方案3：Twelvedata（免费，额度中等）

**免费额度**：800次/天

**如何获取 API Key**：
1. 访问 https://twelvedata.com
2. 注册账号
3. 进入 Settings → API Keys 创建新 Key

**优点**：
- 免费额度较大（800次/天）
- 注册即得 API Key
- 响应速度快

**缺点**：
- 覆盖市场较少（主要是美股）
- 文档相对简略

**适用场景**：中等规模的美股分析

---

### 方案4：升级 FMP 付费订阅（不推荐）

**费用**：约 $12-15/月（Starter Plan）

**问题**：
- 需要信用卡
- 免费用户无法升级（需新注册）
- 性价比不高

**结论**：不推荐，除非已经在 2025年8月31日前有订阅

---

## 推荐方案总结

### 如果你有代理服务器

**推荐：yfinance + 代理**

1. 配置代理（ Clash Verge、V2Ray 等）
2. 更新 .env 配置
3. 运行分析

```bash
# 代理配置
USE_PROXY=true
PROXY_HOST=127.0.0.1
PROXY_PORT=7897

# 运行分析
python3 buffett_custom.py --file stocks.txt
```

---

### 如果你没有代理服务器

**推荐：Twelvedata**

1. 注册 Twelvedata 账号
2. 获取 API Key
3. 配置到项目

```bash
# .env 配置
TWELVEDATA_API_KEY=your_api_key_here

# 运行分析（需要实现 Twelvedata fetcher）
python3 buffett_custom.py --file stocks.txt
```

---

## 下一步行动

### 选项1：使用 yfinance + 代理（立即可用）

```bash
# 1. 确保代理运行在 127.0.0.1:7897
# 2. 测试代理是否工作
curl -x http://127.0.0.1:7897 https://finance.yahoo.com

# 3. 运行分析
cd simple_filter_stocks
python3 buffett_custom.py --file stocks.txt
```

### 选项2：注册 Twelvedata（1天内可用）

1. 访问 https://twelvedata.com 注册
2. 获取 API Key
3. 我可以帮你集成 Twelvedata 到项目

### 选项3：注册 Alpha Vantage（1-3天）

1. 访问 https://www.alphavantage.co/support/#api-key
2. 填写申请表
3. 等待审核后我可以帮你集成

---

## 项目状态

- ✅ yfinance 限流控制已实现
- ✅ 代理支持已实现
- ✅ 本地缓存已实现
- ⏳ Twelvedata 集成（待实现）
- ⏳ Alpha Vantage 集成（待实现）

---

**Sources:**
- [FMP Developer Documentation](https://site.financialmodelingprep.com/developer/docs)
- [Alpha Vantage API Key](https://www.alphavantage.co/support/#api-key)
- [Twelvedata](https://twelvedata.com)
- [2025年国内外免费股票数据API推荐与评测指南](https://www.joyyan.com/Articles/Content/154)
