[![make.fun](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/sun-justin/btc-ledger-bot/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/sun-justin/btc-ledger-bot/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

Entry for [BTC Ledger: Trade 14 Assets, Keep the Most BTC](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) on make.fun. Referral code: 1z18vzyj — https://make.fun/r/1z18vzyj

# BTC Ledger bot — 12-hour Donchian breakout, 1% confirmation, 3% drawdown guard

A Python (standard library only) trading bot for the make.fun bounty
**"BTC Ledger: Trade 14 Assets, Keep the Most BTC"**
(`u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4`).

It trades ETH, SOL and RAY against BTC on 15-minute candles, starting
from 1 BTC, paying a 0.3% fee per trade. Scored on final BTC × (1 − worst
drawdown) on unseen candles recorded 11–14 Dec 2026.

## How it decides (see STRATEGY.md for the numbers)

* **Buy** 30% of total holdings when an asset's close breaks above its
  highest close of the last 48 candles (12 hours) by at least 1%.
* **Sell** everything when the close falls below the lowest close of the
  last 48 candles, or when total holdings fall 3% below their peak.
* Tracks its own fills from the lines it sees (an order fills at the
  next candle's open; a missing next candle rejects it) and never issues
  a buy it cannot afford.

## Results on the practice window (1–4 Dec 2026, 288 steps)

| | Score | Final BTC | Worst DD | Trades |
|---|---|---|---|---|
| This bot | **1.0408 BTC** | 1.0597 | 1.78% | 3 |
| Hold (no trades — takes no prize) | 1.0000 | 1.0000 | 0.00% | 0 |
| Momentum baseline (kit) | 0.6209 | 0.7880 | 21.20% | 440 |

Stress windows, same bot, no refitting: inverted (rally → dump) 1.0000,
time-reversed 1.0000, flat 1.0000, rally + 50% retrace 1.0058, rally +
100% retrace 0.9755.

## Run

```
python3 -P -s main.py   # reads NDJSON candles on stdin, one decision per line on stdout
```

## Files

* `main.py` — the bot (stdlib only)
* `STRATEGY.md` — how it decides, with the full backtest table
* `LICENSE` — added at repository creation (OSI-approved, MIT)
