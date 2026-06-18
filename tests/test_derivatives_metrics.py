import unittest

from core.derivatives_metrics import DerivativesMetricsAnalyzer, DerivativesSnapshot


class DerivativesMetricsAnalyzerTest(unittest.TestCase):
    def test_account_percentages_from_long_short_ratio(self):
        long_pct, short_pct = DerivativesMetricsAnalyzer.account_percentages(0.5)

        self.assertAlmostEqual(long_pct, 1 / 3)
        self.assertAlmostEqual(short_pct, 2 / 3)

    def test_short_crowded_uptrend_is_watch_signal(self):
        analyzer = DerivativesMetricsAnalyzer()
        long_pct, short_pct = analyzer.account_percentages(0.66)
        snapshot = DerivativesSnapshot(
            symbol="BTC-USDT-SWAP",
            currency="BTC",
            trend="uptrend",
            long_short_ratio=0.66,
            long_account_pct=long_pct,
            short_account_pct=short_pct,
            funding_rate=-0.0006,
            open_interest_change_pct=0.05,
        )

        assessment = analyzer.assess(snapshot)

        self.assertEqual(assessment.risk_level, "high")
        self.assertIn("short_accounts_crowded", assessment.labels)
        self.assertIn("short_squeeze_watch", assessment.labels)
        self.assertIn("negative_funding_hot", assessment.labels)
        self.assertIn("open_interest_expanding", assessment.labels)

    def test_open_interest_change_uses_latest_and_window_point(self):
        rows = [
            ["1000", "110.0", "10"],
            ["900", "105.0", "10"],
            ["800", "100.0", "10"],
        ]

        change = DerivativesMetricsAnalyzer.open_interest_change(rows, window_points=3)

        self.assertAlmostEqual(change, 0.10)


if __name__ == "__main__":
    unittest.main()
