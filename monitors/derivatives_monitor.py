#!/usr/bin/env python3
"""合约衍生品指标监控器。"""
import logging
import time
from datetime import datetime
from typing import Dict, List

from core.derivatives_metrics import DerivativesMetricsAnalyzer, DerivativesSnapshot
from core.okx_client import OKXClient
from notifiers.manager import NotifierManager, NotifyLevel

logger = logging.getLogger(__name__)


class DerivativesMonitor:
    """监控多空账户比、资金费率和持仓量变化。"""

    def __init__(
        self,
        client: OKXClient,
        notifier: NotifierManager,
        symbols: List[str],
        period: str = "5m",
        history_points: int = 12,
    ):
        self.client = client
        self.notifier = notifier
        self.symbols = symbols
        self.period = period
        self.history_points = history_points
        self.analyzer = DerivativesMetricsAnalyzer()

    def check_derivatives(self) -> Dict:
        """检查所有配置的合约指标。"""
        result = {"snapshots": [], "alerts": [], "errors": []}

        for symbol in self.symbols:
            try:
                snapshot = self.get_snapshot(symbol)
                assessment = self.analyzer.assess(snapshot)
                result["snapshots"].append({"snapshot": snapshot, "assessment": assessment})

                if assessment.risk_level in ("medium", "high"):
                    result["alerts"].append({"snapshot": snapshot, "assessment": assessment})
                    self._notify(snapshot, assessment)

                time.sleep(0.1)
            except Exception as exc:
                logger.error("[衍生品指标] %s 检查失败: %s", symbol, exc, exc_info=True)
                result["errors"].append({"symbol": symbol, "error": str(exc)})

        return result

    def get_snapshot(self, symbol: str) -> DerivativesSnapshot:
        """获取单个合约的指标快照。"""
        currency = self.analyzer.currency_from_symbol(symbol)
        ticker = self.client.get_ticker(symbol) or {}
        candles = self.client.get_candles(symbol, bar="1H", limit=100)
        long_short_rows = self.client.get_contract_long_short_ratio(currency, self.period)
        funding_rows = self.client.get_funding_rate(symbol)
        open_interest_rows = self.client.get_open_interest(symbol)
        oi_volume_rows = self.client.get_open_interest_volume(currency, self.period)

        long_short_ratio = self.analyzer.latest_long_short_ratio(long_short_rows)
        long_pct, short_pct = self.analyzer.account_percentages(long_short_ratio)
        funding_rate = float(funding_rows[0]["fundingRate"]) if funding_rows else None

        return DerivativesSnapshot(
            symbol=symbol,
            currency=currency,
            price=float(ticker["last"]) if ticker.get("last") else None,
            trend=self.analyzer.classify_price_trend(candles),
            long_short_ratio=long_short_ratio,
            long_account_pct=long_pct,
            short_account_pct=short_pct,
            funding_rate=funding_rate,
            open_interest_usd=self.analyzer.latest_open_interest_usd(open_interest_rows),
            open_interest_change_pct=self.analyzer.open_interest_change(
                oi_volume_rows,
                window_points=self.history_points,
            ),
            open_interest_window=f"{self.period} x {self.history_points}",
            timestamp=datetime.now().isoformat(timespec="seconds"),
        )

    def _notify(self, snapshot, assessment):
        title = f"合约风控指标: {snapshot.symbol} ({assessment.risk_level})"
        content = format_derivatives_report(snapshot, assessment)
        level = NotifyLevel.WARNING if assessment.risk_level == "high" else NotifyLevel.INFO
        self.notifier.notify(title, content, level, snapshot.symbol)


def format_derivatives_report(snapshot, assessment) -> str:
    """格式化快照和评估结果，供 CLI 与通知共用。"""
    lines = [
        f"交易对: {snapshot.symbol}",
        f"当前价格: {snapshot.price:,.4f}" if snapshot.price is not None else "当前价格: N/A",
        f"趋势结构: {snapshot.trend}",
        (
            f"账户多空比: {snapshot.long_short_ratio:.2f} "
            f"(多 {snapshot.long_account_pct:.1%} / 空 {snapshot.short_account_pct:.1%})"
            if snapshot.long_short_ratio is not None
            else "账户多空比: N/A"
        ),
        f"资金费率: {snapshot.funding_rate:.4%}" if snapshot.funding_rate is not None else "资金费率: N/A",
        (
            f"持仓量: ${snapshot.open_interest_usd:,.0f}"
            if snapshot.open_interest_usd is not None
            else "持仓量: N/A"
        ),
        (
            f"持仓量变化: {snapshot.open_interest_change_pct:.2%} ({snapshot.open_interest_window})"
            if snapshot.open_interest_change_pct is not None
            else "持仓量变化: N/A"
        ),
        f"风险等级: {assessment.risk_level}",
        f"标签: {', '.join(assessment.labels) if assessment.labels else 'none'}",
        "解读:",
    ]
    lines.extend(f"- {note}" for note in assessment.notes)
    lines.append("提示: 以上仅用于监控和风险观察，不构成交易建议。")
    return "\n".join(lines)
