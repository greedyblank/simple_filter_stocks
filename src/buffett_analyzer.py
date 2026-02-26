# -*- coding: utf-8 -*-
"""
===================================
巴菲特式价值投资筛选器
===================================

基于沃伦·巴菲特的价值投资理念设计：

核心原则：
1. 护城河 - 持久竞争优势
2. 优秀管理层 - 诚信和能力
3. 财务健康 - 低负债、高ROE
4. 盈利稳定 - 持续增长
5. 合理价格 - 安全边际

筛选指标：
定量指标：
- ROE ≥ 15%（连续5年）
- 毛利率 ≥ 40%
- 净利率 ≥ 15%
- 资产负债率 < 50%
- 自由现金流 > 0
- PE < 25
- PB < 3
- PEG < 1.5

定性评估：
- 商业模式可理解
- 经济护城河
- 管理层质量
"""

import logging
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List, Tuple
from enum import Enum

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


class BuffettRating(Enum):
    """巴菲特评级"""
    EXCELLENT = "优秀"      # 90分以上，强烈推荐
    GOOD = "良好"          # 75-89分，可关注
    AVERAGE = "一般"       # 60-74分，一般
    POOR = "较差"          # 40-59分，不建议
    TERRIBLE = "很差"      # 40分以下，远离


class MoatType(Enum):
    """护城河类型"""
    BRAND = "品牌优势"
    COST = "成本优势"
    NETWORK = "网络效应"
    SWITCHING = "转换成本"
    SCALE = "规模优势"
    LICENSE = "专利/牌照"
    UNKNOWN = "未知"


@dataclass
class FinancialMetrics:
    """财务指标"""
    # 盈利能力
    roe: float = 0.0                    # 净资产收益率
    roa: float = 0.0                    # 总资产收益率
    gross_margin: float = 0.0           # 毛利率
    net_margin: float = 0.0             # 净利率
    operating_margin: float = 0.0       # 营业利润率

    # 成长能力
    revenue_growth: float = 0.0         # 营收增长率
    profit_growth: float = 0.0          # 利润增长率
    eps_growth: float = 0.0             # EPS增长率

    # 财务健康
    debt_to_equity: float = 0.0         # 资产负债率
    current_ratio: float = 0.0          # 流动比率
    quick_ratio: float = 0.0            # 速动比率
    interest_coverage: float = 0.0      # 利息保障倍数

    # 现金流
    free_cash_flow: float = 0.0         # 自由现金流
    operating_cash_flow: float = 0.0    # 经营现金流
    fcf_margin: float = 0.0             # 自由现金流率
    operating_cash_flow_to_net_income: float = 0.0  # 经营现金流/净利润
    net_income: float = 0.0             # 净利润（用于计算现金流比值）

    # 有息负债
    interest_bearing_debt_to_ebitda: float = 0.0  # 有息负债/EBITDA
    ebitda: float = 0.0                 # 息税折旧摊销前利润

    # 估值指标
    pe_ratio: float = 0.0               # 市盈率
    pb_ratio: float = 0.0               # 市净率
    ps_ratio: float = 0.0               # 市销率
    peg_ratio: float = 0.0              # PEG

    # 资本效率
    roic: float = 0.0                   # 投入资本回报率
    asset_turnover: float = 0.0         # 资产周转率
    inventory_turnover: float = 0.0     # 存货周转率

    # 分红
    dividend_yield: float = 0.0         # 股息率
    payout_ratio: float = 0.0           # 分红比率

    # 巴菲特筛选关键指标
    consecutive_5y_roe_above_15: bool = False  # 连续5年ROE≥15%
    roe_history: Dict[str, float] = field(default_factory=dict)  # 历史ROE数据 {'2024': 16.2, '2023': 15.8, ...}


@dataclass
class BuffettAnalysisResult:
    """巴菲特分析结果（增强版，包含舆情、风险、利好、买点等信息）"""
    code: str
    name: str = ""

    # 综合评分
    overall_score: float = 0.0          # 综合得分 (0-100)
    rating: BuffettRating = BuffettRating.POOR

    # 分项评分
    profitability_score: float = 0.0    # 盈利能力得分
    growth_score: float = 0.0           # 成长能力得分
    financial_health_score: float = 0.0 # 财务健康得分
    valuation_score: float = 0.0        # 估值得分
    moat_score: float = 0.0             # 护城河得分

    # 财务指标
    metrics: FinancialMetrics = field(default_factory=FinancialMetrics)

    # 护城河分析
    has_moat: bool = False
    moat_types: List[MoatType] = field(default_factory=list)
    moat_description: str = ""

    # 买入建议
    should_buy: bool = False
    buy_reasons: List[str] = field(default_factory=list)
    concerns: List[str] = field(default_factory=list)

    # 安全边际
    intrinsic_value: float = 0.0        # 内在价值估算
    margin_of_safety: float = 0.0       # 安全边际百分比
    current_price: float = 0.0          # 当前价格

    # ========== 增强信息（集成daily_stock_analysis） ==========
    # 舆情分析
    news_summary: str = ""              # 近期重要新闻/公告摘要
    market_sentiment: str = ""          # 市场情绪分析
    hot_topics: str = ""                 # 相关热点话题

    # 风险分析
    risk_warning: str = ""               # 风险提示
    risk_alerts: List[str] = field(default_factory=list)  # 具体风险警报
    concerns_detailed: List[str] = field(default_factory=list)  # 详细担忧事项

    # 利好分析
    positive_catalysts: str = ""         # 利好催化剂
    growth_drivers: str = ""             # 增长驱动力
    competitive_advantages: str = ""     # 竞争优势

    # 买点分析
    sniper_points: Dict[str, str] = field(default_factory=dict)  # 狙击点位
    entry_strategy: str = ""             # 入场策略
    target_price: float = 0.0           # 目标价格
    stop_loss_price: float = 0.0         # 止损价格

    # 技术面分析
    trend_analysis: str = ""             # 趋势形态分析
    technical_signals: str = ""          # 技术信号
    support_resistance: str = ""         # 支撑位/压力位

    # 综合建议
    operation_advice: str = ""           # 操作建议（买入/持有/卖出/观望）
    confidence_level: str = "中"        # 置信度（高/中/低）
    action_checklist: List[str] = field(default_factory=list)  # 行动检查清单

    # 元数据
    ai_analyzed: bool = False            # 是否进行了AI深度分析
    analysis_time: str = ""              # 分析时间

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'code': self.code,
            'name': self.name,
            'overall_score': self.overall_score,
            'rating': self.rating.value,
            'profitability_score': self.profitability_score,
            'growth_score': self.growth_score,
            'financial_health_score': self.financial_health_score,
            'valuation_score': self.valuation_score,
            'moat_score': self.moat_score,
            'has_moat': self.has_moat,
            'moat_types': [m.value for m in self.moat_types],
            'moat_description': self.moat_description,
            'should_buy': self.should_buy,
            'buy_reasons': self.buy_reasons,
            'concerns': self.concerns,
            'intrinsic_value': self.intrinsic_value,
            'margin_of_safety': self.margin_of_safety,
            'current_price': self.current_price,
        }


class BuffettAnalyzer:
    """
    巴菲特式价值投资分析器

    硬性筛选标准（仅3条）：
    1. 连续5年ROE ≥ 15%
    2. 资产负债率 ≤ 40% 或 有息负债/EBITDA < 3
    3. 经营活动现金流净额 ≥ 净利润，且自由现金流为正

    其他指标（毛利率、净利率、PE、PB等）仅作为参考，在推送结果中展示
    """

    # 巴菲特筛选阈值（硬性标准）
    MIN_ROE_5Y = 15.0               # 最低ROE要求（连续5年）
    MAX_DEBT_TO_EQUITY = 40.0       # 最高资产负债率40%
    MAX_INTEREST_DEBT_TO_EBITDA = 3.0  # 最高有息负债/EBITDA比值
    MIN_OCF_TO_NET_INCOME = 1.0     # 最低经营现金流/净利润比值（≥100%）

    # 评分权重
    PROFITABILITY_WEIGHT = 0.30  # 盈利能力权重
    GROWTH_WEIGHT = 0.15         # 成长能力权重
    FINANCIAL_HEALTH_WEIGHT = 0.20  # 财务健康权重
    VALUATION_WEIGHT = 0.20      # 估值权重
    MOAT_WEIGHT = 0.15           # 护城河权重

    def __init__(self):
        """初始化分析器"""
        pass

    def analyze(
        self,
        code: str,
        name: str,
        financial_data: Optional[pd.DataFrame] = None,
        metrics: Optional[FinancialMetrics] = None
    ) -> BuffettAnalysisResult:
        """
        分析股票

        Args:
            code: 股票代码
            name: 股票名称
            financial_data: 历史财务数据（用于计算趋势）
            metrics: 当前财务指标

        Returns:
            BuffettAnalysisResult 分析结果
        """
        result = BuffettAnalysisResult(code=code, name=name)

        # 如果没有提供财务指标，使用默认值
        if metrics is None:
            logger.warning(f"{code} 未提供财务指标，无法进行巴菲特分析")
            result.concerns.append("缺少财务数据")
            return result

        result.metrics = metrics
        result.current_price = metrics.pe_ratio * metrics.eps_growth if metrics.pe_ratio > 0 else 0

        # 1. 盈利能力分析
        result.profitability_score = self._analyze_profitability(metrics, result)

        # 2. 成长能力分析
        result.growth_score = self._analyze_growth(metrics, result)

        # 3. 财务健康分析
        result.financial_health_score = self._analyze_financial_health(metrics, result)

        # 4. 估值分析
        result.valuation_score = self._analyze_valuation(metrics, result)

        # 5. 护城河分析
        result.moat_score = self._analyze_moat(metrics, result)

        # 计算综合得分
        result.overall_score = (
            result.profitability_score * self.PROFITABILITY_WEIGHT +
            result.growth_score * self.GROWTH_WEIGHT +
            result.financial_health_score * self.FINANCIAL_HEALTH_WEIGHT +
            result.valuation_score * self.VALUATION_WEIGHT +
            result.moat_score * self.MOAT_WEIGHT
        )

        # 确定评级
        if result.overall_score >= 90:
            result.rating = BuffettRating.EXCELLENT
        elif result.overall_score >= 75:
            result.rating = BuffettRating.GOOD
        elif result.overall_score >= 60:
            result.rating = BuffettRating.AVERAGE
        elif result.overall_score >= 40:
            result.rating = BuffettRating.POOR
        else:
            result.rating = BuffettRating.TERRIBLE

        # 生成买入建议
        self._generate_buy_advice(result)

        # 估算内在价值
        self._estimate_intrinsic_value(result)

        return result

    def _analyze_profitability(
        self,
        metrics: FinancialMetrics,
        result: BuffettAnalysisResult
    ) -> float:
        """
        分析盈利能力（30分）

        评分标准：
        - ROE ≥ 20%: 30分
        - ROE ≥ 15%: 25分
        - ROE ≥ 10%: 15分
        - ROE < 10%: 5分

        毛利率加成：
        - ≥ 50%: +5分
        - ≥ 40%: +3分
        """
        score = 0

        # ROE评分
        if metrics.roe >= 20:
            score = 30
            result.buy_reasons.append(f"✅ 优秀ROE({metrics.roe:.1f}% ≥ 20%)")
        elif metrics.roe >= 15:
            score = 25
            result.buy_reasons.append(f"✅ 良好ROE({metrics.roe:.1f}% ≥ 15%)")
        elif metrics.roe >= 10:
            score = 15
            result.concerns.append(f"⚠️ ROE一般({metrics.roe:.1f}%)")
        else:
            score = 5
            result.concerns.append(f"❌ ROE过低({metrics.roe:.1f}% < 10%)")

        # 毛利率加成
        if metrics.gross_margin >= 50:
            score += 5
            result.buy_reasons.append(f"✅ 极高毛利率({metrics.gross_margin:.1f}%)，有护城河")
        elif metrics.gross_margin >= 40:
            score += 3
            result.buy_reasons.append(f"✅ 良好毛利率({metrics.gross_margin:.1f}%)")
        else:
            result.concerns.append(f"⚠️ 毛利率偏低({metrics.gross_margin:.1f}% < 40%)")

        # 净利率检查
        if metrics.net_margin >= 15:
            result.buy_reasons.append(f"✅ 优秀净利率({metrics.net_margin:.1f}%)")
        else:
            result.concerns.append(f"⚠️ 净利率一般({metrics.net_margin:.1f}%)")

        return min(score, 30)

    def _analyze_growth(
        self,
        metrics: FinancialMetrics,
        result: BuffettAnalysisResult
    ) -> float:
        """
        分析成长能力（15分）

        评分标准：
        - 营收增长 & 利润增长均 ≥ 15%: 15分
        - 增长 ≥ 10%: 10分
        - 增长 ≥ 5%: 5分
        - 增长 < 5%: 2分
        """
        score = 0
        avg_growth = (metrics.revenue_growth + metrics.profit_growth) / 2

        if avg_growth >= 15:
            score = 15
            result.buy_reasons.append(f"✅ 高成长性(营收{metrics.revenue_growth:.1f}%, 利润{metrics.profit_growth:.1f}%)")
        elif avg_growth >= 10:
            score = 10
            result.buy_reasons.append(f"✅ 良好增长(平均{avg_growth:.1f}%)")
        elif avg_growth >= 5:
            score = 5
            result.concerns.append(f"⚠️ 增长放缓({avg_growth:.1f}%)")
        else:
            score = 2
            result.concerns.append(f"⚠️ 增长停滞({avg_growth:.1f}%)")

        return score

    def _analyze_financial_health(
        self,
        metrics: FinancialMetrics,
        result: BuffettAnalysisResult
    ) -> float:
        """
        分析财务健康（20分）

        评分标准：
        - 资产负债率 < 30%: 20分
        - 资产负债率 < 50%: 15分
        - 资产负债率 < 70%: 8分
        - 资产负债率 ≥ 70%: 2分
        """
        score = 0

        if metrics.debt_to_equity < 30:
            score = 20
            result.buy_reasons.append(f"✅ 极低负债({metrics.debt_to_equity:.1f}% < 30%)")
        elif metrics.debt_to_equity < 50:
            score = 15
            result.buy_reasons.append(f"✅ 负债健康({metrics.debt_to_equity:.1f}% < 50%)")
        elif metrics.debt_to_equity < 70:
            score = 8
            result.concerns.append(f"⚠️ 负债偏高({metrics.debt_to_equity:.1f}%)")
        else:
            score = 2
            result.concerns.append(f"❌ 负债过高({metrics.debt_to_equity:.1f}% ≥ 70%)")

        # 现金流检查
        if metrics.free_cash_flow > 0 and metrics.fcf_margin > 5:
            result.buy_reasons.append(f"✅ 优秀自由现金流({metrics.fcf_margin:.1f}%)")
        elif metrics.free_cash_flow > 0:
            result.buy_reasons.append(f"✅ 正向自由现金流")
        else:
            result.concerns.append(f"❌ 自由现金流为负")

        return score

    def _analyze_valuation(
        self,
        metrics: FinancialMetrics,
        result: BuffettAnalysisResult
    ) -> float:
        """
        分析估值（20分）

        评分标准：
        - PE < 15, PB < 2, PEG < 1: 20分
        - PE < 25, PB < 3, PEG < 1.5: 15分
        - 部分满足: 10分
        - 大部分不满足: 5分
        """
        score = 0

        # PE评分
        if metrics.pe_ratio <= 0:
            result.concerns.append("⚠️ PE为负或无数据")
        elif metrics.pe_ratio < 15:
            score += 8
            result.buy_reasons.append(f"✅ 低估值PE({metrics.pe_ratio:.1f} < 15)")
        elif metrics.pe_ratio < self.MAX_PE:
            score += 5
            result.buy_reasons.append(f"✅ 合理PE({metrics.pe_ratio:.1f} < 25)")
        else:
            result.concerns.append(f"⚠️ PE偏高({metrics.pe_ratio:.1f} > 25)")

        # PB评分
        if 0 < metrics.pb_ratio < 2:
            score += 7
            result.buy_reasons.append(f"✅ 低PB({metrics.pb_ratio:.1f} < 2)")
        elif 0 < metrics.pb_ratio < self.MAX_PB:
            score += 4
        elif metrics.pb_ratio <= 0:
            result.concerns.append("⚠️ PB为负或无数据")
        else:
            result.concerns.append(f"⚠️ PB偏高({metrics.pb_ratio:.1f} > 3)")

        # PEG评分
        if 0 < metrics.peg_ratio < 1.0:
            score += 5
            result.buy_reasons.append(f"✅ 低PEG({metrics.peg_ratio:.1f} < 1)")
        elif 0 < metrics.peg_ratio < self.MAX_PEG:
            score += 3
        elif metrics.peg_ratio <= 0:
            result.concerns.append("⚠️ PEG为负或无数据")
        else:
            result.concerns.append(f"⚠️ PEG偏高({metrics.peg_ratio:.1f} > 1.5)")

        return min(score, 20)

    def _analyze_moat(
        self,
        metrics: FinancialMetrics,
        result: BuffettAnalysisResult
    ) -> float:
        """
        分析护城河（15分）

        基于财务指标推断护城河：
        - 高毛利率（≥50%）+ 高ROE（≥20%）：强品牌护城河
        - 高资产周转率：规模优势
        - 高净利率 + 高ROE：成本优势或定价权
        """
        score = 0

        # 推断护城河类型
        if metrics.gross_margin >= 50 and metrics.roe >= 20:
            result.moat_types.append(MoatType.BRAND)
            result.moat_description += "品牌优势：高毛利率+高ROE，可能有强势品牌；"
            score += 8
        elif metrics.gross_margin >= 40:
            result.moat_types.append(MoatType.COST)
            result.moat_description += "成本优势：毛利率较高，可能有成本优势；"
            score += 6

        if metrics.asset_turnover > 1.5:
            result.moat_types.append(MoatType.SCALE)
            result.moat_description += "规模优势：高资产周转率；"
            score += 4

        if metrics.net_margin >= 20 and metrics.roe >= 20:
            result.moat_types.append(MoatType.SWITCHING)
            result.moat_description += "高转换成本：高净利率+高ROE，客户粘性强；"
            score += 5

        # 检查是否有护城河
        result.has_moat = len(result.moat_types) > 0

        if result.has_moat:
            result.buy_reasons.append(f"✅ 拥有{len(result.moat_types)}项护城河优势")
        else:
            result.concerns.append("⚠️ 未发现明显护城河")
            score = 3

        return min(score, 15)

    def _generate_buy_advice(self, result: BuffettAnalysisResult) -> None:
        """
        生成买入建议

        标准：
        - 综合评分 ≥ 75
        - 盈利能力得分 ≥ 20
        - 财务健康得分 ≥ 12
        - 无致命缺陷
        """
        result.should_buy = (
            result.overall_score >= 75 and
            result.profitability_score >= 20 and
            result.financial_health_score >= 12 and
            result.metrics.roe >= 15 and
            result.metrics.debt_to_equity < 50
        )

        if result.should_buy:
            if result.rating == BuffettRating.EXCELLENT:
                result.buy_reasons.insert(0, "🌟 强烈推荐：符合巴菲特选股标准")
            elif result.rating == BuffettRating.GOOD:
                result.buy_reasons.insert(0, "⭐ 推荐：值得关注")
        else:
            if result.overall_score < 60:
                result.concerns.insert(0, "❌ 不建议：不符合巴菲特标准")
            else:
                result.concerns.insert(0, "⚠️ 观望：存在一些问题")

    def _estimate_intrinsic_value(self, result: BuffettAnalysisResult) -> None:
        """
        估算内在价值（简化版DCF）

        使用方法：
        1. 基于ROE和PB估算合理价值
        2. 基于PE和成长性估算
        3. 取两者平均
        """
        # 方法1: 基于ROE的PB估值
        # 合理PB = ROE / 10 (对于ROE > 15%的公司)
        if result.metrics.roe > 0:
            reasonable_pb = min(result.metrics.roe / 10, 3.0)
            # 假设每股净资产约为当前股价 / PB
            if result.metrics.pb_ratio > 0:
                bvps = result.current_price / result.metrics.pb_ratio
                value1 = bvps * reasonable_pb
            else:
                value1 = result.current_price
        else:
            value1 = result.current_price

        # 方法2: 基于PE的估值
        # 合理PE = 成长率 * 1.5 (PEG方法)
        if result.metrics.profit_growth > 0 and 0 < result.metrics.pe_ratio < 50:
            reasonable_pe = min(result.metrics.profit_growth * 1.5, 30.0)
            eps = result.current_price / result.metrics.pe_ratio
            value2 = eps * reasonable_pe
        else:
            value2 = result.current_price

        # 取平均
        result.intrinsic_value = (value1 + value2) / 2

        # 计算安全边际
        if result.current_price > 0:
            result.margin_of_safety = (
                (result.intrinsic_value - result.current_price) / result.current_price * 100
            )

            if result.margin_of_safety > 20:
                result.buy_reasons.append(f"✅ 安全边际充足({result.margin_of_safety:.1f}%)")
            elif result.margin_of_safety > 0:
                result.buy_reasons.append(f"✅ 有安全边际({result.margin_of_safety:.1f}%)")
            else:
                result.concerns.append(f"⚠️ 价格高于内在价值({result.margin_of_safety:.1f}%)")

    def format_analysis(self, result: BuffettAnalysisResult) -> str:
        """
        格式化分析结果为文本

        Args:
            result: 分析结果

        Returns:
            格式化的分析文本
        """
        lines = [
            f"=== {result.code} {result.name} 巴菲特式价值分析 ===",
            f"",
            f"📊 综合评级: {result.rating.value} ({result.overall_score:.1f}分)",
            f"",
            f"📈 分项得分:",
            f"   盈利能力: {result.profitability_score:.1f}/30",
            f"   成长能力: {result.growth_score:.1f}/15",
            f"   财务健康: {result.financial_health_score:.1f}/20",
            f"   估值水平: {result.valuation_score:.1f}/20",
            f"   护城河:   {result.moat_score:.1f}/15",
            f"",
            f"💰 财务指标:",
            f"   ROE: {result.metrics.roe:.1f}%",
            f"   毛利率: {result.metrics.gross_margin:.1f}%",
            f"   净利率: {result.metrics.net_margin:.1f}%",
            f"   资产负债率: {result.metrics.debt_to_equity:.1f}%",
            f"   自由现金流率: {result.metrics.fcf_margin:.1f}%",
            f"",
            f"💵 估值指标:",
            f"   PE: {result.metrics.pe_ratio:.1f}",
            f"   PB: {result.metrics.pb_ratio:.1f}",
            f"   PEG: {result.metrics.peg_ratio:.1f}",
            f"",
        ]

        if result.has_moat:
            lines.append(f"🏰 护城河分析:")
            lines.append(f"   护城河类型: {', '.join([m.value for m in result.moat_types])}")
            lines.append(f"   {result.moat_description}")
            lines.append(f"")

        lines.append(f"🎯 估值分析:")
        lines.append(f"   当前价格: {result.current_price:.2f}元")
        lines.append(f"   内在价值: {result.intrinsic_value:.2f}元")
        lines.append(f"   安全边际: {result.margin_of_safety:+.1f}%")
        lines.append(f"")

        lines.append(f"📋 投资建议: {'✅ 推荐' if result.should_buy else '❌ 不推荐'}")
        lines.append(f"")

        if result.buy_reasons:
            lines.append(f"✅ 买入理由:")
            for reason in result.buy_reasons[:3]:  # 只显示前3条
                lines.append(f"   {reason}")
            if len(result.buy_reasons) > 3:
                lines.append(f"   ... 还有{len(result.buy_reasons)-3}条理由")
            lines.append(f"")

        if result.concerns:
            lines.append(f"⚠️ 风险提示:")
            for concern in result.concerns[:3]:  # 只显示前3条
                lines.append(f"   {concern}")
            if len(result.concerns) > 3:
                lines.append(f"   ... 还有{len(result.concerns)-3}条风险")
            lines.append(f"")

        return "\n".join(lines)


def analyze_stock(
    code: str,
    name: str,
    metrics: FinancialMetrics
) -> BuffettAnalysisResult:
    """
    便捷函数：分析单只股票

    Args:
        code: 股票代码
        name: 股票名称
        metrics: 财务指标

    Returns:
        BuffettAnalysisResult 分析结果
    """
    analyzer = BuffettAnalyzer()
    return analyzer.analyze(code, name, metrics=metrics)


if __name__ == "__main__":
    # 测试代码
    logging.basicConfig(level=logging.INFO)

    # 模拟优质公司（类似贵州茅台）
    good_metrics = FinancialMetrics(
        roe=25.0,
        roa=15.0,
        gross_margin=90.0,
        net_margin=50.0,
        operating_margin=55.0,
        revenue_growth=15.0,
        profit_growth=18.0,
        eps_growth=20.0,
        debt_to_equity=20.0,
        current_ratio=3.0,
        quick_ratio=2.5,
        interest_coverage=15.0,
        free_cash_flow=1000000000,
        operating_cash_flow=1500000000,
        fcf_margin=35.0,
        pe_ratio=20.0,
        pb_ratio=2.0,
        ps_ratio=10.0,
        peg_ratio=1.0,
        roic=22.0,
        asset_turnover=0.6,
        inventory_turnover=5.0,
        dividend_yield=1.5,
        payout_ratio=30.0,
    )

    analyzer = BuffettAnalyzer()
    result = analyzer.analyze("600519", "贵州茅台", metrics=good_metrics)
    print(analyzer.format_analysis(result))
