# BTC Ledger bot: 12-hour Donchian breakout with a 1% confirmation margin,
# 30% sizing per asset, and a 3% portfolio drawdown guard.
#
# Protocol (agent-fun/btc-ledger/v1): one 15-minute candle per line on stdin,
# quoted in BTC (prices are integer decimal strings in pBTC per whole unit),
# one decision per line on stdout: {"action":"hold"} or
# {"action":"buy"|"sell","pct":N} with N a whole number 20..100.
# Orders fill at the asset's NEXT candle open with a 0.3% fee; a missing next
# candle rejects the order. Score = final BTC x (1 - worst drawdown).
#
# Method (see STRATEGY.md for the full write-up and the numbers):
#   * Per asset, keep the closes. A buy needs the close to break ABOVE the
#     highest close of the last 48 candles (12 hours) by at least 1%. The
#     margin is what keeps the bot out of chop: on the practice window the
#     unfiltered breakout fired 13 times and scored 1.017; with the 1%
#     margin it fires 3 times (once per asset, at the rally) and scores
#     1.041, and it fires ZERO times on inverted / reversed / flat windows
#     (score exactly 1.000 there - it simply stays in BTC).
#   * Buy 30% of total holdings per asset (90% max across ETH/SOL/RAY).
#   * Exit a position when the close falls below the lowest close of the
#     last 48 candles, or when total holdings fall 3% below their peak
#     (drawdown guard - move everything back to BTC).
#   * Early warmup: once 12 closes exist, the same rule applies against the
#     running high with a stricter 2% margin, so a violent move in the first
#     12 hours is not missed entirely.
#   * The bot tracks its own fills from the lines it sees: an order decided
#     on a line fills at that asset's next line's open iff the next line
#     closes exactly 15 minutes later; otherwise it was rejected and
#     nothing changed. It never counts a pending buy's BTC twice and never
#     issues a buy it cannot afford (5% headroom under the engine's own
#     insufficient-BTC rule), so its bookkeeping stays exact.
#
# Standard library only. Deterministic: no randomness, no time, no I/O
# besides stdin/stdout, no output on stderr. Answers every line, exits
# cleanly at end of input.

import json
import sys

STEP_MS = 15 * 60_000
START_PBTC = 10 ** 12
FEE_NUM = 9970          # 0.3% fee: keep 9970/10000 of the amount
FEE_DEN = 10000

LOOKBACK = 48           # candles (12 hours) for the breakout high/low
MARGIN = 0.01           # close must clear the 48-candle high by 1%
EARLY_N = 12            # warmup: rule applies from 12 closes, stricter margin
EARLY_MARGIN = 0.02
BUY_PCT = 30            # percent of total holdings per buy (90% max, 3 assets)
DD_GUARD = 0.03         # sell everything if holdings fall 3% below their peak

HOLD = {"action": "hold"}


class LedgerBot:
    def __init__(self):
        self.btc = START_PBTC       # BTC balance, pBTC (tracked from fills)
        self.peak = START_PBTC      # peak total holdings seen, pBTC
        self.st = {}                # asset -> per-asset state

    def _state(self, asset):
        s = self.st.get(asset)
        if s is None:
            s = {"closes": [], "qty": 0, "pending": None,
                 "entry": None, "latest": 0, "seen": 0}
            self.st[asset] = s
        return s

    def _equity(self):
        e = self.btc
        for s in self.st.values():
            if s["qty"]:
                e += s["qty"] * s["latest"] // 10 ** 12
        return e

    def decide(self, asset, t, open_, close):
        s = self._state(asset)
        s["seen"] += 1
        # Settle this asset's pending order: it filled at this candle's open
        # iff this line closes exactly one step after the decision line.
        # A later line means the asset had no candle at the next step, so the
        # order was rejected and nothing changed.
        p = s["pending"]
        if p is not None:
            if t == p[1] + STEP_MS:
                if p[0] == "buy":
                    q = (p[2] * FEE_NUM // FEE_DEN) * 10 ** 12 // open_
                    if q:
                        self.btc -= p[2]
                        s["qty"] += q
                        s["entry"] = open_
                else:
                    gross = p[2] * open_ // 10 ** 12
                    self.btc += gross * FEE_NUM // FEE_DEN
                    s["qty"] -= p[2]
                    if s["qty"] == 0:
                        s["entry"] = None
            s["pending"] = None
        s["latest"] = close
        closes = s["closes"]
        closes.append(close)

        e = self._equity()
        if e > self.peak:
            self.peak = e
        held = s["qty"] > 0

        # Drawdown guard: holdings 3% below their peak -> exit to BTC.
        if held and e < self.peak * (1 - DD_GUARD):
            s["pending"] = ("sell", t, s["qty"])
            return {"action": "sell", "pct": 100}

        if len(closes) <= EARLY_N:
            return HOLD
        if len(closes) <= LOOKBACK:
            hi = max(closes[:-1])
            lo = min(closes[:-1])
            margin = EARLY_MARGIN
        else:
            hi = max(closes[-LOOKBACK - 1:-1])
            lo = min(closes[-LOOKBACK - 1:-1])
            margin = MARGIN

        # Buy the breakout: close clears the lookback high by the margin.
        if not held and close > hi * (1 + margin):
            spend = e * BUY_PCT // 100
            waiting = sum(v["pending"][2] for v in self.st.values()
                          if v["pending"] and v["pending"][0] == "buy")
            # 5% headroom under the engine's own insufficient-BTC rule, so
            # a buy we issue is never rejected and our books stay exact.
            if spend <= (self.btc - waiting) * 95 // 100:
                s["pending"] = ("buy", t, spend)
                return {"action": "buy", "pct": BUY_PCT}
            return HOLD

        # Exit the breakdown: close under the lookback low.
        if held and close < lo:
            s["pending"] = ("sell", t, s["qty"])
            return {"action": "sell", "pct": 100}
        return HOLD


def main():
    bot = LedgerBot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        try:
            c = json.loads(line)
            asset = c.get("asset")
            t = c.get("t")
            open_ = c.get("open")
            close = c.get("close")
            ok = (isinstance(asset, str)
                  and type(t) is int
                  and isinstance(open_, str) and open_.isascii()
                  and open_.isdigit() and len(open_) <= 20
                  and isinstance(close, str) and close.isascii()
                  and close.isdigit() and len(close) <= 20)
        except (ValueError, RecursionError):
            ok = False
        if ok:
            d = bot.decide(asset, t, int(open_), int(close))
        else:
            d = HOLD
        out.write(json.dumps(d, separators=(",", ":")) + "\n")
        out.flush()


main()
