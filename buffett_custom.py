# -*- coding: utf-8 -*-
"""
===================================
巴菲特式价值投资筛选 - 自定义股票入口
===================================

功能：
1. 支持通过命令行参数或交互式输入指定股票列表
2. 根据巴菲特选股原则批量筛选股票
3. 集成daily_stock_analysis逻辑补全信息（舆情、风险、利好、买点等）
4. 生成详细的分析报告
5. 推送筛选结果

使用方法：

    方式1：命令行参数指定股票
    python buffett_custom.py --stocks 600519,AAPL,000858

    方式2：命令行参数指定（带名称）
    python buffett_custom.py --stocks 600519,AAPL,000858 --names "贵州茅台,Apple,五粮液"

    方式3：交互式输入
    python buffett_custom.py

    方式4：从文件读取（每行一个代码或"代码,名称"）
    python buffett_custom.py --file stocks.txt

区别于 buffett_main.py：
- 不使用随机抽样，完全由用户指定股票列表
- 适合分析特定股票池

区别于 buffett_test.py：
- 不限制股票数量，完全由用户控制
"""

import logging
import sys
import argparse
import re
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
            logging.FileHandler('buffett_filter_custom.log', encoding='utf-8')
        ]
    )


def parse_stock_list(stock_codes: List[str], stock_names: Optional[List[str]] = None) -> List[Dict[str, str]]:
    """
    解析股票列表

    Args:
        stock_codes: 股票代码列表，如 ['600519', 'AAPL', '000858']
        stock_names: 股票名称列表（可选），如 ['贵州茅台', 'Apple', '五粮液']

    Returns:
        股票字典列表 [{'code': '600519', 'name': '贵州茅台'}, ...]
    """
    stock_list = []

    for i, code in enumerate(stock_codes):
        code = code.strip()
        if not code:
            continue

        # 如果提供了名称列表，使用对应名称
        if stock_names and i < len(stock_names):
            name = stock_names[i].strip()
            stock_list.append({'code': code, 'name': name})
        else:
            # 只提供代码，名称留空（后续会自动获取）
            stock_list.append({'code': code, 'name': ''})

    return stock_list


def read_stock_list_from_file(file_path: str) -> List[Dict[str, str]]:
    """
    从文件读取股票列表

    文件格式支持：
    - 每行一个股票代码：600519
    - 每行"代码,名称"格式：600519,贵州茅台
    - 支持注释行（#开头）

    Args:
        file_path: 文件路径

    Returns:
        股票字典列表
    """
    stock_list = []
    file_path_obj = Path(file_path)

    if not file_path_obj.exists():
        raise FileNotFoundError(f"股票列表文件不存在: {file_path}")

    with open(file_path_obj, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()

            # 跳过空行和注释行
            if not line or line.startswith('#'):
                continue

            # 解析格式：代码,名称 或 代码
            if ',' in line:
                parts = line.split(',', 1)
                code = parts[0].strip()
                name = parts[1].strip() if len(parts) > 1 else ''
                stock_list.append({'code': code, 'name': name})
            else:
                stock_list.append({'code': line, 'name': ''})

    return stock_list


def is_us_stock(code: str) -> bool:
    """判断是否为美股代码"""
    code_upper = code.strip().upper()
    return bool(re.match(r'^[A-Z]{1,5}(\.[A-Z])?$', code_upper))


def main():
    """主函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(
        description='巴菲特式价值投资筛选 - 自定义股票入口',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
使用示例：

  1. 通过命令行参数指定股票代码：
     python buffett_custom.py --stocks 600519,AAPL,000858

  2. 指定股票代码和名称：
     python buffett_custom.py --stocks 600519,AAPL --names "贵州茅台,Apple"

  3. 从文件读取（每行一个代码或"代码,名称"）：
     python buffett_custom.py --file stocks.txt

  4. 交互式输入：
     python buffett_custom.py

文件格式示例（stocks.txt）：
  # A股
  600519,贵州茅台
  000858,五粮液
  600036,招商银行

  # 美股
  AAPL,Apple Inc.
  MSFT,Microsoft
        '''
    )

    parser.add_argument(
        '--stocks',
        type=str,
        help='股票代码列表，逗号分隔，如：600519,AAPL,000858'
    )

    parser.add_argument(
        '--names',
        type=str,
        help='股票名称列表，逗号分隔，如："贵州茅台,Apple,五粮液"（需与--stocks对应）'
    )

    parser.add_argument(
        '--file',
        type=str,
        help='从文件读取股票列表（每行一个代码或"代码,名称"）'
    )

    parser.add_argument(
        '--min-score',
        type=float,
        help='最低综合得分（默认从配置读取）'
    )

    parser.add_argument(
        '--max-results',
        type=int,
        help='最多返回结果数（默认从配置读取）'
    )

    parser.add_argument(
        '--no-notify',
        action='store_true',
        help='不发送推送通知（仅生成报告）'
    )

    args = parser.parse_args()

    # 加载配置
    config = get_config()
    setup_logging(config.log_level)

    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("巴菲特式价值投资筛选 - 自定义股票模式")
    logger.info("=" * 60)

    # 检查是否启用巴菲特筛选
    if not config.buffett_filter_enabled:
        logger.warning("巴菲特筛选功能未启用")
        logger.info("请在 .env 文件中设置 BUFFETT_FILTER_ENABLED=true")
        logger.info("或者使用 --no-notify 选项仅生成报告")
        return

    # 获取股票列表
    stock_list = []

    if args.file:
        # 从文件读取
        logger.info(f"从文件读取股票列表: {args.file}")
        try:
            stock_list = read_stock_list_from_file(args.file)
            logger.info(f"成功读取 {len(stock_list)} 只股票")
        except FileNotFoundError as e:
            logger.error(str(e))
            return
    elif args.stocks:
        # 从命令行参数解析
        stock_codes = [s.strip() for s in args.stocks.split(',') if s.strip()]
        stock_names = None
        if args.names:
            stock_names = [s.strip() for s in args.names.split(',') if s.strip()]

        stock_list = parse_stock_list(stock_codes, stock_names)
        logger.info(f"从命令行参数解析到 {len(stock_list)} 只股票")
    else:
        # 交互式输入
        logger.info("未指定股票列表，进入交互式输入模式")
        print("\n请输入股票代码列表（逗号分隔，直接回车退出）：")
        print("示例：600519,AAPL,000858")
        print("提示：支持A股（如600519）和美股（如AAPL）混合输入")
        print()

        user_input = input("股票代码: ").strip()

        if not user_input:
            logger.info("未输入股票代码，退出")
            return

        stock_codes = [s.strip() for s in user_input.split(',') if s.strip()]

        # 可选：输入股票名称
        print("\n是否要指定股票名称？（可选，直接回车跳过）")
        name_input = input("股票名称（逗号分隔）: ").strip()

        stock_names = None
        if name_input:
            stock_names = [s.strip() for s in name_input.split(',') if s.strip()]

        stock_list = parse_stock_list(stock_codes, stock_names)
        logger.info(f"从交互式输入解析到 {len(stock_list)} 只股票")

    if not stock_list:
        logger.error("股票列表为空")
        return

    # 创建筛选配置
    filter_config = BuffettFilterConfig(
        min_score=args.min_score if args.min_score else config.buffett_min_score,
        min_roe_5y=config.buffett_min_roe_5y,
        max_debt_to_equity=config.buffett_max_debt_to_equity,
        max_interest_debt_to_ebitda=config.buffett_max_interest_debt_to_ebitda,
        min_ocf_to_net_income=config.buffett_min_ocf_to_net_income,
        max_results=args.max_results if args.max_results else config.buffett_max_results,
    )

    logger.info(f"筛选配置:")
    logger.info(f"  - 硬性标准（仅3条）:")
    logger.info(f"    1. 连续5年ROE ≥ {filter_config.min_roe_5y}%")
    logger.info(f"    2. 资产负债率 ≤ {filter_config.max_debt_to_equity}% 或 有息负债/EBITDA < {filter_config.max_interest_debt_to_ebitda}")
    logger.info(f"    3. 经营现金流 ≥ 净利润（≥{filter_config.min_ocf_to_net_income * 100:.0f}%），且自由现金流为正")
    logger.info(f"  - 最多返回: {filter_config.max_results}只")
    logger.info(f"  - 最低得分: {filter_config.min_score}分")

    # 统计股票数量
    us_stocks_count = 0
    a_stocks_count = 0
    for stock in stock_list:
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

    # 打印股票列表
    logger.info("股票列表:")
    for stock in stock_list:
        code = stock['code']
        name = stock.get('name', '')
        market = "美股" if is_us_stock(code) else "A股"
        if name:
            logger.info(f"  - {code} - {name} ({market})")
        else:
            logger.info(f"  - {code} ({market})")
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
        report_file = Path("buffett_filter_report_custom.txt")
        with open(report_file, 'w', encoding='utf-8') as f:
            if results:
                f.write(service.generate_report(results))
            else:
                f.write(f"=== 巴菲特式价值投资筛选报告（自定义股票模式）===\n\n")
                f.write(f"筛选时间: {service._get_current_time()}\n")
                f.write(f"筛选数量: {len(stock_list)} 只（A股{a_stocks_count}只 + 美股{us_stocks_count}只）\n")
                f.write(f"分析数量: {len(all_stocks_analyzed)} 只\n")
                f.write(f"筛选结果: 未找到符合严格标准的股票\n\n")
                f.write(f"建议:\n")
                f.write(f"1. 适当降低筛选标准\n")
                f.write(f"2. 检查输入的股票代码是否正确\n")
                f.write(f"3. 关注得分相对较高的股票\n")
        logger.info(f"报告已保存到: {report_file.absolute()}")

        # 发送通知（除非指定 --no-notify）
        if not args.no_notify:
            logger.info("发送推送通知...")
            service.send_notification(
                results,
                title="巴菲特式价值投资筛选结果（自定义股票）",
                scope_info={
                    'total_markets': total_markets,
                    'a_stocks_count': a_stocks_count,
                    'us_stocks_count': us_stocks_count,
                    'total_count': len(stock_list)
                },
                all_stocks_analyzed=all_stocks_analyzed,
                all_results=all_results
            )
        else:
            logger.info("--no-notify 选项已指定，跳过推送通知")

        logger.info("")
        logger.info("=" * 60)
        logger.info("巴菲特筛选完成（自定义股票模式）")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"筛选过程出错: {e}", exc_info=True)
        return


if __name__ == "__main__":
    main()
