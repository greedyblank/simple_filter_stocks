# -*- coding: utf-8 -*-
"""
===================================
巴菲特式价值投资筛选 - 主程序
===================================

功能：
1. 每次从A股和美股市场各随机抽取100支股票
2. 根据巴菲特选股原则批量筛选股票
3. 集成daily_stock_analysis逻辑补全信息（舆情、风险、利好、买点等）
4. 生成详细的分析报告
5. 每次运行都推送结果（即使没有符合标准的股票）

使用方法：
    python buffett_main.py

配置方式：
在 .env 文件中配置以下参数：
- BUFFETT_FILTER_ENABLED=true          # 启用巴菲特筛选
- BUFFETT_SAMPLE_SIZE=100              # 每个市场抽取的股票数
- BUFFETT_MIN_SCORE=75.0               # 最低得分
- BUFFETT_MIN_ROE=15.0                 # 最低ROE
- BUFFETT_MIN_GROSS_MARGIN=40.0        # 最低毛利率
"""

import logging
import sys
import random
from pathlib import Path
from typing import List, Dict, Optional

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))

from src.config import get_config
from src.services.buffett_service import (
    BuffettFilterService,
    BuffettFilterConfig,
    create_buffett_service
)


def setup_logging(log_level: str = "INFO"):
    """配置日志"""
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    logging.basicConfig(
        level=numeric_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler('buffett_filter.log', encoding='utf-8')
        ]
    )


def get_market_stocks(sample_size: int = 100) -> List[Dict[str, str]]:
    """随机获取A股股票列表（包含代码和名称）"""
    import akshare as ak
    import logging

    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info(f"正在随机抽取A股股票列表（样本数：{sample_size}）...")
    logger.info("=" * 60)

    try:
        # 获取A股股票列表
        df = ak.stock_info_a_code_name()

        if df is not None and not df.empty:
            # 构建股票字典列表（包含代码和名称）
            stock_list = []
            for _, row in df.iterrows():
                code = str(row.iloc[0]).strip()
                name = str(row.iloc[1]).strip()

                # 过滤掉ST股票
                if 'ST' not in code and 'ST' not in name:
                    stock_list.append({'code': code, 'name': name})

            # 随机抽样
            if len(stock_list) > sample_size:
                stock_list = random.sample(stock_list, sample_size)
                logger.info(f"从 {len(df)} 只A股中随机抽取 {sample_size} 只")
            else:
                logger.info(f"A股总数量 {len(stock_list)} 少于样本数 {sample_size}，使用全部股票")

            logger.info(f"成功获取 {len(stock_list)} 只A股股票")
            return stock_list
        else:
            logger.error("获取A股列表失败")
            return []

    except Exception as e:
        logger.error(f"获取A股列表异常: {e}")
        return []


def get_us_stocks_sample(sample_size: int = 100) -> List[Dict[str, str]]:
    """随机获取美股股票列表（包含代码和名称）"""
    import logging

    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info(f"正在随机抽取美股股票列表（样本数：{sample_size}）...")
    logger.info("=" * 60)

    try:
        # 美股热门股票池（巴菲特持仓 + 科技巨头 + 优质公司）
        us_stock_pool = [
            # 巴菲特持仓
            {'code': 'AAPL', 'name': 'Apple Inc.'},
            {'code': 'BRK.B', 'name': 'Berkshire Hathaway'},
            {'code': 'AXP', 'name': 'American Express'},
            {'code': 'KO', 'name': 'Coca-Cola'},
            {'code': 'MCO', 'name': "Moody's"},
            {'code': 'CVX', 'name': 'Chevron'},
            {'code': 'KHC', 'name': 'Kraft Heinz'},
            {'code': 'OXY', 'name': 'Occidental Petroleum'},
            {'code': 'WFC', 'name': 'Wells Fargo'},
            {'code': 'BAC', 'name': 'Bank of America'},
            {'code': 'USB', 'name': 'U.S. Bancorp'},
            {'code': 'TRV', 'name': 'Travelers'},
            {'code': 'LRCX', 'name': 'Lam Research'},
            {'code': 'KR', 'name': 'Kroger'},
            {'code': 'GM', 'name': 'General Motors'},
            {'code': 'AEE', 'name': 'Ameren'},
            {'code': 'CB', 'name': 'Chubb'},
            {'code': 'MTB', 'name': 'M&T Bank'},
            # 科技巨头
            {'code': 'MSFT', 'name': 'Microsoft'},
            {'code': 'GOOG', 'name': 'Alphabet Class C'},
            {'code': 'GOOGL', 'name': 'Alphabet Class A'},
            {'code': 'AMZN', 'name': 'Amazon'},
            {'code': 'META', 'name': 'Meta Platforms'},
            {'code': 'NVDA', 'name': 'NVIDIA'},
            {'code': 'TSLA', 'name': 'Tesla'},
            {'code': 'AMD', 'name': 'AMD'},
            {'code': 'INTC', 'name': 'Intel'},
            # 其他优质公司
            {'code': 'COST', 'name': 'Costco'},
            {'code': 'WMT', 'name': 'Walmart'},
            {'code': 'HD', 'name': 'Home Depot'},
            {'code': 'MCD', 'name': "McDonald's"},
            {'code': 'NKE', 'name': 'Nike'},
            {'code': 'DIS', 'name': 'Disney'},
            {'code': 'NFLX', 'name': 'Netflix'},
            {'code': 'PYPL', 'name': 'PayPal'},
            {'code': 'V', 'name': 'Visa'},
            {'code': 'MA', 'name': 'Mastercard'},
            {'code': 'JPM', 'name': 'JPMorgan Chase'},
            {'code': 'GS', 'name': 'Goldman Sachs'},
            {'code': 'MS', 'name': 'Morgan Stanley'},
            {'code': 'BLK', 'name': 'BlackRock'},
            {'code': 'SCHW', 'name': 'Charles Schwab'},
            {'code': 'ICE', 'name': 'Intercontinental Exchange'},
            {'code': 'C', 'name': 'Citigroup'},
            {'code': 'JNJ', 'name': 'Johnson & Johnson'},
            {'code': 'PG', 'name': "Procter & Gamble"},
            {'code': 'UNH', 'name': 'UnitedHealth'},
            {'code': 'LLY', 'name': 'Eli Lilly'},
            {'code': 'PFE', 'name': 'Pfizer'},
            {'code': 'MRK', 'name': 'Merck'},
            {'code': 'ABT', 'name': 'Abbott Laboratories'},
            {'code': 'TMO', 'name': 'Thermo Fisher'},
            {'code': 'DHR', 'name': 'Danaher'},
            {'code': 'BMY', 'name': 'Bristol Myers Squibb'},
            {'code': 'AMGN', 'name': 'Amgen'},
            {'code': 'LIN', 'name': 'Linde'},
            {'code': 'TMUS', 'name': 'T-Mobile US'},
            {'code': 'SBUX', 'name': 'Starbucks'},
            {'code': 'CMCSA', 'name': 'Comcast'},
            {'code': 'T', 'name': 'AT&T'},
            {'code': 'VZ', 'name': 'Verizon'},
            {'code': 'UNP', 'name': 'Union Pacific'},
            {'code': 'UPS', 'name': 'UPS'},
            {'code': 'FDX', 'name': 'FedEx'}
        ]

        # 随机抽样
        if len(us_stock_pool) > sample_size:
            us_stocks = random.sample(us_stock_pool, sample_size)
        else:
            us_stocks = us_stock_pool
            logger.info(f"美股池总数量 {len(us_stock_pool)} 少于样本数 {sample_size}，使用全部股票")

        logger.info(f"成功获取 {len(us_stocks)} 只美股股票")
        return us_stocks

    except Exception as e:
        logger.error(f"获取美股列表异常: {e}")
        return []


def main():
    """主函数"""
    # 加载配置
    config = get_config()
    setup_logging(config.log_level)

    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("巴菲特式价值投资筛选 - 启动")
    logger.info("=" * 60)

    # 检查是否启用巴菲特筛选
    if not config.buffett_filter_enabled:
        logger.warning("巴菲特筛选功能未启用")
        logger.info("请在 .env 文件中设置 BUFFETT_FILTER_ENABLED=true")
        return

    # 获取抽样数量（默认100）
    sample_size = getattr(config, 'buffett_sample_size', 100)

    # 创建筛选配置
    filter_config = BuffettFilterConfig(
        min_score=config.buffett_min_score,
        min_roe_5y=config.buffett_min_roe_5y,
        max_debt_to_equity=config.buffett_max_debt_to_equity,
        max_interest_debt_to_ebitda=config.buffett_max_interest_debt_to_ebitda,
        min_ocf_to_net_income=config.buffett_min_ocf_to_net_income,
        max_results=config.buffett_max_results,
    )

    logger.info(f"筛选配置:")
    logger.info(f"  - 每市场抽样数量: {sample_size}只")
    logger.info(f"  - 硬性标准（仅3条）:")
    logger.info(f"    1. 连续5年ROE ≥ {filter_config.min_roe_5y}%")
    logger.info(f"    2. 资产负债率 ≤ {filter_config.max_debt_to_equity}% 或 有息负债/EBITDA < {filter_config.max_interest_debt_to_ebitda}")
    logger.info(f"    3. 经营现金流 ≥ 净利润（≥{filter_config.min_ocf_to_net_income * 100:.0f}%），且自由现金流为正")
    logger.info(f"  - 最多返回: {filter_config.max_results}只")

    # 收集股票列表
    stock_list = []

    # 1. 如果配置了BUFFETT_STOCK_LIST，使用配置的列表
    if config.buffett_stock_list:
        stock_list = config.buffett_stock_list
        logger.info(f"使用配置的股票列表，数量: {len(stock_list)}")
    else:
        # 2. 否则从A股和美股各随机抽取
        logger.info("未配置BUFFETT_STOCK_LIST，使用随机抽样")

        # 随机抽取A股
        a_stocks = get_market_stocks(sample_size)
        if a_stocks:
            stock_list.extend(a_stocks)

        # 随机抽取美股
        us_stocks = get_us_stocks_sample(sample_size)
        if us_stocks:
            stock_list.extend(us_stocks)

    if not stock_list:
        logger.error("获取股票列表失败")
        return

    # 统计股票数量
    def is_us_stock(code: str) -> bool:
        import re
        code_upper = code.strip().upper()
        return bool(re.match(r'^[A-Z]{1,5}(\.[A-Z])?$', code_upper))

    us_stocks_count = 0
    a_stocks_count = 0
    for stock in stock_list:
        # 兼容字典格式和字符串格式
        code = stock['code'] if isinstance(stock, dict) else stock
        if is_us_stock(code):
            us_stocks_count += 1
        else:
            a_stocks_count += 1

    total_markets = 2 if us_stocks_count > 0 and a_stocks_count > 0 else 1

    logger.info("")
    logger.info(f"筛选范围统计:")
    logger.info(f"  - 市场数: {total_markets}")
    logger.info(f"  - A股数量: {a_stocks_count}")
    logger.info(f"  - 美股数量: {us_stocks_count}")
    logger.info(f"  - 总数量: {len(stock_list)}")
    logger.info("")

    # 创建服务并执行筛选
    service = create_buffett_service()

    try:
        # 执行批量筛选
        results, all_stocks_analyzed, all_results = service.filter_stocks(stock_list, filter_config)

        # 即使没有符合标准的股票，也要推送
        logger.info(f"筛选完成，找到 {len(results)} 只符合条件的股票")
        logger.info(f"共分析 {len(all_stocks_analyzed)} 只股票")

        # 生成报告
        if results:
            report = service.generate_report(results)
            print("\n" + report)
        else:
            logger.info("未找到符合严格标准的股票，但仍然推送分析结果")

        # 保存报告到文件
        report_file = Path("buffett_filter_report.txt")
        with open(report_file, 'w', encoding='utf-8') as f:
            if results:
                f.write(service.generate_report(results))
            else:
                f.write(f"=== 巴菲特式价值投资筛选报告 ===\n\n")
                f.write(f"筛选时间: {service._get_current_time()}\n")
                f.write(f"筛选数量: {len(stock_list)} 只\n")
                f.write(f"分析数量: {len(all_stocks_analyzed)} 只\n")
                f.write(f"筛选结果: 未找到符合严格标准的股票\n\n")
                f.write(f"建议:\n")
                f.write(f"1. 适当降低筛选标准\n")
                f.write(f"2. 扩大筛选样本范围\n")
                f.write(f"3. 关注得分相对较高的股票\n")
        logger.info(f"报告已保存到: {report_file.absolute()}")

        # 发送通知（即使没有符合标准的股票也推送）
        logger.info("发送推送通知...")
        service.send_notification(
            results,
            scope_info={
                'total_markets': total_markets,
                'a_stocks_count': a_stocks_count,
                'us_stocks_count': us_stocks_count,
                'total_count': len(stock_list)
            },
            all_stocks_analyzed=all_stocks_analyzed,  # 传递所有分析过的股票
            all_results=all_results  # 传递所有分析结果（包括不符合条件的）
        )

        logger.info("")
        logger.info("=" * 60)
        logger.info("巴菲特筛选完成")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"筛选过程出错: {e}", exc_info=True)
        return


if __name__ == "__main__":
    main()
