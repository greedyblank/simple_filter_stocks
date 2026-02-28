# 美股财务数据源推荐方案

> 更新日期：2026-02-28
> 用途：替代 yfinance，获取美股财务数据

---

## 一、推荐方案对比

### 方案总览

| 数据源 | 免费额度 | 推荐度 | 数据质量 | 易用性 | 适用场景 |
|--------|----------|--------|----------|--------|----------|
| **Financial Modeling Prep** | 250次/天 | ⭐⭐⭐⭐⭐ | 优秀 | 简单 | 个人分析、原型开发 |
| **Alpha Vantage** | 25次/天 | ⭐⭐⭐⭐ | 优秀 | 简单 | 日常分析、小规模使用 |
| **Polygon.io** | 5次/分钟 | ⭐⭐⭐⭐ | 优秀 | 简单 | 实时行情、回测 |
| **IEX Cloud** | 50万次/月 | ⭐⭐⭐ | 优秀 | 中等 | 高频交易、专业应用 |
| **Twelvedata** | 800次/天 | ⭐⭐⭐⭐ | 良好 | 简单 | 个人学习、日常分析 |

---

## 二、详细推荐

### 🏆 方案1：Financial Modeling Prep（强烈推荐）

**官网**：https://financialmodelingprep.com

#### 免费额度
| 项目 | 额度 |
|------|------|
| 每日请求次数 | 250 次 |
| 每分钟请求次数 | 5 次 |
| 数据历史 | 30+ 年 |
| 覆盖市场 | 90+ 交易所，70,000+ 股票 |
| **费用** | 完全免费（无需信用卡） |

#### 数据内容
- ✅ 财务报表（利润表、资产负债表、现金流量表）
- ✅ 财务指标（ROE、毛利率、净利率、资产负债率等）
- ✅ 公司信息（业务描述、行业、官网）
- ✅ 市场数据（历史价格、市值）
- ✅ 新闻资讯
- ✅ ETF、指数、外汇、加密货币

#### 如何获取 API Key

**步骤**：
1. 访问 https://financialmodelingprep.com
2. 点击右上角 **"Sign Up"** 注册账号
3. 使用邮箱注册（推荐 Gmail）
4. 验证邮箱后登录
5. 进入 **Dashboard** 查看你的 API Key

**截图位置**：
```
顶部菜单: Dashboard → API Key (红色密钥图标)
```

#### 代码示例

```python
import requests

API_KEY = "your_api_key_here"

def get_stock_profile(symbol: str) -> dict:
    """获取公司基本信息"""
    url = f"https://financialmodelingprep.com/api/v3/profile/{symbol}?apikey={API_KEY}"
    response = requests.get(url)
    return response.json()

def get_key_metrics(symbol: str) -> dict:
    """获取关键财务指标"""
    url = f"https://financialmodelingprep.com/api/v3/key-metrics/{symbol}?apikey={API_KEY}"
    response = requests.get(url)
    return response.json()

def get_financial_ratios(symbol: str) -> dict:
    """获取财务比率"""
    url = f"https://financialmodelingprep.com/api/v3/ratios/{symbol}?apikey={API_KEY}"
    response = requests.get(url)
    return response.json()

# 使用示例
profile = get_stock_profile("AAPL")
print(f"公司名称: {profile[0]['companyName']}")
print(f"行业: {profile[0]['industry']}")
print(f"市值: {profile[0]['mktCap']}")
```

#### 优点
- ✅ 免费额度充足（250次/天足够个人分析）
- ✅ 数据质量高，更新及时
- ✅ API 简单易用，文档完善
- ✅ 无需信用卡
- ✅ Python SDK 可用

#### 缺点
- ❌ 免费版无实时行情（仅有EOD数据）
- ❌ 速率限制严格（5次/分钟）

---

### 🥈 方案2：Alpha Vantage

**官网**：https://www.alphavantage.co

#### 免费额度
| 项目 | 额度 |
|------|------|
| 每日请求次数 | 25 次 |
| 每分钟请求次数 | 5 次 |
| 数据历史 | 20+ 年 |
| **费用** | 完全免费（无需信用卡） |

#### 如何获取 API Key

**步骤**：
1. 访问 https://www.alphavantage.co/support/#support
2. 填写表单：
   - Name: 你的名字
   - Email: 你的邮箱
   - Organization: "Individual" 或留空
   - Use Case: "Personal stock analysis"
3. 提交后会收到邮件，包含 API Key

**预计等待时间**：1-3个工作日

#### 代码示例

```python
import requests

API_KEY = "your_api_key_here"

def get_company_overview(symbol: str) -> dict:
    """获取公司概览（包含财务指标）"""
    url = f"https://www.alphavantage.co/query?function=OVERVIEW&symbol={symbol}&apikey={API_KEY}"
    response = requests.get(url)
    return response.json()

def get_income_statement(symbol: str) -> dict:
    """获取利润表"""
    url = f"https://www.alphavantage.co/query?function=INCOME_STATEMENT&symbol={symbol}&apikey={API_KEY}"
    response = requests.get(url)
    return response.json()

# 使用示例
data = get_company_overview("AAPL")
print(f"ROE: {data.get('ReturnOnEquityTTM')}")
print(f"毛利率: {data.get('GrossProfitTTM')}")
print(f"净利率: {data.get('ProfitMargin')}")
```

#### 优点
- ✅ 老牌服务商，稳定可靠
- ✅ 数据覆盖全面（美股、外汇、加密货币）
- ✅ 免费版无限制使用次数
- ✅ 文档完善，社区活跃

#### 缺点
- ❌ API Key 需要等待审核（1-3天）
- ❌ 每日限制较小（25次）
- ❌ API 格式较旧

---

### 🥉 方案3：Twelvedata

**官网**：https://twelvedata.com

#### 免费额度
| 项目 | 额度 |
|------|------|
| 每日请求次数 | 800 次 |
| 数据历史 | 20+ 年 |
| **费用** | 完全免费 |

#### 如何获取 API Key

**步骤**：
1. 访问 https://twelvedata.com
2. 点击 **"Sign Up"** 或 **"Get Started"**
3. 填写注册信息（邮箱、密码）
4. 验证邮箱后登录
5. 进入 **Settings** → **API Keys** 创建新 Key

#### 优点
- ✅ 免费额度大（800次/天）
- ✅ 数据质量好
- ✅ 响应速度快

#### 缺点
- ❌ 覆盖市场较少（主要是美股）
- ❌ 文档相对简略

---

### 🏢 方案4：Polygon.io

**官网**：https://polygon.io

#### 免费额度
| 项目 | 额度 |
|------|------|
| 每分钟请求次数 | 5 次 |
| 数据类型 | 实时行情、历史数据、财务数据 |
| **费用** | 免费层有一定限制 |

#### 如何获取 API Key

**步骤**：
1. 访问 https://polygon.io
2. 点击 **"Sign Up"** 注册账号
3. 创建免费账号后，进入 Dashboard
4. 在 **API Keys** 部分创建新 Key

#### 优点
- ✅ 实时行情数据
- ✅ WebSocket 支持
- ✅ 适合高频交易

#### 缺点
- ❌ 财务数据需要付费订阅
- ❌ 免费层限制较多

---

### 🔧 方案5：IEX Cloud

**官网**：https://iexcloud.io

#### 免费额度
| 项目 | 额度 |
|------|------|
| 每月请求次数 | 50 万次 |
| 数据历史 | 10 年 |
| **费用** | 免费试用，之后付费 |

#### 如何获取 API Key

**步骤**：
1. 访问 https://iexcloud.io
2. 点击 **"Sign Up"** 注册
3. 需要信用卡验证（但不会收费）
4. 创建 API Token

#### 优点
- ✅ 数据质量极高
- ✅ 实时行情延迟低
- ✅ 适合专业应用

#### 缺点
- ❌ 需要信用卡
- ❌ 免费额度用完后需要付费

---

## 三、快速对比总结

### 按使用场景推荐

| 场景 | 推荐方案 | 理由 |
|------|----------|------|
| **个人分析/学习** | Financial Modeling Prep | 免费额度大、数据全、无需信用卡 |
| **小规模自动化** | Twelvedata | 800次/天、响应快 |
| **高频交易** | IEX Cloud / Polygon | 实时数据、专业级服务 |
| **免费测试** | Alpha Vantage | 老牌稳定、易获取 |

### 按数据需求推荐

| 数据类型 | 推荐方案 |
|----------|----------|
| **财务报表（必需）** | Financial Modeling Prep, Alpha Vantage |
| **实时行情** | Polygon.io, IEX Cloud |
| **历史价格** | 所有方案都支持 |
| **公司基本面** | Financial Modeling Prep（最佳） |

---

## 四、集成建议

### 推荐方案：Financial Modeling Prep

#### 为什么选择 FMP？

1. ✅ **免费额度充足**：250次/天 = 每天可分析约 80 只股票（3次请求/只）
2. ✅ **数据完整**：包含所有巴菲特筛选需要的财务指标
3. ✅ **获取简单**：注册即得 API Key，无需审核
4. ✅ **无信用卡要求**：完全免费，无自动扣费风险
5. ✅ **文档完善**：提供 Python SDK 和详细文档

#### 集成步骤

**步骤 1**：获取 API Key
```
1. 访问 https://financialmodelingprep.com
2. 注册并验证邮箱
3. Dashboard → API Key 复制密钥
```

**步骤 2**：配置到项目
```bash
# 编辑 .env 文件
FMP_API_KEY=your_api_key_here
```

**步骤 3**：实现数据获取器
```python
# data_provider/fmp_fetcher.py

import requests
import logging
from typing import Optional, Dict, Any
from ..config import get_config

logger = logging.getLogger(__name__)

class FMPFetcher:
    """Financial Modeling Prep 数据获取器"""

    def __init__(self):
        config = get_config()
        self.api_key = config.fmp_api_key
        self.base_url = "https://financialmodelingprep.com/api/v3"

    def get_stock_profile(self, symbol: str) -> Optional[Dict]:
        """获取公司基本信息"""
        try:
            url = f"{self.base_url}/profile/{symbol}?apikey={self.api_key}"
            response = requests.get(url, timeout=10)
            response.raise_for_status()

            data = response.json()
            if data and len(data) > 0:
                return data[0]
            return None
        except Exception as e:
            logger.error(f"[FMP] 获取 {symbol} 公司信息失败: {e}")
            return None

    def get_key_metrics(self, symbol: str) -> Optional[Dict]:
        """获取关键财务指标（包含巴菲特筛选所需数据）"""
        try:
            url = f"{self.base_url}/key-metrics/{symbol}?apikey={self.api_key}"
            response = requests.get(url, timeout=10)
            response.raise_for_status()

            data = response.json()
            if data and len(data) > 0:
                metrics = data[0]
                # 转换为统一格式
                return {
                    'roe': metrics.get('roe', 0),
                    'gross_margin': metrics.get('grossProfitMargin', 0) * 100,
                    'net_margin': metrics.get('netProfitMargin', 0) * 100,
                    'debt_to_equity': metrics.get('debtToEquity', 0),
                    'pe_ratio': metrics.get('peRatio', 0),
                    'pb_ratio': metrics.get('pbRatio', 0),
                    # ... 更多字段
                }
            return None
        except Exception as e:
            logger.error(f"[FMP] 获取 {symbol} 财务指标失败: {e}")
            return None
```

---

## 五、常见问题

### Q1: 哪个方案最适合巴菲特筛选？

**A**: Financial Modeling Prep
- 包含所有必需财务指标（ROE、毛利率、净利率、资产负债率、现金流）
- 免费额度充足（250次/天）
- 无需信用卡，注册即用

### Q2: 免费额度用完了怎么办？

**A**:
- 使用多个数据源组合（FMP + Alpha Vantage）
- 或升级到付费计划（FMP Starter Plan 约 $12/月）
- 或使用本地缓存减少重复请求

### Q3: 如何测试 API Key 是否有效？

**A**: 使用官方示例测试
```python
import requests

API_KEY = "your_key"
url = f"https://financialmodelingprep.com/api/v3/profile/AAPL?apikey={API_KEY}"
response = requests.get(url)
print(response.json())
```

### Q4: 会影响现有代码吗？

**A**: 需要添加新的 Fetcher，但可以与 yfinance 共存：
- 优先使用 FMP
- FMP 失败时回退到 yfinance

---

## 六、快速开始指南

### 最快上手方案（5分钟）

```bash
# 1. 注册 FMP 并获取 API Key
# 访问: https://financialmodelingprep.com

# 2. 配置到项目
echo "FMP_API_KEY=your_api_key_here" >> .env

# 3. 测试
python3 -c "
from data_provider.fmp_fetcher import FMPFetcher
f = FMPFetcher()
print(f.get_stock_profile('AAPL'))
"
```

---

**Sources:**
- [Financial Modeling Prep 官网](https://financialmodelingprep.com)
- [Why yfinance Keeps Getting Blocked](https://medium.com/@trading.dude/why-yfinance-keeps-getting-blocked-and-what-to-use-instead-92d84bb2cc01)
- [10 Free APIs to Supercharge Your Financial Apps](https://dev.to/wassim/10-free-apis-to-supercharge-your-financial-apps-kf6)
- [2026 量化数据源选型](https://juejin.cn/post/7605537925149261876)
- [面向开发人员的10个最佳股票API](https://learnku.com/articles/89627)
