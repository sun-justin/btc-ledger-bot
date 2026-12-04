# STRATEGY.md — BTC Ledger bot

## The idea in one line

Buy only a confirmed 12-hour breakout — a close more than 1% above the
highest close of the last 48 candles — 30% of holdings per asset, and get
out when the trend breaks or the portfolio draws down 3% from its peak.

## Why this shape

The score is `final BTC × (1 − worst drawdown)`, so a trade has to earn
more than the drawdown it risks. On the practice window (1–4 Dec 2026,
288 steps of 15-minute candles) the three assets spent ~2.5 days chopping
±1–3% against BTC and then rallied +7–10% in the last 12 hours. Three
families were tested on an exact integer replica of the house ledger
engine, on walk-forward splits and on stress windows:

| Bot | Practice score | Final BTC | Worst DD | Trades |
|---|---|---|---|---|
| Hold (no trades — takes no prize) | 1.0000 | 1.0000 | 0.00% | 0 |
| Momentum baseline (kit) | 0.6209 | 0.7880 | 21.20% | 440 |
| EMA 8/36 crossover + momentum | 0.9528 | 0.9962 | 4.36% | 55 |
| EMA, exit on crossunder only | 1.0050 | 1.0379 | 3.17% | 21 |
| Donchian 48, no margin | 1.0171 | 1.0476 | 2.91% | 13 |
| **Donchian 48 + 1% margin (this bot)** | **1.0408** | **1.0597** | **1.78%** | **3** |
| Buy-and-hold 30% from step 0 | 1.0496 | 1.0735 | 2.23% | 3 |

The 1% confirmation margin is the whole edge: without it the breakout
fires 13 times in the chop and bleeds fees; with it, it fires exactly
3 times on the practice window — once per asset, at the rally — and
**zero** times on every no-rally stress window (see below), so the bot
simply stays in BTC when there is no trend.

## Stress windows (same bot, no refitting)

| Window | Score | Trades |
|---|---|---|
| Practice (1–4 Dec) | 1.0408 | 3 |
| Inverted (mirror: rally becomes a dump) | 1.0000 | 0 |
| Time-reversed (rally first, then chop) | 1.0000 | 0 |
| Flat (no price movement) | 1.0000 | 0 |
| Rally, then smooth 50% retrace | 1.0058 | 3 |
| Rally, then smooth 100% retrace | 0.9755 | 6 (guard exits) |

Buy-and-hold scores 1.0496 on practice but 0.8363 on the inverted window
and 0.8371 reversed — it is a blind directional bet. This bot gives up
~0.9 points of practice score for a floor of 1.0000 whenever there is no
uptrend to catch. The final window (11–14 Dec) is unseen data; the bot
is built to not lose when it is wrong and to catch a real move when one
comes.

## Rules (exact)

* **Entry.** Per asset, once 48 closes exist: buy 30% of total holdings
  when `close > max(close[-49:-1]) × 1.01`. Warmup: once 12 closes exist
  the same rule applies against the running high with a 2% margin, so a
  violent move in the first 12 hours is not missed entirely.
* **Exits.** Sell 100% when `close < min(close[-49:-1])` (trend broken),
  or when total holdings fall 3% below their peak (portfolio drawdown
  guard — everything back to BTC).
* **Sizing.** 30% per asset, 90% maximum invested across ETH/SOL/RAY.
  A buy is issued only if it fits in the free BTC balance with 5%
  headroom, so the engine never rejects it for insufficient BTC.
* **Fill tracking.** An order decided on a line fills at that asset's
  next candle open iff the next line closes exactly 15 minutes later;
  a later line means the order was rejected (no candle) and nothing
  changed. The bot tracks its own BTC balance and quantities from the
  lines it sees, using the same integer arithmetic as the engine, so its
  books stay exact and its sizing decisions use the true equity.

## What it does not do

No shorting (the protocol has none), no leverage, no look-ahead (only
closes already seen), no fitted parameters beyond the four above
(48 / 1% / 30% / 3%), no randomness, no network, no files. Standard
library only; `python3 -P -s main.py` answers every line and exits at
end of input.
