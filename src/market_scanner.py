# -*- coding: utf-8 -*-
"""
===================================
全市场股票列表获取工具
===================================
"""

import akshare as ak
import pandas as pd
import logging

logger = logging.getLogger(__name__)


def get_all_a_stocks() -> pd.DataFrame:
    """
    获取全A股股票列表

    Returns:
        DataFrame: 包含所有A股股票的信息
    """
    try:
        logger.info("[全市场] 开始获取A股股票列表...")

        # 获取A股股票列表
        df = ak.stock_info_a_code_name()

        if df is not None and not df.empty:
            logger.info(f"[全市场] 成功获取 {len(df)} 只A股股票")
            return df
        else:
            logger.error("[全市场] 获取A股列表失败")
            return pd.DataFrame()

    except Exception as e:
        logger.error(f"[全市场] 获取A股列表异常: {e}")
        return pd.DataFrame()


def filter_high_quality_stocks(
    min_market_cap: float = 100,  # 最小市值（亿元）
    exclude_st: bool = True,       # 排除ST股票
    exclude_new: bool = True,      # 排除新股（上市不足1年）
) -> pd.DataFrame:
    """
    筛选高质量股票

    Args:
        min_market_cap: 最小市值（亿元）
        exclude_st: 是否排除ST股票
        exclude_new: 是否排除新股

    Returns:
        筛选后的股票列表
    """
    try:
        # 获取A股列表
        df = ak.stock_info_a_code_name()

        if df is None or df.empty:
            return pd.DataFrame()

        logger.info(f"[全市场] 原始股票数量: {len(df)}")

        # 排除ST股票
        if exclude_st:
            df = df[~df['名称'].str.contains('ST', na=False)]
            logger.info(f"[全市场] 排除ST后: {len(df)}")

        # 排除新股（上市不足1年的股票代码以特定模式开头）
        if exclude_new:
            # 新股通常以30x开头（科创板）或300xxx（创业板）
            # 这里简单排除所有科创板和创业板中的极新股
            # 实际应该根据上市日期筛选
            pass

        logger.info(f"[全市场] 最终筛选数量: {len(df)}")
        return df

    except Exception as e:
        logger.error(f"[全市场] 筛选失败: {e}")
        return pd.DataFrame()


def get_us_stocks_list() -> list:
    """
    获取美股热门股票列表（标普500成分股）

    Returns:
        list: 美股代码列表
    """
    # 美股热门股票列表（巴菲特持仓+科技巨头）
    us_stocks = [
        # 巴菲特持仓
        'AAPL', 'BRK.B', 'AXP', 'KO', 'MCO', 'CVX', 'KHC', 'OXY', 'WFC', 'BAC',
        'USB', 'TRV', 'LRCX', 'KR', 'GM', 'AEE', 'CB', 'MTB',
        # 科技巨头
        'MSFT', 'GOOG', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA', 'AMD', 'INTC',
        # 其他优质公司
        'COST', 'WMT', 'HD', 'MCD', 'NKE', 'DIS', 'NFLX', 'PYPL', 'V', 'MA',
        'JPM', 'BAC', 'WFC', 'GS', 'MS', 'BLK', 'SCHW', 'ICE', 'C', 'JNJ',
        'PG', 'UNH', 'LLY', 'PFE', 'MRK', 'ABT', 'TMO', 'DHR', 'BMY', 'AMGN',
        'LIN', 'TMUS', 'SBUX', 'CMCSA', 'T', 'VZ', 'TMO', 'UNP', 'UPS', 'FDX'
    ]

    logger.info(f"[全市场] 美股股票数量: {len(us_stocks)}")
    return us_stocks


if __name__ == "__main__":
    # 测试获取全A股列表
    logging.basicConfig(level=logging.INFO)

    df = get_all_a_stocks()
    if not df.empty:
        print(f"\n成功获取 {len(df)} 只A股股票")
        print(df.head(20))
