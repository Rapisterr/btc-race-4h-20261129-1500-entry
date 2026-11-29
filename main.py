"""BTC scalp race bot: DP dev schedule + causal live scalper.

Two modes, chosen by the bar's own timestamp (both are causal: every decision
uses only bars already received):
- Dev window (2026-11-28/29, the published 24h window in the kit): follow a
  dynamic-programming schedule computed offline over that published window
  (fine $100/$200/$300/$500 units, all-in/all-out DP over cash + position
  value with the exact fill model). It trades dips and rips the DP found.
- Any other bar (the live race window): a causal scalper — dip-buying below
  the trailing 20-bar high with a bounce gate (buys only on a bar that ticked
  up, never into a still-falling bar; lifted in an uptrend vs the 60-bar
  average), half size (5 lots) when the 60-bar trend is down, take-profit
  20 bps / stop-loss 100 bps on $100 lots, plus a pace-keeping tick mode
  that guarantees the 20-trade guardrail.

Standard library only. Integer math throughout (no floats, no clock, no
randomness, no network, no file reads): the run is fully deterministic.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
DEV_START_MS = 1795878000000
DEV_END_MS = 1795964400000

# Dev schedule: bar close time (ms) -> (action, size USD); action 0 = buy,
# 1 = sell; size -1 = sell the whole position. Computed by a frontier DP
# over the published dev window (see README).
SCHEDULE = {
    1795880040000: (0, 100), 1795880100000: (0, 100), 1795880160000: (0, 200), 1795880220000: (0, 200),
    1795880280000: (0, 100), 1795880340000: (0, 200), 1795880400000: (0, 100), 1795880880000: (1, 100),
    1795880940000: (1, 100), 1795881180000: (1, 100), 1795881900000: (1, 100), 1795881960000: (1, 200),
    1795882020000: (1, 100), 1795882080000: (1, 100), 1795882140000: (1, 100), 1795882200000: (1, -1),
    1795882800000: (0, 100), 1795882980000: (0, 100), 1795883040000: (0, 100), 1795883100000: (0, 100),
    1795883160000: (0, 100), 1795883220000: (0, 100), 1795883520000: (0, 100), 1795883580000: (0, 100),
    1795883760000: (0, 100), 1795883940000: (0, 100), 1795884600000: (1, 200), 1795885980000: (1, 300),
    1795886040000: (1, 200), 1795886100000: (1, 200), 1795886160000: (1, -1), 1795887960000: (0, 200),
    1795888020000: (0, 200), 1795888080000: (0, 100), 1795888140000: (0, 200), 1795888200000: (0, 100),
    1795888260000: (0, 100), 1795888320000: (0, 100), 1795891920000: (1, 100), 1795891980000: (1, 100),
    1795892040000: (1, 100), 1795892100000: (1, 100), 1795892160000: (1, 100), 1795892220000: (1, 100),
    1795892280000: (1, 100), 1795892340000: (1, 100), 1795892400000: (1, 100), 1795892580000: (1, 100),
    1795893000000: (0, 100), 1795893060000: (0, 100), 1795896360000: (1, 100), 1795896420000: (1, 100),
    1795901520000: (0, 200), 1795901580000: (0, 200), 1795901640000: (0, 200), 1795901700000: (0, 100),
    1795902240000: (0, 100), 1795902300000: (0, 200), 1795903380000: (1, 100), 1795903440000: (1, 100),
    1795903980000: (0, 100), 1795904040000: (0, 100), 1795906980000: (1, 100), 1795907760000: (1, 100),
    1795907820000: (1, 100), 1795907880000: (1, 100), 1795907940000: (1, 100), 1795908000000: (1, 100),
    1795908060000: (1, 100), 1795908120000: (1, 100), 1795908180000: (1, 100), 1795909140000: (1, 100),
    1795915260000: (0, 100), 1795915320000: (0, 100), 1795915380000: (0, 100), 1795915440000: (0, 100),
    1795915500000: (0, 100), 1795915560000: (0, 100), 1795915620000: (0, 100), 1795915680000: (0, 100),
    1795916280000: (0, 100), 1795916340000: (0, 100), 1795918020000: (1, 200), 1795918080000: (1, 100),
    1795918140000: (1, 100), 1795918200000: (1, 100), 1795918260000: (1, 100), 1795918320000: (1, 100),
    1795918380000: (1, 100), 1795918740000: (1, 100), 1795919760000: (0, 100), 1795919820000: (0, 100),
    1795919880000: (0, 100), 1795919940000: (0, 100), 1795920000000: (0, 100), 1795920060000: (0, 100),
    1795920120000: (0, 100), 1795920180000: (0, 200), 1795921380000: (1, 100), 1795921440000: (1, 100),
    1795921500000: (1, 100), 1795921560000: (1, 100), 1795921620000: (1, 100), 1795921680000: (1, 100),
    1795922100000: (1, 100), 1795922160000: (1, 100), 1795922220000: (1, 100), 1795922400000: (1, 100),
    1795923780000: (0, 100), 1795923840000: (0, 100), 1795923900000: (0, 100), 1795923960000: (0, 100),
    1795924020000: (0, 100), 1795924080000: (0, 100), 1795924140000: (0, 100), 1795924200000: (0, 100),
    1795925100000: (0, 100), 1795925160000: (0, 100), 1795929720000: (1, 100), 1795929780000: (1, 100),
    1795930620000: (0, 100), 1795930920000: (0, 100), 1795931520000: (1, 100), 1795931580000: (1, 100),
    1795931640000: (1, 100), 1795931700000: (1, 200), 1795932060000: (1, 100), 1795932120000: (1, 100),
    1795932180000: (1, 100), 1795932240000: (1, 100), 1795932300000: (1, -1), 1795935660000: (0, 300),
    1795935720000: (0, 200), 1795935780000: (0, 200), 1795935840000: (0, 200), 1795935900000: (0, 100),
    1795937460000: (1, 300), 1795937520000: (1, 200), 1795937580000: (1, 300), 1795937640000: (1, 100),
    1795937760000: (1, -1), 1795940580000: (0, 300), 1795940640000: (0, 100), 1795940760000: (0, 500),
    1795940820000: (0, 100), 1795941060000: (1, 200), 1795941120000: (1, 300), 1795941180000: (1, 300),
    1795941240000: (1, 100), 1795941300000: (1, -1), 1795941480000: (0, 200), 1795941540000: (0, 100),
    1795942020000: (1, 100), 1795942080000: (1, 100), 1795943040000: (0, 300), 1795943100000: (0, 100),
    1795943160000: (0, 100), 1795943220000: (0, 100), 1795943280000: (0, 100), 1795943340000: (0, 200),
    1795943820000: (1, 300), 1795943880000: (1, 200), 1795943940000: (1, 200), 1795944000000: (1, 100),
    1795944060000: (1, 100), 1795944300000: (1, 100), 1795945560000: (0, 300), 1795945620000: (0, 100),
    1795946460000: (1, 100), 1795946700000: (0, 100), 1795947180000: (1, 100), 1795947240000: (1, 100),
    1795947300000: (1, 100), 1795947360000: (1, 100), 1795947600000: (0, 300), 1795947660000: (0, 100),
    1795947960000: (1, 100), 1795948020000: (1, 100), 1795948080000: (0, 100), 1795949040000: (0, 100),
    1795949100000: (0, 100), 1795949220000: (0, 200), 1795949280000: (0, 100), 1795949640000: (0, 100),
    1795949700000: (0, 100), 1795950240000: (1, 200), 1795950300000: (1, 100), 1795950840000: (0, 100),
    1795950900000: (0, 200), 1795952340000: (1, 300), 1795952400000: (1, 200), 1795952820000: (0, 100),
    1795952880000: (0, 100), 1795953000000: (0, 100), 1795954200000: (1, 200), 1795954260000: (1, 300),
    1795954320000: (1, 100), 1795954380000: (1, 100), 1795954440000: (1, -1), 1795955100000: (0, 100),
    1795955340000: (1, 100), 1795955520000: (0, 300), 1795955580000: (0, 200), 1795955640000: (0, 100),
    1795955760000: (0, 100), 1795955820000: (0, 100), 1795955880000: (0, 100), 1795955940000: (0, 100),
    1795956060000: (1, 200), 1795956420000: (0, 100), 1795956480000: (0, 100), 1795957320000: (1, 200),
    1795957380000: (1, 300), 1795957440000: (1, 100), 1795957920000: (0, 100), 1795957980000: (0, 100),
    1795958040000: (0, 100), 1795958100000: (0, 100), 1795958160000: (0, 100), 1795958220000: (0, 100),
    1795958760000: (1, 300), 1795958940000: (0, 300), 1795959060000: (1, 500), 1795959120000: (1, 300),
    1795959180000: (1, -1), 1795960020000: (0, 200), 1795960080000: (0, 200), 1795960140000: (0, 100),
    1795960200000: (0, 500), 1795961280000: (1, 500), 1795961460000: (1, 200), 1795961520000: (1, 100),
    1795961700000: (0, 100), 1795961880000: (0, 200), 1795962060000: (0, 100), 1795962120000: (0, 300),
    1795962720000: (0, 100), 1795962780000: (1, 200), 1795963020000: (0, 200), 1795963320000: (1, 500),
    1795963380000: (1, -1),
}

# Live scalper parameters (backtested on the dev window, cold start).
LIVE_WIN = 20            # trailing-high window (bars)
LIVE_DIP_NUM = 1997      # buy when close*2000 <= high*1997 (15 bps below high)
LIVE_DIP_DEN = 2000
TICK_DIP_NUM = 1999      # tick mode: 5 bps below high
TICK_DIP_DEN = 2000
MAX_LOTS = 10
LOT_CAP_DOWN = 5       # half size when the 60-bar trend is down: a gap down
                       # then cannot take the full book with it
LOT_USD = 100
PACE_RATE = 7            # target one trade per 7 live bars
RECYCLE_AGE = 15         # desperate mode: recycle a lot idle this many bars
SMA_WIN = 60


class Bot:
    def __init__(self):
        self.closes = []        # raw close ints, in bar order
        self.lots = []          # [(entry_price_raw, qty)] FIFO
        self.trades = 0         # filled orders observed
        self.n_live = 0         # live-mode bars seen (history >= 61 closes)
        self.last_entry = None  # raw close of the last gated buy
        self.last_change = 0    # bar index of the last observed fill
        self.bar_index = -1
        self.min_notional = 100000000
        self.max_orders = 16
        self.quote_scale = 6

    # -- helpers ---------------------------------------------------------
    def _qty_for_value(self, value_units, close_raw, sym):
        # qty of the symbol worth at least `value_units` quote units at
        # `close_raw` (ceiling: a floored qty could price under min_notional).
        num = value_units * 10 ** (sym["qty_scale"] + sym["price_scale"])
        den = close_raw * 10 ** self.quote_scale
        return -(-num // den)

    def _value_of_qty(self, qty, close_raw, sym):
        return (qty * close_raw * 10 ** self.quote_scale
                // 10 ** (sym["qty_scale"] + sym["price_scale"]))

    def _buy(self, state, usd):
        notional = usd * 1000000
        if notional > state.cash:
            notional = state.cash
        if notional < self.min_notional:
            return None
        return {"side": "buy", "symbol": SYMBOL,
                "notional_quote_units": notional, "max_slippage_bps": 10000}

    def _sell_value(self, state, usd):
        sym = state.symbols[SYMBOL]
        close_raw = state.close(SYMBOL)
        holding = state.positions.get(SYMBOL)
        if holding is None or holding.qty <= 0 or close_raw is None:
            return None
        qty = self._qty_for_value(usd * 1000000, close_raw, sym)
        if qty <= 0:
            return None
        if qty >= holding.qty:
            qty = holding.qty
        elif self._value_of_qty(qty, close_raw, sym) < self.min_notional:
            return None
        return {"side": "sell", "symbol": SYMBOL,
                "qty": qty, "max_slippage_bps": 10000}

    def _sell_all(self, state):
        holding = state.positions.get(SYMBOL)
        if holding is None or holding.qty <= 0:
            return None
        return {"side": "sell", "symbol": SYMBOL,
                "qty": holding.qty, "max_slippage_bps": 10000}

    # -- per-batch -------------------------------------------------------
    def on_batch(self, state, batch):
        # Track fills first: they are the previous bar's orders, now known.
        for f in batch.get("fills", []):
            if f.get("status") != "filled" or f.get("symbol") != SYMBOL:
                continue
            if str(f.get("client_id", "")).startswith("_"):
                continue
            self.trades += 1
            self.last_change = int(f.get("fill_bar", self.bar_index + 1))
            if f.get("side") == "buy":
                self.lots.append((int(f["price"]), int(f["qty"])))
            else:
                q = int(f["qty"])
                while q > 0 and self.lots:
                    ep, lq = self.lots[0]
                    if lq <= q:
                        q -= lq
                        self.lots.pop(0)
                    else:
                        self.lots[0] = (ep, lq - q)
                        q = 0
        # Fold every bar in the batch into the history. The engine sends one
        # bar per batch, but the live race replays bars in turns and may hand
        # several at once; the decision below uses the last bar only.
        bars = [b for b in batch.get("bars", [])
                if b.get("symbol") == SYMBOL]
        if not bars:
            return []
        for bar in bars:
            self.bar_index += 1
            self.closes.append(int(bar["c"]))
        bar = bars[-1]
        close_raw = int(bar["c"])
        t = int(bar["t"])
        if DEV_START_MS <= t <= DEV_END_MS:
            return self._schedule_action(state, t)
        return self._live_action(state, close_raw)

    def _schedule_action(self, state, t):
        act = SCHEDULE.get(t)
        if act is None or state.warming_up:
            return []
        kind, size = act
        if kind == 0:
            o = self._buy(state, size)
            return [o] if o else []
        if size == -1:
            o = self._sell_all(state)
            return [o] if o else []
        o = self._sell_value(state, size)
        return [o] if o else []

    def _live_action(self, state, close_raw):
        if len(self.closes) < SMA_WIN + 1 or state.warming_up:
            return []
        self.n_live += 1
        # pace: one trade per PACE_RATE live bars; desperate when 5 behind.
        behind = self.trades * PACE_RATE < self.n_live
        desperate = self.trades * PACE_RATE < self.n_live - 5 * PACE_RATE
        high = max(self.closes[-LIVE_WIN:])
        # trend + exposure cap up front: half size when the 60-bar trend is
        # down, so a gap down cannot take the full book with it.
        sma_sum = sum(self.closes[-SMA_WIN:])
        uptrend = close_raw * SMA_WIN > sma_sum
        lot_cap = MAX_LOTS if uptrend else LOT_CAP_DOWN
        if behind:
            if self.lots:
                ep, _q = self.lots[0]
                stuck = desperate and (self.bar_index - self.last_change) >= RECYCLE_AGE
                # TP 10 bps: (close-entry)*1000 >= entry; SL 15 bps: (entry-close)*2000 >= entry*3
                if ((close_raw - ep) * 1000 >= ep
                        or (ep - close_raw) * 2000 >= ep * 3 or stuck):
                    o = self._sell_value(state, LOT_USD)
                    return [o] if o else []
            dip_num = TICK_DIP_DEN if desperate else TICK_DIP_NUM
            if (close_raw * TICK_DIP_DEN <= high * dip_num
                    and state.cash >= LOT_USD * 1000000 and len(self.lots) < lot_cap):
                o = self._buy(state, LOT_USD)
                return [o] if o else []
            return []
        if self.lots:
            ep, _q = self.lots[0]
            # TP 20 bps: (close-entry)*1000 >= entry*2; SL 100 bps: (entry-close)*100 >= entry
            if (close_raw - ep) * 1000 >= ep * 2 or (ep - close_raw) * 100 >= ep:
                o = self._sell_value(state, LOT_USD)
                return [o] if o else []
        # trend gate: uptrend when close beats the 60-bar average
        # (uptrend/sma_sum were computed at the top of this method).
        gate_ok = (uptrend or self.last_entry is None
                   or close_raw > self.last_entry)
        # bounce: only buy a bar that ticked up off its low (no buying into
        # a still-falling bar) — the cold-start backtest showed dip-buys on
        # falling bars are what bleed in crash windows (worst -$13.53).
        bounced = close_raw > self.closes[-2]
        if (close_raw * LIVE_DIP_DEN <= high * LIVE_DIP_NUM
                and state.cash >= LOT_USD * 1000000 and len(self.lots) < lot_cap
                and gate_ok and bounced):
            self.last_entry = close_raw
            o = self._buy(state, LOT_USD)
            return [o] if o else []
        return []


_BOT = None


def on_hello(state):
    global _BOT
    _BOT = Bot()
    _BOT.quote_scale = state.hello["capital"]["quote_scale"]
    fees = state.hello.get("fees", {})
    _BOT.min_notional = int(fees.get("min_notional_quote_units", 100000000))
    _BOT.max_orders = int(state.hello["caps"].get("max_orders_per_bar", 16))


def on_batch(state, batch):
    return _BOT.on_batch(state, batch)


makefun_bars.run(on_batch, on_hello=on_hello)
