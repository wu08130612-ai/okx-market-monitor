# Architecture

OKX Market Monitor is intentionally small and script-friendly.

## Runtime Flow

```text
main.py
  -> OKXClient
  -> monitors/
       PositionMonitor
       OrderMonitor
       SignalMonitor
       DerivativesMonitor
  -> NotifierManager
  -> WeChat / DingTalk / Gmail / ServerChan / Qmsg
```

## Core Modules

| Module | Responsibility |
| --- | --- |
| `core/okx_client.py` | REST API wrapper for OKX public and private endpoints |
| `core/indicators.py` | EMA, RSI, MACD, ATR and cross detection |
| `core/pattern_detector.py` | Higher-high/higher-low and trend structure checks |
| `core/derivatives_metrics.py` | Long/short ratio, funding rate, open interest risk analysis |

## Monitor Modules

| Monitor | Responsibility |
| --- | --- |
| `PositionMonitor` | Checks account positions and loss thresholds |
| `OrderMonitor` | Tracks open orders and filled orders |
| `SignalMonitor` | Scans price candles for trend and EMA signals |
| `DerivativesMonitor` | Combines derivatives metrics into risk labels |

## Design Principles

- Keep API access isolated in `OKXClient`.
- Keep indicator interpretation isolated from notification delivery.
- Keep demo mode independent from OKX credentials.
- Prefer explicit risk labels over automatic trading actions.

## Extension Points

- Add new public metrics in `OKXClient`.
- Add new interpretation rules in `DerivativesMetricsAnalyzer`.
- Add new long-running monitor threads in `MarketMonitor`.
- Add new notification channels under `notifiers/`.
