# -*- coding: utf-8 -*-
"""
===================================
YfinanceFetcher - 兜底数据源 (Priority 4)
===================================

数据来源：Yahoo Finance（通过 yfinance 库）
特点：国际数据源、可能有延迟或缺失
定位：当所有国内数据源都失败时的最后保障

关键策略：
1. 自动将 A 股代码转换为 yfinance 格式（.SS / .SZ）
2. 处理 Yahoo Finance 的数据格式差异
3. 失败后指数退避重试
"""

import logging
import re
import json
import time
import os
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

import pandas as pd
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

from .base import BaseFetcher, DataFetchError, STANDARD_COLUMNS
from .realtime_types import UnifiedRealtimeQuote, RealtimeSource

logger = logging.getLogger(__name__)


class YfinanceFetcher(BaseFetcher):
    """
    Yahoo Finance 数据源实现

    优先级：4（最低，作为兜底）
    数据来源：Yahoo Finance

    关键策略：
    - 自动转换股票代码格式
    - 处理时区和数据格式差异
    - 失败后指数退避重试
    - 请求频率限制（防止API限流）
    - 本地缓存（减少重复请求）

    注意事项：
    - A 股数据可能有延迟
    - 某些股票可能无数据
    - 数据精度可能与国内源略有差异
    """

    name = "YfinanceFetcher"
    priority = int(os.getenv("YFINANCE_PRIORITY", "4"))

    # ========== 限流控制参数 ==========
    # 请求间隔（秒），防止 Yahoo Finance 限流
    MIN_REQUEST_INTERVAL = float(os.getenv("YFINANCE_REQUEST_INTERVAL", "3.0"))
    # 重试延迟（秒）
    RETRY_DELAY = float(os.getenv("YFINANCE_RETRY_DELAY", "10.0"))
    # 每批次后额外等待时间（秒）
    BATCH_WAIT_TIME = float(os.getenv("YFINANCE_BATCH_WAIT", "10.0"))
    # 批次大小
    BATCH_SIZE = int(os.getenv("YFINANCE_BATCH_SIZE", "5"))

    # ========== 缓存参数 ==========
    # 缓存目录
    CACHE_DIR = Path(os.getenv("YFINANCE_CACHE_DIR", "./cache/yfinance"))
    # 缓存有效期（秒），默认 24 小时
    CACHE_TTL = int(os.getenv("YFINANCE_CACHE_TTL", "86400"))

    def __init__(self):
        """初始化 YfinanceFetcher"""
        # 限流控制
        self.last_request_time = 0
        self.request_count = 0  # 当前批次请求计数

        # 缓存目录初始化
        self.CACHE_DIR.mkdir(parents=True, exist_ok=True)

        # 代理配置（从环境变量读取）
        self.proxy = os.getenv("YFINANCE_PROXY") or os.getenv("HTTP_PROXY") or os.getenv("HTTPS_PROXY")
        if self.proxy:
            logger.info(f"[Yfinance] 使用代理: {self.proxy}")

    def _wait_for_rate_limit(self):
        """
        确保请求间隔满足最小要求（防止API限流）

        实现逻辑：
        1. 计算距离上次请求的时间
        2. 如果小于最小间隔，等待差值
        3. 更新最后请求时间
        """
        elapsed = time.time() - self.last_request_time
        if elapsed < self.MIN_REQUEST_INTERVAL:
            wait_time = self.MIN_REQUEST_INTERVAL - elapsed
            logger.debug(f"[限流控制] 等待 {wait_time:.1f} 秒...")
            time.sleep(wait_time)

        self.last_request_time = time.time()
        self.request_count += 1

        # 每批次请求后额外等待
        if self.request_count % self.BATCH_SIZE == 0 and self.request_count > 0:
            logger.info(f"[防限流] 已完成 {self.request_count} 次请求，休息 {self.BATCH_WAIT_TIME} 秒...")
            time.sleep(self.BATCH_WAIT_TIME)

    def _get_cache_path(self, stock_code: str, data_type: str) -> Path:
        """获取缓存文件路径"""
        return self.CACHE_DIR / f"{stock_code}_{data_type}.json"

    def _load_from_cache(self, stock_code: str, data_type: str) -> Optional[Any]:
        """
        从缓存加载数据

        Args:
            stock_code: 股票代码
            data_type: 数据类型（如 'info', 'metrics'）

        Returns:
            缓存的数据，如果不存在或已过期则返回 None
        """
        cache_path = self._get_cache_path(stock_code, data_type)

        if cache_path.exists():
            try:
                with open(cache_path, 'r', encoding='utf-8') as f:
                    cache_data = json.load(f)

                # 检查是否过期
                cache_age = time.time() - cache_data.get('timestamp', 0)
                if cache_age < self.CACHE_TTL:
                    logger.debug(f"[缓存命中] {stock_code} {data_type} (缓存年龄: {cache_age/3600:.1f}小时)")
                    return cache_data.get('content')
                else:
                    logger.debug(f"[缓存过期] {stock_code} {data_type} (缓存年龄: {cache_age/3600:.1f}小时)")
            except Exception as e:
                logger.warning(f"[缓存读取失败] {stock_code} {data_type}: {e}")

        return None

    def _save_to_cache(self, stock_code: str, data_type: str, content: Any):
        """
        保存数据到缓存

        Args:
            stock_code: 股票代码
            data_type: 数据类型
            content: 要缓存的内容
        """
        cache_path = self._get_cache_path(stock_code, data_type)

        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump({
                    'timestamp': time.time(),
                    'stock_code': stock_code,
                    'data_type': data_type,
                    'content': content
                }, f, ensure_ascii=False, indent=2)
            logger.debug(f"[缓存保存] {stock_code} {data_type}")
        except Exception as e:
            logger.warning(f"[缓存保存失败] {stock_code} {data_type}: {e}")

    def clear_cache(self, stock_code: Optional[str] = None):
        """
        清除缓存

        Args:
            stock_code: 指定股票代码，None 表示清除所有缓存
        """
        if stock_code:
            # 清除指定股票的缓存
            for data_type in ['info', 'metrics', 'roe']:
                cache_path = self._get_cache_path(stock_code, data_type)
                if cache_path.exists():
                    cache_path.unlink()
                    logger.info(f"[缓存清除] {stock_code} {data_type}")
        else:
            # 清除所有缓存
            for cache_file in self.CACHE_DIR.glob("*.json"):
                cache_file.unlink()
            logger.info(f"[缓存清除] 所有缓存")
    
    def _convert_stock_code(self, stock_code: str) -> str:
        """
        转换股票代码为 Yahoo Finance 格式

        Yahoo Finance 代码格式：
        - A股沪市：600519.SS (Shanghai Stock Exchange)
        - A股深市：000001.SZ (Shenzhen Stock Exchange)
        - 港股：0700.HK (Hong Kong Stock Exchange)
        - 美股：AAPL, TSLA, GOOGL (无需后缀)

        Args:
            stock_code: 原始代码，如 '600519', 'hk00700', 'AAPL'

        Returns:
            Yahoo Finance 格式代码

        Examples:
            >>> fetcher._convert_stock_code('600519')
            '600519.SS'
            >>> fetcher._convert_stock_code('hk00700')
            '0700.HK'
            >>> fetcher._convert_stock_code('AAPL')
            'AAPL'
        """
        import re

        code = stock_code.strip().upper()

        # 美股：1-5个大写字母（可能包含 .），直接返回
        if re.match(r'^[A-Z]{1,5}(\.[A-Z])?$', code):
            logger.debug(f"识别为美股代码: {code}")
            return code

        # 港股：hk前缀 -> .HK后缀
        if code.startswith('HK'):
            hk_code = code[2:].lstrip('0') or '0'  # 去除前导0，但保留至少一个0
            hk_code = hk_code.zfill(4)  # 补齐到4位
            logger.debug(f"转换港股代码: {stock_code} -> {hk_code}.HK")
            return f"{hk_code}.HK"

        # 已经包含后缀的情况
        if '.SS' in code or '.SZ' in code or '.HK' in code:
            return code

        # 去除可能的 .SH 后缀
        code = code.replace('.SH', '')

        # ETF: Shanghai ETF (51xx, 52xx, 56xx, 58xx) -> .SS; Shenzhen ETF (15xx, 16xx, 18xx) -> .SZ
        if len(code) == 6:
            if code.startswith(('51', '52', '56', '58')):
                return f"{code}.SS"
            if code.startswith(('15', '16', '18')):
                return f"{code}.SZ"

        # A股：根据代码前缀判断市场
        if code.startswith(('600', '601', '603', '688')):
            return f"{code}.SS"
        elif code.startswith(('000', '002', '300')):
            return f"{code}.SZ"
        else:
            logger.warning(f"无法确定股票 {code} 的市场，默认使用深市")
            return f"{code}.SZ"
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((ConnectionError, TimeoutError)),
        before_sleep=before_sleep_log(logger, logging.WARNING),
    )
    def _fetch_raw_data(self, stock_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        从 Yahoo Finance 获取原始数据
        
        使用 yfinance.download() 获取历史数据
        
        流程：
        1. 转换股票代码格式
        2. 调用 yfinance API
        3. 处理返回数据
        """
        import yfinance as yf
        
        # 转换代码格式
        yf_code = self._convert_stock_code(stock_code)
        
        logger.debug(f"调用 yfinance.download({yf_code}, {start_date}, {end_date})")
        
        try:
            # 使用 yfinance 下载数据
            df = yf.download(
                tickers=yf_code,
                start=start_date,
                end=end_date,
                progress=False,  # 禁止进度条
                auto_adjust=True,  # 自动调整价格（复权）
            )
            
            if df.empty:
                raise DataFetchError(f"Yahoo Finance 未查询到 {stock_code} 的数据")
            
            return df
            
        except Exception as e:
            if isinstance(e, DataFetchError):
                raise
            raise DataFetchError(f"Yahoo Finance 获取数据失败: {e}") from e
    
    def _normalize_data(self, df: pd.DataFrame, stock_code: str) -> pd.DataFrame:
        """
        标准化 Yahoo Finance 数据
        
        yfinance 返回的列名：
        Open, High, Low, Close, Volume（索引是日期）
        
        注意：新版 yfinance 返回 MultiIndex 列名，如 ('Close', 'AMD')
        需要先扁平化列名再进行处理
        
        需要映射到标准列名：
        date, open, high, low, close, volume, amount, pct_chg
        """
        df = df.copy()
        
        # 处理 MultiIndex 列名（新版 yfinance 返回格式）
        # 例如: ('Close', 'AMD') -> 'Close'
        if isinstance(df.columns, pd.MultiIndex):
            logger.debug(f"检测到 MultiIndex 列名，进行扁平化处理")
            # 取第一级列名（Price level: Close, High, Low, etc.）
            df.columns = df.columns.get_level_values(0)
        
        # 重置索引，将日期从索引变为列
        df = df.reset_index()
        
        # 列名映射（yfinance 使用首字母大写）
        column_mapping = {
            'Date': 'date',
            'Open': 'open',
            'High': 'high',
            'Low': 'low',
            'Close': 'close',
            'Volume': 'volume',
        }
        
        df = df.rename(columns=column_mapping)
        
        # 计算涨跌幅（因为 yfinance 不直接提供）
        if 'close' in df.columns:
            df['pct_chg'] = df['close'].pct_change() * 100
            df['pct_chg'] = df['pct_chg'].fillna(0).round(2)
        
        # 计算成交额（yfinance 不提供，使用估算值）
        # 成交额 ≈ 成交量 * 平均价格
        if 'volume' in df.columns and 'close' in df.columns:
            df['amount'] = df['volume'] * df['close']
        else:
            df['amount'] = 0
        
        # 添加股票代码列
        df['code'] = stock_code
        
        # 只保留需要的列
        keep_cols = ['code'] + STANDARD_COLUMNS
        existing_cols = [col for col in keep_cols if col in df.columns]
        df = df[existing_cols]
        
        return df

    def get_main_indices(self) -> Optional[List[Dict[str, Any]]]:
        """
        获取主要指数行情 (Yahoo Finance)
        """
        import yfinance as yf

        # 映射关系：akshare代码 -> (yfinance代码, 名称)
        yf_mapping = {
            'sh000001': ('000001.SS', '上证指数'),
            'sz399001': ('399001.SZ', '深证成指'),
            'sz399006': ('399006.SZ', '创业板指'),
            'sh000688': ('000688.SS', '科创50'),
            'sh000016': ('000016.SS', '上证50'),
            'sh000300': ('000300.SS', '沪深300'),
        }

        results = []
        try:
            for ak_code, (yf_code, name) in yf_mapping.items():
                try:
                    ticker = yf.Ticker(yf_code)
                    # 获取最近2天数据以计算涨跌
                    hist = ticker.history(period='2d')
                    if hist.empty:
                        continue

                    today = hist.iloc[-1]
                    prev = hist.iloc[-2] if len(hist) > 1 else today

                    price = float(today['Close'])
                    prev_close = float(prev['Close'])
                    change = price - prev_close
                    change_pct = (change / prev_close) * 100 if prev_close else 0

                    # 振幅
                    high = float(today['High'])
                    low = float(today['Low'])
                    amplitude = ((high - low) / prev_close * 100) if prev_close else 0

                    results.append({
                        'code': ak_code,
                        'name': name,
                        'current': price,
                        'change': change,
                        'change_pct': change_pct,
                        'open': float(today['Open']),
                        'high': high,
                        'low': low,
                        'prev_close': prev_close,
                        'volume': float(today['Volume']),
                        'amount': 0.0, # Yahoo Finance 可能不提供准确的成交额
                        'amplitude': amplitude
                    })
                    logger.debug(f"[Yfinance] 获取指数 {name} 成功")

                except Exception as e:
                    logger.warning(f"[Yfinance] 获取指数 {name} 失败: {e}")
                    continue

            if results:
                logger.info(f"[Yfinance] 成功获取 {len(results)} 个指数行情")
                return results

        except Exception as e:
            logger.error(f"[Yfinance] 获取指数行情失败: {e}")

        return None

    def _is_us_stock(self, stock_code: str) -> bool:
        """
        判断代码是否为美股
        
        美股代码规则：
        - 1-5个大写字母，如 'AAPL', 'TSLA'
        - 可能包含 '.'，如 'BRK.B'
        """
        code = stock_code.strip().upper()
        return bool(re.match(r'^[A-Z]{1,5}(\.[A-Z])?$', code))

    def get_realtime_quote(self, stock_code: str) -> Optional[UnifiedRealtimeQuote]:
        """
        获取美股实时行情数据
        
        数据来源：yfinance Ticker.info
        
        Args:
            stock_code: 美股代码，如 'AMD', 'AAPL', 'TSLA'
            
        Returns:
            UnifiedRealtimeQuote 对象，获取失败返回 None
        """
        import yfinance as yf
        
        # 仅处理美股
        if not self._is_us_stock(stock_code):
            logger.debug(f"[Yfinance] {stock_code} 不是美股，跳过")
            return None
        
        try:
            symbol = stock_code.strip().upper()
            logger.debug(f"[Yfinance] 获取美股 {symbol} 实时行情")
            
            ticker = yf.Ticker(symbol)
            
            # 尝试获取 fast_info（更快，但字段较少）
            try:
                info = ticker.fast_info
                if info is None:
                    raise ValueError("fast_info is None")
                
                price = getattr(info, 'lastPrice', None) or getattr(info, 'last_price', None)
                prev_close = getattr(info, 'previousClose', None) or getattr(info, 'previous_close', None)
                open_price = getattr(info, 'open', None)
                high = getattr(info, 'dayHigh', None) or getattr(info, 'day_high', None)
                low = getattr(info, 'dayLow', None) or getattr(info, 'day_low', None)
                volume = getattr(info, 'lastVolume', None) or getattr(info, 'last_volume', None)
                market_cap = getattr(info, 'marketCap', None) or getattr(info, 'market_cap', None)
                
            except Exception:
                # 回退到 history 方法获取最新数据
                logger.debug(f"[Yfinance] fast_info 失败，尝试 history 方法")
                hist = ticker.history(period='2d')
                if hist.empty:
                    logger.warning(f"[Yfinance] 无法获取 {symbol} 的数据")
                    return None
                
                today = hist.iloc[-1]
                prev = hist.iloc[-2] if len(hist) > 1 else today
                
                price = float(today['Close'])
                prev_close = float(prev['Close'])
                open_price = float(today['Open'])
                high = float(today['High'])
                low = float(today['Low'])
                volume = int(today['Volume'])
                market_cap = None
            
            # 计算涨跌幅
            change_amount = None
            change_pct = None
            if price is not None and prev_close is not None and prev_close > 0:
                change_amount = price - prev_close
                change_pct = (change_amount / prev_close) * 100
            
            # 计算振幅
            amplitude = None
            if high is not None and low is not None and prev_close is not None and prev_close > 0:
                amplitude = ((high - low) / prev_close) * 100
            
            # 获取股票名称
            try:
                name = ticker.info.get('shortName', '') or ticker.info.get('longName', '') or symbol
            except Exception:
                name = symbol
            
            quote = UnifiedRealtimeQuote(
                code=symbol,
                name=name,
                source=RealtimeSource.FALLBACK,
                price=price,
                change_pct=round(change_pct, 2) if change_pct is not None else None,
                change_amount=round(change_amount, 4) if change_amount is not None else None,
                volume=volume,
                amount=None,  # yfinance 不直接提供成交额
                volume_ratio=None,
                turnover_rate=None,
                amplitude=round(amplitude, 2) if amplitude is not None else None,
                open_price=open_price,
                high=high,
                low=low,
                pre_close=prev_close,
                pe_ratio=None,
                pb_ratio=None,
                total_mv=market_cap,
                circ_mv=None,
            )
            
            logger.info(f"[Yfinance] 获取美股 {symbol} 实时行情成功: 价格={price}")
            return quote
            
        except Exception as e:
            logger.warning(f"[Yfinance] 获取美股 {stock_code} 实时行情失败: {e}")
            return None

    def get_financial_metrics(
        self,
        stock_code: str
    ) -> Optional[Dict[str, Any]]:
        """
        获取美股财务指标数据（带缓存和限流）

        数据来源：yfinance.Ticker.info
        包含：ROE、毛利率、净利率、资产负债率、PE、PB等

        改进：
        - 本地缓存（24小时有效期）
        - 请求频率限制（防止API限流）
        - 优化重试机制（指数退避）

        Args:
            stock_code: 美股代码，如 'AAPL', 'MSFT', 'BRK.B'

        Returns:
            包含财务指标的字典，失败返回 None
        """
        import yfinance as yf

        # 仅处理美股
        if not self._is_us_stock(stock_code):
            logger.debug(f"[Yfinance] {stock_code} 不是美股，跳过财务指标获取")
            return None

        # ========== 尝试从缓存加载 ==========
        cached_metrics = self._load_from_cache(stock_code, 'metrics')
        if cached_metrics is not None:
            return cached_metrics

        # ========== 缓存未命中，请求API ==========
        # 重试机制：最多5次，每次失败后等待（指数退避）
        max_retries = 5

        for attempt in range(1, max_retries + 1):
            try:
                # 限流控制：每次请求前等待
                self._wait_for_rate_limit()

                if attempt > 1:
                    logger.info(f"[Yfinance] 第 {attempt} 次尝试获取 {stock_code} 财务指标...")
                else:
                    logger.info(f"[Yfinance] 获取 {stock_code} 财务指标...")

                # 创建 Ticker 对象（支持代理）
                ticker = yf.Ticker(stock_code)

                # 获取公司信息
                info = ticker.info

                if not info:
                    logger.warning(f"[Yfinance] {stock_code} 未获取到公司信息")
                    if attempt < max_retries:
                        # 指数退避
                        wait_time = self.RETRY_DELAY * (2 ** (attempt - 1))
                        time.sleep(wait_time)
                        continue
                    return None

                # 提取财务指标
                metrics = {}

                # 盈利能力指标
                metrics['roe'] = info.get('returnOnEquity', 0) * 100 if info.get('returnOnEquity') else 0.0
                metrics['roa'] = info.get('returnOnAssets', 0) * 100 if info.get('returnOnAssets') else 0.0

                # 利润率指标
                metrics['gross_margin'] = info.get('grossMargins', 0) * 100 if info.get('grossMargins') else 0.0
                metrics['net_margin'] = info.get('profitMargins', 0) * 100 if info.get('profitMargins') else 0.0
                metrics['operating_margin'] = info.get('operatingMargins', 0) * 100 if info.get('operatingMargins') else 0.0

                # 财务健康指标
                metrics['debt_to_equity'] = info.get('debtToEquity', 0)
                metrics['current_ratio'] = info.get('currentRatio', 0)
                metrics['quick_ratio'] = info.get('quickRatio', 0)

                # 周转率指标
                metrics['asset_turnover'] = 0.0
                metrics['inventory_turnover'] = 0.0

                # 成长性指标
                metrics['revenue_growth'] = info.get('revenueGrowth', 0) * 100 if info.get('revenueGrowth') else 0.0
                metrics['profit_growth'] = info.get('earningsGrowth', 0) * 100 if info.get('earningsGrowth') else 0.0
                metrics['eps_growth'] = info.get('earningsQuarterlyGrowth', 0) * 100 if info.get('earningsQuarterlyGrowth') else 0.0

                # 估值指标
                metrics['pe_ratio'] = info.get('trailingPE', 0) if info.get('trailingPE') else 0.0
                metrics['pb_ratio'] = info.get('priceToBook', 0) if info.get('priceToBook') else 0.0

                # 现金流指标（补充）
                metrics['operating_cash_flow'] = info.get('operatingCashflow', 0)
                metrics['net_income'] = info.get('netIncomeToCommon', 0)
                metrics['free_cash_flow'] = info.get('freeCashflow', 0)

                # 计算现金流/净利润比值
                if metrics['net_income'] and metrics['net_income'] != 0:
                    metrics['operating_cash_flow_to_net_income'] = metrics['operating_cash_flow'] / metrics['net_income']
                else:
                    metrics['operating_cash_flow_to_net_income'] = 0.0

                logger.info(f"[Yfinance] {stock_code} ROE={metrics['roe']:.1f}%, "
                           f"毛利率={metrics['gross_margin']:.1f}%, "
                           f"净利率={metrics['net_margin']:.1f}%")

                # 保存到缓存
                self._save_to_cache(stock_code, 'metrics', metrics)

                return metrics

            except Exception as e:
                error_msg = str(e).lower()
                is_rate_limit = any(keyword in error_msg for keyword in ['too many requests', 'rate limit', '429'])
                is_timeout = any(keyword in error_msg for keyword in ['timeout', 'timed out'])

                if is_rate_limit or is_timeout:
                    # 指数退避：10s, 20s, 40s, 80s, 160s
                    wait_time = self.RETRY_DELAY * (2 ** (attempt - 1))
                    logger.warning(f"[Yfinance] API限流/超时 (尝试 {attempt}/{max_retries}): {e}")
                    if attempt < max_retries:
                        logger.info(f"[Yfinance] 等待 {wait_time} 秒后重试...")
                        time.sleep(wait_time)
                        continue
                    else:
                        logger.error(f"[Yfinance] {stock_code} 达到最大重试次数，放弃")
                        return None
                else:
                    logger.error(f"[Yfinance] 获取 {stock_code} 财务指标失败: {e}")
                    return None

        return None

    def get_stock_info(
        self,
        stock_code: str
    ) -> Optional[Dict[str, Any]]:
        """
        获取美股基本信息（带缓存和限流）

        改进：
        - 本地缓存（24小时有效期）
        - 请求频率限制（防止API限流）

        Args:
            stock_code: 美股代码

        Returns:
            包含股票基本信息的字典
        """
        import yfinance as yf

        # 仅处理美股
        if not self._is_us_stock(stock_code):
            logger.debug(f"[Yfinance] {stock_code} 不是美股，跳过信息获取")
            return None

        # ========== 尝试从缓存加载 ==========
        cached_info = self._load_from_cache(stock_code, 'info')
        if cached_info is not None:
            return cached_info

        # ========== 缓存未命中，请求API ==========
        try:
            # 限流控制
            self._wait_for_rate_limit()

            logger.info(f"[Yfinance] 获取 {stock_code} 基本信息...")

            ticker = yf.Ticker(stock_code)
            info = ticker.info

            if not info:
                return None

            stock_info = {
                'code': stock_code,
                'name': info.get('longName') or info.get('shortName') or stock_code,
                'name_en': info.get('longName') or info.get('shortName') or stock_code,
                'industry': info.get('industry') or '未知',
                'sector': info.get('sector') or '未知',
                'website': info.get('website') or '',
                'business_summary': info.get('longBusinessSummary') or '',
                'market_cap': info.get('marketCap', 0) / 100000000 if info.get('marketCap') else 0.0,  # 转为亿元
                'price': info.get('currentPrice') or info.get('regularMarketPrice', 0),
                'pe_ratio': info.get('trailingPE', 0) if info.get('trailingPE') else 0.0,
                'pb_ratio': info.get('priceToBook', 0) if info.get('priceToBook') else 0.0,
                'dividend_yield': info.get('dividendYield', 0) * 100 if info.get('dividendYield') else 0.0,
            }

            logger.info(f"[Yfinance] {stock_code} - {stock_info['name']}, "
                       f"行业: {stock_info['industry']}, "
                       f"市值: {stock_info['market_cap']:.0f}亿")

            # 保存到缓存
            self._save_to_cache(stock_code, 'info', stock_info)

            return stock_info

        except Exception as e:
            error_msg = str(e).lower()
            is_rate_limit = any(keyword in error_msg for keyword in ['too many requests', 'rate limit', '429'])

            if is_rate_limit:
                logger.warning(f"[Yfinance] 获取 {stock_code} 基本信息失败: API限流")
            else:
                logger.error(f"[Yfinance] 获取 {stock_code} 基本信息失败: {e}")
            return None

    def check_consecutive_5_years_roe(
        self,
        stock_code: str,
        min_roe: float = 15.0
    ) -> bool:
        """
        检查是否连续5年满足ROE要求

        Args:
            stock_code: 美股代码
            min_roe: 最低ROE要求（百分比）

        Returns:
            True 表示连续5年满足条件
        """
        import yfinance as yf

        # 仅处理美股
        if not self._is_us_stock(stock_code):
            logger.debug(f"[Yfinance] {stock_code} 不是美股，跳过ROE检查")
            return False

        try:
            logger.info(f"[Yfinance] 检查 {stock_code} 连续5年ROE...")

            ticker = yf.Ticker(stock_code)

            # 获取年度财务报表
            # 尝试获取最近5年的财务数据
            try:
                # 获取收入报表（包含净利润）
                income_stmt = ticker.income_stmt
                # 获取资产负债表（包含股东权益）
                balance_sheet = ticker.balance_sheet

                if income_stmt is None or balance_sheet is None or income_stmt.empty or balance_sheet.empty:
                    logger.warning(f"[Yfinance] {stock_code} 财务数据不足，无法检查连续5年")
                    return False

                # 计算ROE = 净利润 / 股东权益
                # 注意：需要匹配最近5年的数据
                consecutive_years = 0
                years_to_check = min(5, len(income_stmt.columns))

                for i in range(years_to_check):
                    try:
                        # 获取第i年的净利润和股东权益
                        net_income = income_stmt.iloc[:, i].get('Net Income', 0)
                        if net_income is None or net_income == 0:
                            continue

                        shareholders_equity = balance_sheet.iloc[:, i].get('Total Equity Gross Minority Interest', 0)
                        if shareholders_equity is None or shareholders_equity == 0:
                            continue

                        # 计算ROE
                        roe = (net_income / shareholders_equity) * 100 if shareholders_equity != 0 else 0

                        if roe >= min_roe:
                            consecutive_years += 1

                    except Exception as e:
                        logger.debug(f"[Yfinance] 计算第{i}年ROE失败: {e}")
                        continue

                is_consecutive = consecutive_years >= 5
                logger.info(f"[Yfinance] {stock_code} 连续{consecutive_years}年满足ROE≥{min_roe}%标准")

                return is_consecutive

            except Exception as e:
                logger.warning(f"[Yfinance] {stock_code} 获取历史财务数据失败: {e}")
                return False

        except Exception as e:
            logger.error(f"[Yfinance] 检查 {stock_code} 连续5年ROE失败: {e}")
            return False


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.DEBUG)
    
    fetcher = YfinanceFetcher()
    
    try:
        df = fetcher.get_daily_data('600519')  # 茅台
        print(f"获取成功，共 {len(df)} 条数据")
        print(df.tail())
    except Exception as e:
        print(f"获取失败: {e}")
