#!/usr/bin/env python3
"""
合约衍生品指标解析与风控解读。

这些规则只用于监控和提示风险，不生成买卖指令。
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

import numpy as np

from .indicators import Indicators


@dataclass
class DerivativesSnapshot:
    """单个合约标的的衍生品指标快照。"""

    symbol: str
    currency: str
    price: Optional[float] = None
    trend: str = "unknown"
    long_short_ratio: Optional[float] = None
    long_account_pct: Optional[float] = None
    short_account_pct: Optional[float] = None
    funding_rate: Optional[float] = None
    open_interest_usd: Optional[float] = None
    open_interest_change_pct: Optional[float] = None
    open_interest_window: str = ""
    timestamp: str = ""


@dataclass
class DerivativesAssessment:
    """衍生品指标风控评估。"""

    symbol: str
    risk_level: str
    labels: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)


class DerivativesMetricsAnalyzer:
    """合约账户多空比、资金费率、持仓量变化的组合解读。"""

    def __init__(
        self,
        crowded_account_pct: float = 0.60,
        hot_funding_rate: float = 0.0005,
        oi_change_threshold: float = 0.03,
    ):
        self.crowded_account_pct = crowded_account_pct
        self.hot_funding_rate = hot_funding_rate
        self.oi_change_threshold = oi_change_threshold

    @staticmethod
    def currency_from_symbol(symbol: str) -> str:
        """从 BTC-USDT-SWAP 提取 BTC。"""
        return symbol.split("-")[0]

    @staticmethod
    def account_percentages(long_short_ratio: Optional[float]) -> tuple[Optional[float], Optional[float]]:
        """把 OKX long/short account ratio 转成多头/空头账户占比。"""
        if long_short_ratio is None or long_short_ratio < 0:
            return None, None
        long_pct = long_short_ratio / (1.0 + long_short_ratio)
        short_pct = 1.0 / (1.0 + long_short_ratio)
        return long_pct, short_pct

    @staticmethod
    def classify_price_trend(candles: Sequence[Sequence[str]], fast: int = 12, slow: int = 26) -> str:
        """用 EMA 结构给快照标注趋势方向。"""
        if len(candles) < slow + 2:
            return "unknown"

        closes = np.array([float(c[4]) for c in candles], dtype=float)
        ema_fast = Indicators.ema(closes, fast)
        ema_slow = Indicators.ema(closes, slow)
        if len(ema_fast) == 0 or len(ema_slow) == 0:
            return "unknown"

        current_price = closes[-1]
        fast_value = ema_fast[-1]
        slow_value = ema_slow[-1]
        if current_price > slow_value and fast_value > slow_value:
            return "uptrend"
        if current_price < slow_value and fast_value < slow_value:
            return "downtrend"
        return "sideways"

    @staticmethod
    def latest_long_short_ratio(rows: Sequence[Sequence[str]]) -> Optional[float]:
        """读取 OKX 多空账户比数组中的最新值。"""
        if not rows:
            return None
        return float(rows[0][1])

    @staticmethod
    def latest_open_interest_usd(rows: Sequence[Dict[str, str]]) -> Optional[float]:
        """读取公开 open-interest 接口中的 oiUsd。"""
        if not rows:
            return None
        value = rows[0].get("oiUsd")
        return float(value) if value not in (None, "") else None

    @staticmethod
    def open_interest_change(rows: Sequence[Sequence[str]], window_points: int = 12) -> Optional[float]:
        """
        从 OKX open-interest-volume 序列计算持仓量变化。

        OKX 返回通常是倒序，rows[0] 是最新值。取最新值和窗口末尾值比较。
        """
        if len(rows) < 2:
            return None
        end_index = min(window_points - 1, len(rows) - 1)
        latest = float(rows[0][1])
        previous = float(rows[end_index][1])
        if previous == 0:
            return None
        return (latest - previous) / previous

    def assess(self, snapshot: DerivativesSnapshot) -> DerivativesAssessment:
        """生成组合指标解读。"""
        labels: List[str] = []
        notes: List[str] = []
        risk_score = 0

        long_pct = snapshot.long_account_pct
        short_pct = snapshot.short_account_pct
        funding = snapshot.funding_rate
        oi_change = snapshot.open_interest_change_pct
        trend = snapshot.trend

        if short_pct is not None and short_pct >= self.crowded_account_pct:
            labels.append("short_accounts_crowded")
            notes.append(f"空头账户占比约 {short_pct:.1%}，市场账户结构偏空。")
            risk_score += 1
            if trend == "uptrend":
                labels.append("short_squeeze_watch")
                notes.append("价格结构仍偏上行，空头拥挤时需要关注逼空或回调后延续的可能性。")
                risk_score += 1

        if long_pct is not None and long_pct >= self.crowded_account_pct:
            labels.append("long_accounts_crowded")
            notes.append(f"多头账户占比约 {long_pct:.1%}，市场账户结构偏多。")
            risk_score += 1
            if trend == "downtrend":
                labels.append("long_liquidation_watch")
                notes.append("价格结构偏弱且多头拥挤时，需要关注多头止损或强平带来的下行加速。")
                risk_score += 1

        if funding is not None:
            if funding >= self.hot_funding_rate:
                labels.append("positive_funding_hot")
                notes.append(f"资金费率 {funding:.4%}，多头持仓成本偏高，需警惕多头拥挤。")
                risk_score += 1
            elif funding <= -self.hot_funding_rate:
                labels.append("negative_funding_hot")
                notes.append(f"资金费率 {funding:.4%}，空头持仓成本偏高，需警惕空头拥挤。")
                risk_score += 1

        if oi_change is not None:
            if oi_change >= self.oi_change_threshold:
                labels.append("open_interest_expanding")
                notes.append(f"持仓量在观察窗口内增加 {oi_change:.2%}，说明新增资金或杠杆参与度上升。")
                if trend in ("uptrend", "downtrend"):
                    notes.append("持仓量扩张叠加趋势方向，通常代表趋势参与度提升，但也会放大波动。")
                risk_score += 1
            elif oi_change <= -self.oi_change_threshold:
                labels.append("open_interest_contracting")
                notes.append(f"持仓量在观察窗口内下降 {abs(oi_change):.2%}，可能代表减仓、止盈或风险收缩。")

        if not notes:
            notes.append("衍生品指标未触发拥挤或异常阈值，继续观察价格结构和成交活跃度。")

        if risk_score >= 3:
            risk_level = "high"
        elif risk_score >= 1:
            risk_level = "medium"
        else:
            risk_level = "low"

        return DerivativesAssessment(
            symbol=snapshot.symbol,
            risk_level=risk_level,
            labels=labels,
            notes=notes,
        )


def build_mock_snapshot() -> DerivativesSnapshot:
    """无 API Key 演示用快照。"""
    ratio = 0.66
    long_pct, short_pct = DerivativesMetricsAnalyzer.account_percentages(ratio)
    return DerivativesSnapshot(
        symbol="BTC-USDT-SWAP",
        currency="BTC",
        price=104200.0,
        trend="uptrend",
        long_short_ratio=ratio,
        long_account_pct=long_pct,
        short_account_pct=short_pct,
        funding_rate=-0.0006,
        open_interest_usd=2_650_000_000.0,
        open_interest_change_pct=0.048,
        open_interest_window="5m x 12",
        timestamp="mock",
    )
