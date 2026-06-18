# Indicator Playbook

This document explains how this project uses contract long/short account ratio, funding rate, and open interest change.

It is a monitoring playbook, not trading advice.

## 1. Contract Long/Short Account Ratio

OKX returns a long/short account ratio for a currency such as BTC. The project converts it into approximate account percentages:

```text
long_account_pct = ratio / (1 + ratio)
short_account_pct = 1 / (1 + ratio)
```

Example:

```text
ratio = 0.66
long accounts = 39.8%
short accounts = 60.2%
```

How the project uses it:

- If short accounts are crowded and price structure is still rising, label `short_squeeze_watch`.
- If long accounts are crowded and price structure is weakening, label `long_liquidation_watch`.
- Do not use account ratio alone. It counts accounts, not position size.

Trading interpretation:

- Crowded shorts during an uptrend can create squeeze risk.
- Crowded longs during a downtrend can create liquidation or stop-loss pressure.
- Extreme crowding is a risk condition, not an entry signal by itself.

## 2. Funding Rate

Funding rate is used to keep perpetual swaps anchored to the spot market. Positive funding generally means longs pay shorts. Negative funding generally means shorts pay longs.

How the project uses it:

- Strong positive funding: possible long-side crowding.
- Strong negative funding: possible short-side crowding.
- Funding is combined with account ratio and trend before creating a risk label.

Trading interpretation:

- Expensive funding can make one side less comfortable to hold.
- Extreme negative funding plus crowded shorts may indicate squeeze risk if price refuses to fall.
- Extreme positive funding plus crowded longs may indicate long squeeze risk if price starts weakening.

## 3. Open Interest Change

Open interest is the total outstanding contract interest. The project tracks changes over a recent window using OKX open-interest-volume data.

How the project uses it:

- Rising OI: new leverage or participation is entering.
- Falling OI: positions are being reduced or risk is being taken off.
- Rising OI plus a clear trend can mean participation is reinforcing the move, but it also increases volatility risk.

Basic interpretation matrix:

| Price Structure | OI Change | Monitoring Read |
| --- | --- | --- |
| Uptrend | Rising | Trend participation increasing; watch leverage risk |
| Uptrend | Falling | Move may be driven by covering or weaker participation |
| Downtrend | Rising | Bearish pressure or new shorts may be increasing |
| Downtrend | Falling | Deleveraging, short covering, or risk reduction |

## 4. Example Composite Rule

Example only:

```text
if short_account_pct >= 60%
and trend == uptrend
and open_interest_change > 3%:
    label = short_squeeze_watch
```

This does not mean "buy now". It means:

- Short accounts are crowded.
- Price structure has not broken down.
- Leverage participation is expanding.
- The user should watch pullbacks, volatility, liquidation risk, and invalidation levels.

## 5. Current Implementation Defaults

```text
crowded_account_pct = 60%
hot_funding_rate = 0.05%
oi_change_threshold = 3%
default OI window = 5m x 12
```

These defaults are intentionally conservative examples. They should be tuned per instrument and volatility regime.

## Sources

- OKX public funding rate API: `GET /api/v5/public/funding-rate`
- OKX public open interest API: `GET /api/v5/public/open-interest`
- OKX trading statistics long/short account ratio API: `GET /api/v5/rubik/stat/contracts/long-short-account-ratio`
- OKX trading statistics open-interest-volume API: `GET /api/v5/rubik/stat/contracts/open-interest-volume`
- Open interest is best interpreted with price action and volume, not in isolation.
