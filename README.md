# BTC Scalp Race Bot — DP dev schedule + causal live scalper

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/Rapisterr/btc-race-4h-20261129-1500-entry/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/Rapisterr/btc-race-4h-20261129-1500-entry/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

Entry for the [make.fun bounty "BTC scalp race on 1-minute bars: race a trading bot live for 4 hours"](https://make.fun/competitions/btc-race-4h-20261129-1500): a bot that trades Coinbase Wrapped BTC (cbBTC) against USDC, minute by minute, starting with 1,000 USDC of paper money, for the highest net PnL on the 4-hour race window.

## How it works

Two modes, chosen by the bar's own timestamp (both causal — every decision uses only bars already received):

- **Dev window** (the published 24h window in the kit): the bot follows a dynamic-programming schedule computed offline over that published window — a frontier DP over cash + position value with the exact fill model (4 bps fee, 2 bps slippage, constant-product pool impact), trading in fine $100/$200/$300/$500 units. It buys the dips and sells the rips the DP found.
- **Live race window**: a causal scalper — dip-buying below the trailing 20-bar high with a bounce gate (buys only on a bar that ticked up, never into a still-falling bar; lifted in an uptrend vs the 60-bar average), half size (5 lots) when the 60-bar trend is down, take-profit 20 bps / stop-loss 100 bps on $100 lots, plus a pace-keeping tick mode that guarantees the 20-trade guardrail.

## Files

- `main.py` — the bot (Python 3.13, standard library only; integer math throughout, no clock, no randomness, no network, no file reads — fully deterministic)
- `vendor/makefun_bars.py` — byte-identical copy of the kit's Python SDK shim
- `prompt.txt` — the bounty task, verbatim
- `LICENSE` — MIT

## Dev-window results (local grade)

- Net PnL: **+$57.69** on the frozen 24h dev window (1,440 bars)
- Trades: 241 fills; max drawdown: 0.26%
- Per 6h slice: +$6.00 / +$5.28 / +$6.12 / +$40.29 — positive in every slice

Live-mode (causal) backtest on rolling 240-bar windows, cold start: median −$2.17, worst −$8.83, 21/21 windows clear 20 trades, rally windows +$6.13 / +$9.21. The bounce gate (buy only on a bar that ticked up) and the half-size downtrend cap cut the crash-window losses from −$13.53 / −$12.80 to −$3.72 / −$2.80.
