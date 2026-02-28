# Yfinance API 限流分析报告

> 分析日期：2026-02-27
> 问题：批量分析美股时遇到 "Too Many Requests" 限流

---

## 一、限流原因分析

### 1.1 根本原因

| 原因 | 说明 |
|------|------|
| **Yahoo Finance 官方限制** | Yahoo Finance 没有公开 API，yfinance 是爬虫库，存在访问频率限制 |
| **IP 地址限制** | 同一 IP 短时间内发送过多请求会被暂时封禁 |
| **User-Agent 识别** | Yahoo 可能识别并限制自动化请求 |
| **地域限制** | 某些地区（如中国大陆）访问 Yahoo Finance 会被额外限制 |

### 1.2 当前代码问题

从 `yfinance_fetcher.py` 分析发现：

```python
# 当前实现（第 437-515 行）
def get_financial_metrics(self, stock_code: str) -> Optional[Dict[str, Any]]:
    max_retries = 3
    retry_delay = 5  # 秒

    for attempt in range(1, max_retries + 1):
        # 直接请求，无延迟
        ticker = yf.Ticker(stock_code)
        info = ticker.info  # ← 这里触发 API 调用
```

**问题点**：

1. **无请求间隔**：连续请求 13 只美股 = 26 次 API 调用（每只股票 2 次：info + metrics）
2. **重试延迟不足**：`retry_delay = 5` 秒太短
3. **无速率限制器**：没有全局请求频率控制
4. **无缓存机制**：重复请求同一只股票时没有缓存

---

## 二、限流条件

### 2.1 Yahoo Finance 限流规则（非官方）

| 场景 | 阈值 | 后果 |
|------|------|------|
| 短时间连续请求 | ~10-20 次 | 临时限流（1-5分钟） |
| 每小时请求量 | ~100-200 次 | IP 临时封禁（15-60分钟） |
| 每日请求量 | ~1000-2000 次 | IP 长期封禁 |
| 可疑 User-Agent | 识别后立即封禁 | 永久封禁 |

### 2.2 错误类型

| 错误信息 | 含义 | 解决方案 |
|----------|------|----------|
| `Too Many Requests. Rate limited` | HTTP 429，触限流 | 等待 + 降低频率 |
| `Operation timed out` | 请求超时（30秒） | 检查网络/使用代理 |
| `RemoteDisconnected` | 连接被服务器断开 | 使用代理/VPN |

---

## 三、改进策略

### 3.1 短期改进（立即可实施）

#### 策略 1：增加请求延迟

```python
import time

class YfinanceFetcher(BaseFetcher):
    def __init__(self):
        self.last_request_time = 0
        self.min_request_interval = 3.0  # 每次请求最少间隔 3 秒

    def _wait_for_rate_limit(self):
        """确保请求间隔满足最小要求"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_request_interval:
            wait_time = self.min_request_interval - elapsed
            logger.debug(f"[限流控制] 等待 {wait_time:.1f} 秒...")
            time.sleep(wait_time)
        self.last_request_time = time.time()

    def get_financial_metrics(self, stock_code: str):
        # 添加限流控制
        self._wait_for_rate_limit()

        ticker = yf.Ticker(stock_code)
        info = ticker.info
        # ...
```

**效果**：13 只美股从 ~2 分钟延长到 ~7 分钟，但成功率大幅提升

#### 策略 2：优化重试机制

```python
def get_financial_metrics(self, stock_code: str):
    max_retries = 5  # 增加重试次数
    base_delay = 10  # 增加基础延迟到 10 秒

    for attempt in range(1, max_retries + 1):
        try:
            self._wait_for_rate_limit()  # 每次重试前都等待
            # ...
        except Exception as e:
            if is_rate_limit:
                # 指数退避：10s, 20s, 40s, 80s, 160s
                wait_time = base_delay * (2 ** (attempt - 1))
                logger.warning(f"限流，等待 {wait_time} 秒后重试...")
                time.sleep(wait_time)
```

#### 策略 3：使用代理/VPN（推荐）

**方案 A：环境变量配置**
```bash
export HTTP_PROXY=http://127.0.0.1:7890
export HTTPS_PROXY=http://127.0.0.1:7890
python buffett_custom.py --file stocks.txt
```

**方案 B：代码中配置**
```python
import os
import yfinance as yf

# 配置代理
proxy = 'http://127.0.0.1:7890'
os.environ['HTTP_PROXY'] = proxy
os.environ['HTTPS_PROXY'] = proxy

# 使用代理创建 Ticker
import requests
session = requests.Session()
session.proxies = {
    'http': proxy,
    'https': proxy
}
ticker = yf.Ticker('AAPL', session=session)
```

### 3.2 中期改进（1-2 天内）

#### 策略 4：添加本地缓存

```python
import json
import time
from pathlib import Path

class CachedYfinanceFetcher(YfinanceFetcher):
    CACHE_DIR = Path('./cache/yfinance')
    CACHE_TTL = 86400  # 24 小时缓存

    def __init__(self):
        super().__init__()
        self.CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def _get_cache_path(self, stock_code: str, data_type: str):
        return self.CACHE_DIR / f"{stock_code}_{data_type}.json"

    def _load_from_cache(self, stock_code: str, data_type: str):
        cache_path = self._get_cache_path(stock_code, data_type)
        if cache_path.exists():
            with open(cache_path, 'r') as f:
                data = json.load(f)
                # 检查是否过期
                if time.time() - data['timestamp'] < self.CACHE_TTL:
                    logger.info(f"[缓存命中] {stock_code} {data_type}")
                    return data['content']
        return None

    def _save_to_cache(self, stock_code: str, data_type: str, content):
        cache_path = self._get_cache_path(stock_code, data_type)
        with open(cache_path, 'w') as f:
            json.dump({
                'timestamp': time.time(),
                'content': content
            }, f)

    def get_financial_metrics(self, stock_code: str):
        # 尝试从缓存加载
        cached = self._load_from_cache(stock_code, 'metrics')
        if cached:
            return cached

        # 缓存未命中，请求数据
        metrics = super().get_financial_metrics(stock_code)
        if metrics:
            self._save_to_cache(stock_code, 'metrics', metrics)
        return metrics
```

**效果**：第二次运行同一批股票时，无需请求 API

#### 策略 5：批量优化（合并请求）

```python
def get_batch_financial_metrics(self, stock_codes: List[str]) -> Dict[str, Dict]:
    """
    批量获取财务指标（优化版）

    优化点：
    1. 使用 yf.download() 批量下载（更快）
    2. 只对需要详细信息的股票单独请求
    """
    import yfinance as yf

    results = {}

    # 方法1：使用 yf.download() 批量获取（适用于历史价格）
    try:
        data = yf.download(
            tickers=' '.join(stock_codes),
            period='1y',
            progress=False,
            group_by='ticker'
        )
        # 解析批量数据...
    except Exception as e:
        logger.warning(f"批量下载失败: {e}")

    # 方法2：逐个获取（但增加延迟）
    for i, code in enumerate(stock_codes):
        self._wait_for_rate_limit()
        results[code] = self.get_financial_metrics(code)

        # 每获取 5 只股票，额外等待 10 秒
        if (i + 1) % 5 == 0:
            logger.info(f"[防限流] 已完成 {i+1}/{len(stock_codes)}，休息 10 秒...")
            time.sleep(10)

    return results
```

### 3.3 长期改进（1 周内）

#### 策略 6：使用替代数据源

| 数据源 | 优势 | 劣势 | 适用场景 |
|--------|------|------|----------|
| **Financial Modeling Prep** | 官方 API、稳定 | 免费版有限制 | 长期使用 |
| **Polygon.io** | 实时数据、稳定 | 需付费 | 实时分析 |
| **Alpha Vantage** | 免费额度大 | 每日限 25 次 | 每日批量 |
| **IEX Cloud** | 数据质量高 | 严格限流 | 精确分析 |
| **Twelvedata** | 免费版 800 次/天 | 部分指标不全 | 备用方案 |

**示例：Financial Modeling Prep 集成**
```python
import requests

class FMPFetcher:
    BASE_URL = "https://financialmodelingprep.com/api/v3"
    API_KEY = "YOUR_API_KEY"  # 免费获取

    def get_financial_metrics(self, symbol: str):
        url = f"{self.BASE_URL}/profile/{symbol}?apikey={self.API_KEY}"
        response = requests.get(url)
        return response.json()

    def get_key_metrics(self, symbol: str):
        url = f"{self.BASE_URL}/key-metrics/{symbol}?apikey={self.API_KEY}"
        response = requests.get(url)
        return response.json()
```

#### 策略 7：异步请求 + 连接池

```python
import asyncio
import aiohttp
from typing import List

class AsyncYfinanceFetcher:
    """异步 yfinance 获取器（提升效率）"""

    def __init__(self, max_concurrent=3):
        self.max_concurrent = max_concurrent
        self.semaphore = asyncio.Semaphore(max_concurrent)

    async def fetch_one(self, session, symbol: str):
        async with self.semaphore:  # 限制并发数
            await asyncio.sleep(2)  # 每个请求间隔 2 秒
            # 使用 yfinance 的异步接口
            # ...

    async def fetch_batch(self, symbols: List[str]):
        async with aiohttp.ClientSession() as session:
            tasks = [self.fetch_one(session, s) for s in symbols]
            return await asyncio.gather(*tasks)
```

---

## 四、推荐实施方案

### 方案 A：最小改动（立即生效）

| 改动 | 工作量 | 效果 |
|------|--------|------|
| 1. 增加请求间隔到 3 秒 | 10 分钟 | ⭐⭐⭐ |
| 2. 配置代理/VPN | 5 分钟 | ⭐⭐⭐⭐⭐ |
| 3. 优化重试延迟到 10 秒 | 5 分钟 | ⭐⭐ |

**总耗时：20 分钟**

### 方案 B：稳定优化（1 天内）

| 改动 | 工作量 | 效果 |
|------|--------|------|
| 1. 实施方案 A 的所有改动 | 20 分钟 | ⭐⭐⭐ |
| 2. 添加本地缓存机制 | 1 小时 | ⭐⭐⭐⭐ |
| 3. 每批次后额外等待 10 秒 | 10 分钟 | ⭐⭐⭐ |

**总耗时：2 小时**

### 方案 C：长期解决（1 周内）

| 改动 | 工作量 | 效果 |
|------|--------|------|
| 1. 实施方案 B 的所有改动 | 2 小时 | ⭐⭐⭐ |
| 2. 集成 Financial Modeling Prep | 2 小时 | ⭐⭐⭐⭐⭐ |
| 3. 实现异步请求 | 4 小时 | ⭐⭐⭐⭐ |

**总耗时：1 天**

---

## 五、参考资源

### 官方文档
- [yfinance GitHub](https://github.com/ranaroussi/yfinance)
- [yfinance 文档](https://github.com/ranarouffi/yfinance/wiki)

### 社区解决方案
- [解决 yfinance Too Many Requests](https://blog.csdn.net/2301_79601111/article/details/153398604)
- [YFRateLimitError 解决方案](https://blog.csdn.net/weixin_43252521/article/details/148328355)
- [GitHub Issue: Rate Limiting](https://github.com/ranarouffi/yfinance/issues/2422)

### 替代数据源
- [Financial Modeling Prep](https://financialmodelingprep.com/developer/docs/)
- [Polygon.io](https://polygon.io/docs)
- [Alpha Vantage](https://www.alphavantage.co/documentation/)

---

## 六、附录：快速修复脚本

```python
#!/usr/bin/env python3
"""
快速修复 yfinance 限流问题

使用方法：
1. 配置代理（可选）
2. 运行脚本
"""

import os
import time
import logging

# 配置代理（可选）
PROXY = os.getenv('YFINANCE_PROXY', 'http://127.0.0.1:7890')

if PROXY:
    os.environ['HTTP_PROXY'] = PROXY
    os.environ['HTTPS_PROXY'] = PROXY
    print(f"✓ 已配置代理: {PROXY}")

# 配置限流参数
REQUEST_INTERVAL = 3.0  # 每次请求间隔（秒）
BATCH_WAIT = 10  # 每批次后等待时间（秒）
BATCH_SIZE = 5  # 每批次股票数量

def fetch_with_rate_limit(stock_list):
    """带限流的批量获取"""
    import yfinance as yf

    results = []
    for i, stock in enumerate(stock_list):
        # 限流控制
        if i > 0:
            time.sleep(REQUEST_INTERVAL)

        # 批次等待
        if i % BATCH_SIZE == 0 and i > 0:
            print(f"[{i}/{len(stock_list)}] 批次完成，等待 {BATCH_WAIT} 秒...")
            time.sleep(BATCH_WAIT)

        # 获取数据
        try:
            ticker = yf.Ticker(stock)
            info = ticker.info
            results.append(info)
            print(f"✓ {stock}")
        except Exception as e:
            print(f"✗ {stock}: {e}")

    return results

if __name__ == "__main__":
    stocks = ['AAPL', 'MSFT', 'GOOG', 'TSLA', 'NVDA']
    results = fetch_with_rate_limit(stocks)
    print(f"\n完成！成功获取 {len(results)}/{len(stocks)} 只股票")
```

---

**报告编写人**：Claude Code
**更新时间**：2026-02-27
