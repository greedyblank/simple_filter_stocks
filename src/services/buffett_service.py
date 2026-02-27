# -*- coding: utf-8 -*-
"""
===================================
巴菲特式价值投资筛选服务
===================================

职责：
1. 根据巴菲特选股原则筛选股票
2. 获取并分析财务数据
3. 获取股票详细信息（名称、行业、市值等）
4. 判断连续5年是否满足条件
5. 生成筛选报告
6. 推送符合条件的股票
"""

import logging
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass
import requests

from src.buffett_analyzer import (
    BuffettAnalyzer,
    FinancialMetrics,
    BuffettAnalysisResult,
    BuffettRating
)

logger = logging.getLogger(__name__)


@dataclass
class StockDetail:
    """股票详细信息"""
    code: str  # 股票代码
    name_cn: str = ""  # 中文名称
    name_en: str = ""  # 英文名称
    industry: str = ""  # 所属行业
    market_cap: float = 0.0  # 总市值（亿元）
    total_mv: float = 0.0  # 总市值（元，原始值）
    price: float = 0.0  # 现价
    pe_ratio: float = 0.0  # 市盈率
    pb_ratio: float = 0.0  # 市净率
    business_model: str = ""  # 商业模式
    website: str = ""  # 公司官网


@dataclass
class BuffettFilterConfig:
    """巴菲特筛选配置（仅3个硬性标准）"""
    # ========== 硬性筛选标准 ==========
    min_score: float = 75.0                    # 最低综合得分
    min_roe_5y: float = 15.0                   # 连续5年ROE最低要求
    max_debt_to_equity: float = 40.0           # 最高资产负债率40%
    max_interest_debt_to_ebitda: float = 3.0   # 最高有息负债/EBITDA比值
    min_ocf_to_net_income: float = 1.0         # 最低经营现金流/净利润比值（≥100%）

    # 最多返回结果数
    max_results: int = 10


class BuffettFilterService:
    """
    巴菲特选股服务

    功能：
    1. 批量筛选股票
    2. 单只股票深度分析
    3. 生成筛选报告
    4. 推送符合条件的股票
    """

    def __init__(self):
        """初始化服务"""
        self.analyzer = BuffettAnalyzer()
        self.fetcher = None
        self.yf_fetcher = None

    def _get_fetcher(self):
        """延迟加载数据获取器"""
        if self.fetcher is None:
            from data_provider.akshare_fetcher import AkshareFetcher
            self.fetcher = AkshareFetcher()
        return self.fetcher

    def _get_yfinance_fetcher(self):
        """延迟加载yfinance数据获取器"""
        if self.yf_fetcher is None:
            from data_provider.yfinance_fetcher import YfinanceFetcher
            self.yf_fetcher = YfinanceFetcher()
        return self.yf_fetcher

    def get_stock_detail(self, stock_code: str) -> StockDetail:
        """
        获取股票详细信息

        Args:
            stock_code: 股票代码

        Returns:
            StockDetail 股票详细信息
        """
        try:
            detail = StockDetail(code=stock_code)

            # 判断是否为美股
            if self._is_us_stock(stock_code):
                # 使用yfinance获取美股信息
                return self._get_us_stock_detail(stock_code)
            else:
                # 使用akshare获取A股信息
                return self._get_a_stock_detail(stock_code)

        except Exception as e:
            logger.error(f"[股票信息] 获取 {stock_code} 详情失败: {e}")
            return StockDetail(code=stock_code, name_cn=stock_code)

    def _get_a_stock_detail(self, stock_code: str) -> StockDetail:
        """获取A股股票详细信息"""
        try:
            import akshare as ak

            detail = StockDetail(code=stock_code)

            # 获取股票基本信息
            try:
                stock_info = ak.stock_individual_info_em(symbol=f"sh{stock_code}" if stock_code.startswith('6') else f"sz{stock_code}")
                if stock_info is not None and not stock_info.empty:
                    # 提取关键信息
                    if '股票简称' in stock_info.columns:
                        detail.name_cn = stock_info['股票简称'].values[0] if len(stock_info) > 0 else stock_code
                    # 更多信息可以从这里提取
            except:
                pass

            # 获取实时行情（包含市值、PE等）
            try:
                quote = self._get_fetcher().get_realtime_quote(stock_code)
                if quote:
                    detail.name_cn = quote.name if quote.name else stock_code
                    detail.price = quote.price if quote.price else 0.0
                    detail.pe_ratio = quote.pe_ratio if quote.pe_ratio else 0.0
                    detail.pb_ratio = quote.pb_ratio if quote.pb_ratio else 0.0
                    detail.total_mv = quote.total_mv if quote.total_mv else 0.0
                    detail.market_cap = quote.total_mv / 100000000 if quote.total_mv else 0.0  # 转为亿元
            except:
                pass

            # 行业映射（简化版）
            detail.industry = self._map_industry(stock_code)

            # 商业模式描述
            detail.business_model = self._get_business_model(stock_code)

            logger.debug(f"[股票信息-A股] {stock_code} - {detail.name_cn}, {detail.industry}, 市值{detail.market_cap:.0f}亿")
            return detail

        except Exception as e:
            logger.error(f"[股票信息-A股] 获取 {stock_code} 详情失败: {e}")
            return StockDetail(code=stock_code, name_cn=stock_code)

    def _get_us_stock_detail(self, stock_code: str) -> StockDetail:
        """获取美股股票详细信息"""
        try:
            yf_fetcher = self._get_yfinance_fetcher()
            stock_info = yf_fetcher.get_stock_info(stock_code)

            if not stock_info:
                return StockDetail(code=stock_code, name_cn=stock_code, name_en=stock_code)

            detail = StockDetail(
                code=stock_code,
                name_cn=stock_info.get('name', stock_code),  # 美股中文名使用英文名
                name_en=stock_info.get('name_en', stock_code),
                industry=stock_info.get('industry', '未知'),
                market_cap=stock_info.get('market_cap', 0.0),
                total_mv=stock_info.get('market_cap', 0.0) * 100000000,  # 转为元
                price=stock_info.get('price', 0.0),
                pe_ratio=stock_info.get('pe_ratio', 0.0),
                pb_ratio=stock_info.get('pb_ratio', 0.0),
                business_model=stock_info.get('business_summary', '')[:200] if stock_info.get('business_summary') else '',  # 截取前200字符
                website=stock_info.get('website', '')
            )

            logger.debug(f"[股票信息-美股] {stock_code} - {detail.name_en}, {detail.industry}, 市值{detail.market_cap:.0f}亿")
            return detail

        except Exception as e:
            logger.error(f"[股票信息-美股] 获取 {stock_code} 详情失败: {e}")
            return StockDetail(code=stock_code, name_cn=stock_code, name_en=stock_code)

    def _map_industry(self, stock_code: str) -> str:
        """股票代码到行业的映射（简化版）"""
        # 常见股票的行业映射
        industry_map = {
            '600519': '白酒', '000858': '白酒', '000568': '白酒',
            '600036': '银行', '601318': '银行', '601166': '银行',
            '000333': '家电', '002475': '电子',
            '600276': '医药', '000651': '医药',
            '600030': '食品', '000596': '食品',
        }
        return industry_map.get(stock_code, '其他')

    def _get_business_model(self, stock_code: str) -> str:
        """获取股票的商业模式描述"""
        business_models = {
            '600519': '高端白酒制造与销售，拥有强大的品牌护城河',
            '000858': '白酒制造与销售，知名品牌',
            '600036': '零售银行业务，拥有庞大的客户基础',
            '000333': '家用电器制造，品牌优势明显',
            '600276': '医疗器械制造，骨科龙头',
            '000651': '医疗器械制造，AI+医疗',
        }
        return business_models.get(stock_code, '传统制造业')

    def check_consecutive_5_years(
        self,
        stock_code: str,
        metrics: FinancialMetrics
    ) -> bool:
        """
        检查是否连续5年满足巴菲特标准

        Args:
            stock_code: 股票代码
            metrics: 当前财务指标

        Returns:
            True 表示连续5年满足条件
        """
        try:
            # 判断是否为美股
            if self._is_us_stock(stock_code):
                # 美股：使用 yfinance
                logger.info(f"[连续5年-美股] {stock_code} 使用 yfinance 检查历史ROE")
                yf_fetcher = self._get_yfinance_fetcher()
                return yf_fetcher.check_consecutive_5_years_roe(stock_code, min_roe=15.0)
            else:
                # A股：使用 akshare
                import akshare as ak

                # 获取历史财务数据
                df = ak.stock_financial_abstract(symbol=stock_code)

                if df is None or df.empty:
                    return False

                # 检查最近5年的ROE是否都 >= 15%
                roe_columns = [col for col in df.columns if col.startswith('20') and len(col) == 8 and col.endswith('1231')]
                roe_columns = sorted(roe_columns, reverse=True)[:5]  # 最近5年

                consecutive_years = 0
                for col in roe_columns:
                    import re
                    rows = df[df['指标'].str.contains(re.escape('净资产收益率(ROE)'), na=False, regex=True)]
                    if not rows.empty:
                        row = rows.iloc[0]
                        if col in row.index:
                            try:
                                roe = float(row[col])
                                if roe >= 15.0:
                                    consecutive_years += 1
                            except:
                                pass

                is_consecutive = consecutive_years >= 5
                logger.info(f"[连续5年-A股] {stock_code} 连续{consecutive_years}年满足ROE≥15%标准")

                return is_consecutive

        except Exception as e:
            logger.error(f"[连续5年] 检查 {stock_code} 失败: {e}")
            return False

    def analyze_stock(
        self,
        stock_code: str,
        stock_name: str = ""
    ) -> Optional[BuffettAnalysisResult]:
        """
        分析单只股票

        Args:
            stock_code: 股票代码
            stock_name: 股票名称（可选，会自动获取）

        Returns:
            BuffettAnalysisResult 分析结果
        """
        try:
            # 判断是否为美股代码
            is_us_stock = self._is_us_stock(stock_code)

            # 获取财务数据
            if is_us_stock:
                # 美股：使用 yfinance
                logger.info(f"[美股分析] {stock_code} 使用 yfinance 获取财务数据")
                yf_fetcher = self._get_yfinance_fetcher()
                financial_data = yf_fetcher.get_financial_metrics(stock_code)
            else:
                # A股：使用 akshare
                fetcher = self._get_fetcher()
                financial_data = fetcher.get_financial_metrics(stock_code)

            if financial_data is None:
                logger.warning(f"未获取到 {stock_code} 的财务数据")
                return None

            # 股票名称（如果未提供，尝试从财务数据获取）
            if not stock_name:
                if is_us_stock:
                    # 美股使用代码作为名称
                    stock_name = stock_code
                else:
                    stock_name = stock_code

            # 构建财务指标对象
            metrics = FinancialMetrics(
                roe=financial_data.get('roe', 0),
                roa=financial_data.get('roa', 0),
                gross_margin=financial_data.get('gross_margin', 0),
                net_margin=financial_data.get('net_margin', 0),
                operating_margin=financial_data.get('operating_margin', 0),
                revenue_growth=financial_data.get('revenue_growth', 0),
                profit_growth=financial_data.get('profit_growth', 0),
                eps_growth=financial_data.get('eps_growth', 0),
                debt_to_equity=financial_data.get('debt_to_equity', 0),
                current_ratio=financial_data.get('current_ratio', 0),
                quick_ratio=financial_data.get('quick_ratio', 0),
                pe_ratio=financial_data.get('pe_ratio', 0),
                pb_ratio=financial_data.get('pb_ratio', 0),
                asset_turnover=financial_data.get('asset_turnover', 0),
                inventory_turnover=financial_data.get('inventory_turnover', 0),
                # 现金流相关指标（巴菲特硬性标准）
                operating_cash_flow=financial_data.get('operating_cash_flow', 0),
                net_income=financial_data.get('net_income', 0),
                free_cash_flow=financial_data.get('free_cash_flow', 0),
                operating_cash_flow_to_net_income=financial_data.get('operating_cash_flow_to_net_income', 0),
            )

            # 检查连续5年ROE是否达标（仅A股，美股暂不支持）
            if not is_us_stock:
                fetcher = self._get_fetcher()
                consecutive_roe_pass, roe_history = fetcher.check_consecutive_roe(
                    stock_code,
                    min_roe=self.analyzer.MIN_ROE_5Y,
                    years=5
                )
                metrics.consecutive_5y_roe_above_15 = consecutive_roe_pass
                metrics.roe_history = roe_history
            else:
                # 美股暂时使用当前ROE判断（后续可以扩展yfinance获取历史数据）
                metrics.consecutive_5y_roe_above_15 = metrics.roe >= self.analyzer.MIN_ROE_5Y
                metrics.roe_history = {}

            # 执行分析
            result = self.analyzer.analyze(stock_code, stock_name, metrics=metrics)

            market_type = "美股" if is_us_stock else "A股"
            logger.info(f"[巴菲特分析-{market_type}] {stock_code} {stock_name} - "
                       f"评级: {result.rating.value}, 得分: {result.overall_score:.1f}")

            return result

        except Exception as e:
            logger.error(f"分析股票 {stock_code} 失败: {e}", exc_info=True)
            return None

    def _is_us_stock(self, stock_code: str) -> bool:
        """判断是否为美股代码"""
        # 美股代码：1-5个大写字母
        import re
        code = stock_code.strip().upper()
        return bool(re.match(r'^[A-Z]{1,5}(\.[A-Z])?$', code))

    def _enhance_with_ai_analysis(self, results: List[BuffettAnalysisResult]) -> None:
        """
        为筛选结果添加AI增强分析（舆情、风险、利好、买点等）

        Args:
            results: 符合条件的股票列表（会原地修改）
        """
        try:
            from src.analyzer import StockAnalyzer
            from datetime import datetime

            analyzer = StockAnalyzer()

            for i, result in enumerate(results, 1):
                try:
                    logger.info(f"[AI增强] {i}/{len(results)} 分析 {result.code}...")

                    # 调用AI分析器获取深度分析
                    ai_result = analyzer.analyze_stock(
                        stock_code=result.code,
                        stock_name=result.name,
                        enable_search=True,  # 启用联网搜索获取新闻
                        detailed_mode=True   # 详细模式
                    )

                    if ai_result and ai_result.success:
                        # 将AI分析结果填充到BuffettAnalysisResult
                        result.news_summary = ai_result.news_summary or ""
                        result.market_sentiment = ai_result.market_sentiment or ""
                        result.hot_topics = ai_result.hot_topics or ""

                        result.risk_warning = ai_result.risk_warning or ""
                        result.risk_alerts = ai_result.get_risk_alerts() or []
                        result.concerns_detailed = result.concerns or []

                        result.positive_catalysts = ai_result.company_highlights or ""
                        result.growth_drivers = ai_result.sector_position or ""
                        result.competitive_advantages = ai_result.fundamental_analysis or ""

                        result.sniper_points = ai_result.get_sniper_points() or {}
                        result.entry_strategy = ai_result.trend_analysis or ""
                        result.operation_advice = ai_result.operation_advice or ""
                        result.confidence_level = ai_result.confidence_level or "中"
                        result.action_checklist = ai_result.get_checklist() or []

                        # 技术面信息
                        result.technical_signals = ai_result.technical_analysis or ""
                        result.support_resistance = ai_result.trend_analysis or ""

                        # 记录分析时间和状态
                        result.ai_analyzed = True
                        result.analysis_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                        logger.info(f"✓ {result.code} AI分析完成")
                    else:
                        logger.warning(f"✗ {result.code} AI分析失败")
                        result.ai_analyzed = False

                except Exception as e:
                    logger.error(f"✗ {result.code} AI分析异常: {e}")
                    result.ai_analyzed = False

        except Exception as e:
            logger.error(f"[AI增强] 批量AI分析失败: {e}")

    def filter_stocks(
        self,
        stock_list: List,
        config: Optional[BuffettFilterConfig] = None
    ) -> tuple[List[BuffettAnalysisResult], List[Dict], List[BuffettAnalysisResult]]:
        """
        批量筛选股票（含AI增强分析）

        Args:
            stock_list: 股票列表（可以是代码列表或字典列表）
                       - 代码列表: ['600519', 'AAPL', ...]
                       - 字典列表: [{'code': '600519', 'name': '贵州茅台'}, ...]
            config: 筛选配置

        Returns:
            (符合条件的股票列表, 所有分析过的股票记录列表, 所有分析结果按得分排序)
            - 符合条件的股票按得分降序排列
            - 股票记录格式: [{'code': '代码', 'name': '名称', 'market': 'A股/美股', 'score': 得分}, ...]
            - 所有分析结果: 包含不符合条件的，按得分降序排列
        """
        if config is None:
            config = BuffettFilterConfig()

        results = []
        all_results = []  # 记录所有分析结果（包括不符合条件的）
        all_stocks_analyzed = []  # 记录所有分析过的股票
        total = len(stock_list)

        logger.info(f"[巴菲特筛选] 开始批量筛选 {total} 只股票...")

        for i, stock in enumerate(stock_list, 1):
            # 兼容两种格式：字符串（代码）或字典（代码+名称）
            if isinstance(stock, str):
                code = stock
                stock_name = None
            elif isinstance(stock, dict):
                code = stock['code']
                stock_name = stock.get('name', None)
            else:
                logger.warning(f"跳过无效的股票数据: {stock}")
                continue

            # 如果没有提供名称，尝试获取
            if not stock_name:
                stock_detail = self.get_stock_detail(code)
                stock_name = stock_detail.name_cn if stock_detail else code
            else:
                # 如果提供了名称，也要获取完整信息（用于获取市值、PE等）
                stock_detail = self.get_stock_detail(code)

            market = "美股" if self._is_us_stock(code) else "A股"

            logger.info(f"[进度] {i}/{total} 分析 {code} - {stock_name} ({market})...")

            result = self.analyze_stock(code, stock_name)
            if result is not None:
                # 记录所有分析过的股票
                stock_record = {
                    'code': code,
                    'name': stock_name or code,  # 确保 name 非空
                    'market': market,
                    'score': result.overall_score
                }
                # 美股额外保存英文名
                if market == "美股" and stock_detail:
                    stock_record['name_en'] = stock_detail.name_en or stock_detail.name_cn or code
                all_stocks_analyzed.append(stock_record)

                # 记录所有分析结果
                all_results.append(result)

                # 检查是否符合筛选条件
                if self._meets_criteria(result, config):
                    results.append(result)
                    logger.info(f"✓ {code} 符合条件: {result.rating.value} ({result.overall_score:.1f}分)")
                else:
                    logger.info(f"✗ {code} 不符合条件: {result.rating.value} ({result.overall_score:.1f}分)")

        # 按得分降序排序
        all_results.sort(key=lambda x: x.overall_score, reverse=True)
        results.sort(key=lambda x: x.overall_score, reverse=True)

        # 限制结果数量
        if config.max_results > 0:
            results = results[:config.max_results]

        logger.info(f"[巴菲特筛选] 筛选完成，找到 {len(results)} 只符合条件的股票")

        # 为符合条件的股票添加AI增强分析
        if results:
            logger.info(f"[AI增强] 开始为 {len(results)} 只股票获取深度分析...")
            self._enhance_with_ai_analysis(results)

        return results, all_stocks_analyzed, all_results

    def _is_us_stock(self, code: str) -> bool:
        """判断是否为美股"""
        import re
        code_upper = code.strip().upper()
        return bool(re.match(r'^[A-Z]{1,5}(\.[A-Z])?$', code_upper))

    def _meets_criteria(
        self,
        result: BuffettAnalysisResult,
        config: BuffettFilterConfig
    ) -> bool:
        """
        检查股票是否符合筛选条件

        硬性筛选标准（仅3条）：
        1. 连续5年ROE ≥ 15%
        2. 资产负债率 ≤ 40% 或 有息负债/EBITDA < 3
        3. 经营活动现金流净额 ≥ 净利润，且自由现金流为正

        其他指标仅作为参考，在推送结果中展示

        Args:
            result: 分析结果
            config: 筛选配置

        Returns:
            True 表示符合条件
        """
        # ========== 硬性标准1：连续5年ROE ≥ 15% ==========
        # 检查当前ROE
        if result.metrics.roe < config.min_roe_5y:
            return False
        # 检查连续5年标记
        if not result.metrics.consecutive_5y_roe_above_15:
            return False

        # ========== 硬性标准2：资产负债率 ≤ 40% 或 有息负债/EBITDA < 3 ==========
        debt_check_passed = False

        # 检查资产负债率
        if result.metrics.debt_to_equity <= config.max_debt_to_equity:
            debt_check_passed = True

        # 如果资产负债率不满足，检查有息负债/EBITDA
        if not debt_check_passed:
            if result.metrics.interest_bearing_debt_to_ebitda > 0:
                if result.metrics.interest_bearing_debt_to_ebitda < config.max_interest_debt_to_ebitda:
                    debt_check_passed = True

        if not debt_check_passed:
            return False

        # ========== 硬性标准3：经营活动现金流 ≥ 净利润，且自由现金流为正 ==========
        # 检查经营现金流/净利润比值（需要≥100%）
        if result.metrics.operating_cash_flow_to_net_income < config.min_ocf_to_net_income:
            return False

        # 检查自由现金流为正
        if result.metrics.free_cash_flow <= 0:
            return False

        return True

    def generate_report(
        self,
        results: List[BuffettAnalysisResult],
        title: str = "巴菲特式价值投资筛选报告"
    ) -> str:
        """
        生成筛选报告

        Args:
            results: 筛选结果列表
            title: 报告标题

        Returns:
            格式化的报告文本
        """
        if not results:
            return f"=== {title} ===\n\n未找到符合条件的股票。\n"

        lines = [
            f"=== {title} ===",
            f"",
            f"筛选时间: {self._get_current_time()}",
            f"筛选数量: {len(results)} 只",
            f"",
            f"筛选标准:",
            f"- 最低得分: {BuffettFilterConfig().min_score} 分",
            f"- 最低ROE: {BuffettFilterConfig().min_roe}%",
            f"- 最低毛利率: {BuffettFilterConfig().min_gross_margin}%",
            f"- 最高资产负债率: {BuffettFilterConfig().max_debt_to_equity}%",
            f"",
            f"{'=' * 60}",
            f"",
        ]

        for i, result in enumerate(results, 1):
            lines.append(f"[{i}] {result.code} {result.name}")
            lines.append(f"    综合评级: {result.rating.value} ({result.overall_score:.1f}分)")
            lines.append(f"    当前价格: {result.current_price:.2f}元")
            lines.append(f"    内在价值: {result.intrinsic_value:.2f}元")
            lines.append(f"    安全边际: {result.margin_of_safety:+.1f}%")
            lines.append(f"    ROE: {result.metrics.roe:.1f}%")
            lines.append(f"    毛利率: {result.metrics.gross_margin:.1f}%")
            lines.append(f"    净利率: {result.metrics.net_margin:.1f}%")
            lines.append(f"    资产负债率: {result.metrics.debt_to_equity:.1f}%")
            lines.append(f"    PE: {result.metrics.pe_ratio:.1f}")
            lines.append(f"    PB: {result.metrics.pb_ratio:.1f}")
            lines.append(f"    护城河: {'有' if result.has_moat else '无'}")

            if result.buy_reasons:
                lines.append(f"    买入理由: {result.buy_reasons[0]}")

            lines.append(f"")

        # 添加汇总统计
        lines.extend(self._generate_summary(results))

        return "\n".join(lines)

    def _generate_summary(self, results: List[BuffettAnalysisResult]) -> List[str]:
        """生成汇总统计"""
        lines = [
            f"{'=' * 60}",
            f"",
            f"📊 汇总统计",
            f"",
        ]

        if not results:
            return lines

        # 评级分布
        rating_dist = {}
        for r in results:
            rating_dist[r.rating.value] = rating_dist.get(r.rating.value, 0) + 1

        lines.append(f"评级分布:")
        for rating, count in sorted(rating_dist.items(), key=lambda x: x[1], reverse=True):
            lines.append(f"  - {rating}: {count} 只")

        lines.append(f"")

        # 平均指标
        avg_score = sum(r.overall_score for r in results) / len(results)
        avg_roe = sum(r.metrics.roe for r in results) / len(results)
        avg_margin = sum(r.metrics.gross_margin for r in results) / len(results)
        avg_debt = sum(r.metrics.debt_to_equity for r in results) / len(results)

        lines.append(f"平均指标:")
        lines.append(f"  - 平均得分: {avg_score:.1f} 分")
        lines.append(f"  - 平均ROE: {avg_roe:.1f}%")
        lines.append(f"  - 平均毛利率: {avg_margin:.1f}%")
        lines.append(f"  - 平均资产负债率: {avg_debt:.1f}%")

        # 护城河统计
        moat_count = sum(1 for r in results if r.has_moat)
        lines.append(f"  - 有护城河: {moat_count} 只 ({moat_count/len(results)*100:.1f}%)")

        return lines

    def _get_current_time(self) -> str:
        """获取当前时间字符串"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def send_notification(
        self,
        results: List[BuffettAnalysisResult],
        title: str = "巴菲特式价值投资筛选结果",
        scope_info: Optional[Dict[str, int]] = None,
        all_stocks_analyzed: Optional[List[Dict]] = None,
        all_results: Optional[List[BuffettAnalysisResult]] = None
    ) -> bool:
        """
        发送筛选结果通知

        Args:
            results: 筛选结果（可以为空，空时也会推送摘要）
            title: 通知标题
            scope_info: 筛选范围统计信息
            all_stocks_analyzed: 所有分析过的股票记录 [{'code': '', 'name': '', 'market': '', 'score': 得分}, ...]
            all_results: 所有分析结果（包括不符合条件的），按得分排序

        Returns:
            是否发送成功
        """
        try:
            # 使用通知服务发送
            from src.notification import get_notification_service

            notification_service = get_notification_service()

            # 构建消息（Markdown格式）
            message = f"# {title}\n\n"

            # 添加筛选范围统计
            if scope_info:
                message += f"## 📊 筛选范围\n\n"
                message += f"- **市场**: A股 + 美股\n"
                message += f"- **A股数量**: {scope_info.get('a_stocks_count', 0)} 只\n"
                message += f"- **美股数量**: {scope_info.get('us_stocks_count', 0)} 只\n"
                message += f"- **总筛选数量**: {scope_info.get('total_count', 0)} 只\n"
                message += f"- **符合条件**: {len(results)} 只\n"
                if scope_info.get('total_count', 0) > 0:
                    message += f"- **通过率**: {len(results) / scope_info.get('total_count', 1) * 100:.2f}%\n"
                message += "\n---\n\n"

            # 添加筛选股票列表记录
            if all_stocks_analyzed:
                message += f"## 📋 本次筛选股票列表\n\n"

                # 按市场分组
                a_stocks = [s for s in all_stocks_analyzed if s.get('market') == 'A股']
                us_stocks = [s for s in all_stocks_analyzed if s.get('market') == '美股']

                if a_stocks:
                    message += f"### A股 ({len(a_stocks)}只)\n\n"
                    for stock in a_stocks[:50]:  # 限制显示数量
                        stock_name = stock.get('name') or stock['code']
                        message += f"- {stock['code']} - {stock_name}\n"
                    if len(a_stocks) > 50:
                        message += f"... (还有{len(a_stocks) - 50}只)\n"
                    message += "\n"

                if us_stocks:
                    message += f"### 美股 ({len(us_stocks)}只)\n\n"
                    for stock in us_stocks[:50]:
                        # 美股同时显示代码和英文名
                        stock_name = stock.get('name') or stock.get('name_en') or stock['code']
                        message += f"- {stock['code']} - {stock_name}\n"
                    if len(us_stocks) > 50:
                        message += f"... (还有{len(us_stocks) - 50}只)\n"
                    message += "\n"

                message += "---\n\n"

            # 如果没有符合标准的股票，推送摘要信息
            if not results:
                message += f"## ⭐ 筛选结果\n\n"
                message += f"❌ 未找到符合严格巴菲特标准的股票\n\n"
                message += f"### 📝 说明\n\n"
                message += f"巴菲特筛选标准（仅3条硬性标准）：\n"
                message += f"1. 连续5年ROE ≥ {self.analyzer.MIN_ROE_5Y}%\n"
                message += f"2. 资产负债率 ≤ {self.analyzer.MAX_DEBT_TO_EQUITY}% 或 有息负债/EBITDA < {self.analyzer.MAX_INTEREST_DEBT_TO_EBITDA}\n"
                message += f"3. 经营现金流 ≥ 净利润（≥{self.analyzer.MIN_OCF_TO_NET_INCOME * 100:.0f}%），且自由现金流为正\n\n"
                message += f"其他指标（毛利率、净利率、PE、PB等）仅作参考，在推送结果中展示\n\n"

                # ========== 添加评分较高的股票推荐 ==========
                if all_results and len(all_results) > 0:
                    message += f"### 🏆 评分较高的股票（TOP 5）\n\n"
                    top_stocks = all_results[:5]  # 取前5名
                    for i, stock in enumerate(top_stocks, 1):
                        # 从 all_stocks_analyzed 中查找市场信息
                        market_info = next((s for s in (all_stocks_analyzed or []) if s['code'] == stock.code), None)
                        market = market_info['market'] if market_info else "未知"

                        # 获取股票详细信息（用于显示总市值、PE、PB等）
                        detail = self.get_stock_detail(stock.code)

                        message += f"**{i}. {stock.code} - {stock.name}** ({market})\n\n"

                        # 基本信息
                        message += f"📌 **基本信息**\n\n"
                        message += f"- **综合评分**: {stock.overall_score:.1f} 分\n"
                        message += f"- **评级**: {stock.rating.value}\n"
                        message += f"- **所属行业**: {detail.industry}\n"

                        # 总市值（亿元）
                        total_mv_yi = detail.total_mv / 1e8 if detail.total_mv else 0
                        message += f"- **总市值**: {total_mv_yi:.2f} 亿元\n"

                        # 股本（亿股）= 总市值 / 现价 / 100
                        if detail.price and detail.price > 0 and detail.total_mv and detail.total_mv > 0:
                            shares_yi = detail.total_mv / detail.price / 1e8
                            message += f"- **总股本**: {shares_yi:.2f} 亿股\n"

                        # 现价
                        message += f"- **现价**: ¥{detail.price:.2f}\n"

                        # 估值指标
                        pe_str = f"{detail.pe_ratio:.1f}" if detail.pe_ratio and detail.pe_ratio > 0 else "N/A"
                        pb_str = f"{detail.pb_ratio:.1f}" if detail.pb_ratio and detail.pb_ratio > 0 else "N/A"
                        message += f"- **PE**: {pe_str}\n"
                        message += f"- **PB**: {pb_str}\n"

                        message += "\n"

                        # ========== 硬性标准1: ROE ==========
                        message += f"- **ROE**: {stock.metrics.roe:.1f}% (标准: ≥{self.analyzer.MIN_ROE_5Y}%)"
                        if stock.metrics.roe < self.analyzer.MIN_ROE_5Y:
                            message += " ❌"
                        message += "\n"

                        # 显示5年ROE历史
                        if stock.metrics.roe_history:
                            roe_history_str = ', '.join([
                                f"{y}:{v:.1f}%" for y, v in sorted(stock.metrics.roe_history.items(), reverse=True)
                            ])
                            message += f"  - 5年ROE: {roe_history_str}\n"
                            consecutive_status = '✅ 通过' if stock.metrics.consecutive_5y_roe_above_15 else '❌ 未通过'
                            message += f"  - 连续5年≥15%: {consecutive_status}\n"

                        # ========== 硬性标准2: 负债 ==========
                        debt_status = '✅' if stock.metrics.debt_to_equity <= self.analyzer.MAX_DEBT_TO_EQUITY else '❌'
                        message += f"- **资产负债率**: {stock.metrics.debt_to_equity:.1f}% (标准: ≤{self.analyzer.MAX_DEBT_TO_EQUITY}%) {debt_status}\n"
                        if stock.metrics.interest_bearing_debt_to_ebitda > 0:
                            interest_debt_status = '✅' if stock.metrics.interest_bearing_debt_to_ebitda < self.analyzer.MAX_INTEREST_DEBT_TO_EBITDA else '❌'
                            message += f"  - 有息负债/EBITDA: {stock.metrics.interest_bearing_debt_to_ebitda:.2f} (标准: <{self.analyzer.MAX_INTEREST_DEBT_TO_EBITDA}) {interest_debt_status}\n"

                        # ========== 硬性标准3: 现金流 ==========
                        ocf_ratio = stock.metrics.operating_cash_flow_to_net_income
                        ocf_status = '✅' if ocf_ratio >= self.analyzer.MIN_OCF_TO_NET_INCOME else '❌'
                        fcf_pass = stock.metrics.free_cash_flow > 0
                        fcf_status = '✅' if fcf_pass else '❌'
                        message += f"- **经营现金流/净利润**: {ocf_ratio:.2f} (标准: ≥{self.analyzer.MIN_OCF_TO_NET_INCOME}) {ocf_status}\n"
                        # 格式化现金流金额（总额）
                        def format_money(value):
                            if abs(value) >= 1e8:
                                return f"{value/1e8:.2f}亿"
                            elif abs(value) >= 1e4:
                                return f"{value/1e4:.2f}万"
                            else:
                                return f"{value:.2f}"
                        message += f"  - 经营现金流: {format_money(stock.metrics.operating_cash_flow)}\n"
                        message += f"  - 净利润: {format_money(stock.metrics.net_income)}\n"
                        # 自由现金流显示为每股数据（单位：元/股）
                        fcf_per_share = stock.metrics.free_cash_flow
                        message += f"  - 每股自由现金流: {fcf_per_share:.2f}元/股 {fcf_status}\n"

                        # 参考指标
                        message += f"- **毛利率**: {stock.metrics.gross_margin:.1f}%\n"
                        message += f"- **净利率**: {stock.metrics.net_margin:.1f}%\n"

                        # 显示未通过的原因
                        failed_reasons = []
                        if stock.metrics.roe < self.analyzer.MIN_ROE_5Y or not stock.metrics.consecutive_5y_roe_above_15:
                            if not stock.metrics.consecutive_5y_roe_above_15:
                                failed_reasons.append(f"连续5年ROE未达标")
                            else:
                                failed_reasons.append(f"当前ROE未达标({stock.metrics.roe:.1f}%)")
                        if stock.metrics.debt_to_equity > self.analyzer.MAX_DEBT_TO_EQUITY:
                            if stock.metrics.interest_bearing_debt_to_ebitda > 0:
                                if stock.metrics.interest_bearing_debt_to_ebitda >= self.analyzer.MAX_INTEREST_DEBT_TO_EBITDA:
                                    failed_reasons.append(f"负债率过高")
                            else:
                                failed_reasons.append(f"负债率过高({stock.metrics.debt_to_equity:.1f}%)")
                        if stock.metrics.operating_cash_flow_to_net_income < self.analyzer.MIN_OCF_TO_NET_INCOME:
                            failed_reasons.append(f"现金流不足({stock.metrics.operating_cash_flow_to_net_income:.2f})")
                        if stock.metrics.free_cash_flow <= 0:
                            failed_reasons.append(f"自由现金流为负")

                        if failed_reasons:
                            message += f"- ❌ 未通过: {'、'.join(failed_reasons)}\n"

                        message += "\n"
                        # 分隔线
                        message += "---\n\n"

                message += f"### 💡 建议\n\n"
                message += f"1. 适当降低筛选标准\n"
                message += f"2. 扩大筛选样本范围\n"
                message += f"3. 关注得分相对较高的优质个股\n\n"
            else:
                message += f"## ⭐ 筛选结果\n\n"

                for i, result in enumerate(results, 1):
                    # 获取股票详细信息
                    detail = self.get_stock_detail(result.code)

                    message += f"### [{i}] {result.code} - {detail.name_cn}\n\n"

                    # 基本信息
                    message += f"📌 **基本信息**\n\n"
                    message += f"- **代码**: {result.code}\n"
                    if detail.name_en:
                        message += f"- **英文名**: {detail.name_en}\n"
                    message += f"- **所属行业**: {detail.industry}\n"

                    # 总市值（亿元）
                    total_mv_yi = detail.total_mv / 1e8 if detail.total_mv else 0
                    message += f"- **总市值**: {total_mv_yi:.2f} 亿元\n"

                    # 股本（亿股）= 总市值 / 现价 / 100
                    if detail.price and detail.price > 0 and detail.total_mv and detail.total_mv > 0:
                        shares_yi = detail.total_mv / detail.price / 1e8
                        message += f"- **总股本**: {shares_yi:.2f} 亿股\n"

                    # 现价
                    message += f"- **现价**: ¥{detail.price:.2f}\n"

                    # 估值指标
                    pe_str = f"{detail.pe_ratio:.1f}" if detail.pe_ratio and detail.pe_ratio > 0 else "N/A"
                    pb_str = f"{detail.pb_ratio:.1f}" if detail.pb_ratio and detail.pb_ratio > 0 else "N/A"
                    message += f"- **PE**: {pe_str}\n"
                    message += f"- **PB**: {pb_str}\n"

                    # 每股自由现金流
                    fcf_per_share = result.metrics.free_cash_flow
                    fcf_status = "✅ 正" if fcf_per_share > 0 else "❌ 负/零"
                    message += f"- **每股自由现金流**: {fcf_per_share:.2f}元/股 {fcf_status}\n\n"

                    # 分隔线
                    message += "---\n\n"

                    # ========== 硬性标准检查结果 ==========
                    message += f"✅ **硬性标准检查**\n\n"

                    # 1. 连续5年ROE检查（显示历史数据）
                    roe_status = '✅ 通过' if result.metrics.consecutive_5y_roe_above_15 else '❌ 未通过'
                    message += f"**1. 连续5年ROE ≥ {self.analyzer.MIN_ROE_5Y}%**: {roe_status}\n"
                    if result.metrics.roe_history:
                        roe_history_str = ', '.join([
                            f"{y}:{v:.1f}%" for y, v in sorted(result.metrics.roe_history.items(), reverse=True)
                        ])
                        message += f"   - 历史ROE: {roe_history_str}\n"
                    else:
                        message += f"   - 当前ROE: {result.metrics.roe:.1f}%\n"

                    # 2. 负债检查（显示详细数据）
                    debt_status = "✅ 通过"
                    if result.metrics.debt_to_equity > self.analyzer.MAX_DEBT_TO_EQUITY:
                        if result.metrics.interest_bearing_debt_to_ebitda > 0 and result.metrics.interest_bearing_debt_to_ebitda < self.analyzer.MAX_INTEREST_DEBT_TO_EBITDA:
                            debt_status = "✅ 通过"
                        else:
                            debt_status = "❌ 未通过"
                    message += f"**2. 负债检查**: {debt_status}\n"
                    message += f"   - 资产负债率: {result.metrics.debt_to_equity:.1f}% (标准: ≤{self.analyzer.MAX_DEBT_TO_EQUITY}%)\n"
                    if result.metrics.interest_bearing_debt_to_ebitda > 0:
                        message += f"   - 有息负债/EBITDA: {result.metrics.interest_bearing_debt_to_ebitda:.2f} (标准: <{self.analyzer.MAX_INTEREST_DEBT_TO_EBITDA})\n"

                    # 3. 现金流检查（显示详细数据）
                    ocf_pass = result.metrics.operating_cash_flow_to_net_income >= self.analyzer.MIN_OCF_TO_NET_INCOME
                    fcf_pass = result.metrics.free_cash_flow > 0
                    cash_flow_status = "✅ 通过" if (ocf_pass and fcf_pass) else "❌ 未通过"
                    message += f"**3. 现金流检查**: {cash_flow_status}\n"
                    # 格式化大数字（亿元）
                    def format_money(value):
                        if abs(value) >= 1e8:
                            return f"{value/1e8:.2f}亿"
                        elif abs(value) >= 1e4:
                            return f"{value/1e4:.2f}万"
                        else:
                            return f"{value:.2f}"
                    message += f"   - 经营现金流: {format_money(result.metrics.operating_cash_flow)}\n"
                    message += f"   - 净利润: {format_money(result.metrics.net_income)}\n"
                    ocf_ratio_str = f"{result.metrics.operating_cash_flow_to_net_income:.2f}" if result.metrics.operating_cash_flow_to_net_income else "N/A"
                    ocf_status = "✅" if ocf_pass else "❌"
                    message += f"   - 经营现金流/净利润: {ocf_ratio_str} {ocf_status} (标准: ≥{self.analyzer.MIN_OCF_TO_NET_INCOME:.0f})\n\n"

                    # ========== 参考指标 ==========
                    message += f"📊 **参考指标**\n\n"
                    message += f"- **ROE**: {result.metrics.roe:.1f}%\n"
                    message += f"- **毛利率**: {result.metrics.gross_margin:.1f}%\n"
                    message += f"- **净利率**: {result.metrics.net_margin:.1f}%\n"
                    message += f"- **资产负债率**: {result.metrics.debt_to_equity:.1f}%\n"
                    message += f"- **市盈率(PE)**: {detail.pe_ratio:.1f}\n"
                    message += f"- **市净率(PB)**: {detail.pb_ratio:.1f}\n\n"

                    # 评级和护城河
                    message += f"🏆 **评级**: {result.rating.value} ({result.overall_score:.1f}/100分)\n\n"

                    # 护城河类型
                    if result.has_moat and result.moat_types:
                        moat_types_str = "、".join([m.value for m in result.moat_types])
                        message += f"🏰 **护城河**: {moat_types_str}\n\n"

                    # ========== AI增强信息 ==========
                    if result.ai_analyzed:
                        # 操作建议
                        if result.operation_advice:
                            message += f"🎯 **操作建议**: {result.operation_advice}"
                            if result.confidence_level != "中":
                                message += f" (置信度: {result.confidence_level})"
                            message += "\n\n"

                        # 利好催化剂
                        if result.positive_catalysts:
                            message += f"📈 **利好因素**: {result.positive_catalysts[:200]}\n\n"

                        # 增长驱动力
                        if result.growth_drivers:
                            message += f"🚀 **增长驱动**: {result.growth_drivers[:200]}\n\n"

                        # 竞争优势
                        if result.competitive_advantages:
                            message += f"💪 **竞争优势**: {result.competitive_advantages[:200]}\n\n"

                        # 狙击点位/入场策略
                        if result.sniper_points or result.entry_strategy:
                            message += f"🎯 **买入点位**:\n\n"
                            if result.sniper_points:
                                for key, value in result.sniper_points.items():
                                    if value:
                                        message += f"  - {key}: {value}\n"
                            if result.entry_strategy:
                                message += f"  - 策略: {result.entry_strategy[:200]}\n"
                            message += "\n"

                        # 行动检查清单
                        if result.action_checklist:
                            message += f"✅ **行动清单**:\n\n"
                            for item in result.action_checklist[:5]:
                                message += f"  - {item}\n"
                            message += "\n"

                        # 风险提示
                        if result.risk_warning or result.risk_alerts:
                            message += f"⚠️ **风险提示**:\n\n"
                            if result.risk_warning:
                                message += f"{result.risk_warning[:200]}\n\n"
                            if result.risk_alerts:
                                for alert in result.risk_alerts[:3]:
                                    message += f"  - {alert}\n"
                            message += "\n"

                        # 市场情绪和热点
                        if result.market_sentiment or result.hot_topics:
                            message += f"📰 **舆情**:\n\n"
                            if result.market_sentiment:
                                message += f"  - 市场情绪: {result.market_sentiment[:100]}\n"
                            if result.hot_topics:
                                message += f"  - 热点: {result.hot_topics[:100]}\n"
                            message += "\n"

                        # 新闻摘要
                        if result.news_summary:
                            message += f"📰 **新闻摘要**: {result.news_summary[:300]}\n\n"

                    # 传统信息（商业模式、买入理由）
                    if detail.business_model:
                        message += f"💼 **商业模式**: {detail.business_model}\n\n"

                    if result.buy_reasons:
                        message += f"💡 **买入理由**: {result.buy_reasons[0]}\n\n"

                    # 连续5年满足条件（如果有数据）
                    consecutive_5y = self.check_consecutive_5_years(result.code, result.metrics)
                    message += f"📈 **连续5年达标**: {'✅ 是' if consecutive_5y else '❌ 否'}\n\n"

                    message += "---\n\n"

            message += f"\n📄 详细报告已保存至 `buffett_filter_report.txt`\n"

            # 发送到企业微信
            wechat_success = notification_service.send_to_wechat(message)

            # 发送到飞书
            feishu_success = notification_service.send_to_feishu(message)

            # 只要有任一渠道成功就算成功
            overall_success = wechat_success or feishu_success

            if overall_success:
                logger.info(f"[通知推送] 巴菲特筛选结果已发送")
                logger.info(f"  - 企业微信: {'✅ 成功' if wechat_success else '❌ 失败'}")
                logger.info(f"  - 飞书: {'✅ 成功' if feishu_success else '❌ 失败'}")
            else:
                logger.warning(f"[通知推送] 所有渠道发送失败")

            return overall_success

        except Exception as e:
            logger.error(f"[通知推送] 发送失败: {e}", exc_info=True)
            return False


def create_buffett_service() -> BuffettFilterService:
    """工厂函数：创建巴菲特筛选服务"""
    return BuffettFilterService()


# 便捷函数
def filter_stocks(
    stock_list: List[str],
    config: Optional[BuffettFilterConfig] = None
) -> tuple[List[BuffettAnalysisResult], List[Dict[str, str]]]:
    """
    便捷函数：批量筛选股票

    Args:
        stock_list: 股票代码列表
        config: 筛选配置

    Returns:
        (符合条件的股票列表, 所有分析过的股票记录列表)
    """
    service = create_buffett_service()
    return service.filter_stocks(stock_list, config)


def analyze_stock(stock_code: str, stock_name: str = "") -> Optional[BuffettAnalysisResult]:
    """
    便捷函数：分析单只股票

    Args:
        stock_code: 股票代码
        stock_name: 股票名称

    Returns:
        分析结果
    """
    service = create_buffett_service()
    return service.analyze_stock(stock_code, stock_name)


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    service = create_buffett_service()

    # 测试单只股票分析
    print("=" * 60)
    print("测试单只股票分析")
    print("=" * 60)

    result = service.analyze_stock("600519", "贵州茅台")
    if result:
        print(service.analyzer.format_analysis(result))

    # 测试批量筛选
    print("\n" + "=" * 60)
    print("测试批量筛选")
    print("=" * 60)

    test_stocks = ["600519", "000858", "600036", "000333", "002475"]
    results = service.filter_stocks(test_stocks)

    print(service.generate_report(results))
