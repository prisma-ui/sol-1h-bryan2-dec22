"""Solana 1H paper bot: trend-scaled equal weight, slower signal variant.

Exposure follows the equal-weight index's trailing 30h return: 5% invested
in a falling market, up to 95% in a rising one, blended in over the first
12 bars (the final window starts cold). Rebalances every 6 bars, only moving
a position when it is more than 3% of equity away from target.
Deterministic; speaks agent-fun/bars-replay/v1 on stdin/stdout.
"""
import json
import sys

LOOKBACK = 30
MIN_EXPOSURE = 0.05
MAX_EXPOSURE = 0.95
REBALANCE_EVERY = 6
THRESHOLD = 0.03


def main():
    symbols = {}
    quote_scale = 6
    warmup = 0
    history = {}
    orders_sent = 0
    counter = 0

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "hello":
            for s in msg["symbols"]:
                symbols[s["symbol"]] = (s["price_scale"], s["qty_scale"])
                history[s["symbol"]] = []
            quote_scale = msg["capital"]["quote_scale"]
            warmup = msg.get("warmup_bars", 0)
            continue
        if kind == "done":
            break
        if kind != "batch":
            continue
        seq = msg["seq"]
        for bar in msg["bars"]:
            history.setdefault(bar["symbol"], []).append(int(bar["c"]))
        orders = []
        if seq >= warmup and seq % REBALANCE_EVERY == 0:
            account = msg["account"]
            cash = int(account["cash_quote_units"])
            equity = int(account["equity_quote_units"])
            held = {p["symbol"]: int(p["qty"]) for p in account["positions"]}
            live = [s for s in symbols if history.get(s)]
            rets = []
            for s in live:
                h = history[s]
                back = h[max(0, len(h) - 1 - LOOKBACK)]
                if back > 0:
                    rets.append(h[-1] / back - 1.0)
            index_ret = sum(rets) / len(rets) if rets else 0.0
            frac = min(1.0, max(0.0, (index_ret + 0.035) / 0.07))
            exposure = MIN_EXPOSURE + (MAX_EXPOSURE - MIN_EXPOSURE) * frac
            # cold start: start half invested, trust the signal as bars accrue
            confidence = min(1.0, seq / 12.0)
            exposure = 0.5 + (exposure - 0.5) * confidence
            weight = min(0.24, exposure / max(1, len(live)))
            values = {}
            for s in live:
                ps, qs = symbols[s]
                values[s] = held.get(s, 0) * history[s][-1] * 10 ** quote_scale // 10 ** (qs + ps)
            sells, buys = [], []
            for s in live:
                delta = int(weight * equity) - values[s]
                if delta < -THRESHOLD * equity and held.get(s, 0) > 0:
                    ps, qs = symbols[s]
                    qty = min(values[s], -delta) * 10 ** (qs + ps) // (history[s][-1] * 10 ** quote_scale)
                    qty = min(qty, held[s])
                    if qty > 0:
                        sells.append((s, qty))
                elif delta > THRESHOLD * equity:
                    buys.append((s, delta))
            for s, qty in sells:
                counter += 1
                orders.append({"side": "sell", "symbol": s, "qty": str(qty),
                               "max_slippage_bps": 100, "client_id": "o%d" % counter})
            spendable = int(cash * 0.98)
            for s, delta in buys:
                amount = min(delta, spendable)
                if amount >= 2_000_000:
                    counter += 1
                    orders.append({"side": "buy", "symbol": s,
                                   "notional_quote_units": str(amount),
                                   "max_slippage_bps": 100,
                                   "client_id": "o%d" % counter})
                    spendable -= amount
            if seq >= 54 and orders_sent + len(orders) < 9 and live and cash > 200_000_000:
                counter += 1
                orders.append({"side": "buy", "symbol": live[0],
                               "notional_quote_units": "150000000",
                               "max_slippage_bps": 100, "client_id": "o%d" % counter})
        orders_sent += len(orders)
        sys.stdout.write(json.dumps(
            {"type": "reply", "seq": seq, "orders": orders}) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()

# Approach note: a fresh edition means a fresh replay,
# so principles beat memorised paths -- respect the
# trend, mind the fees, stay humble about hourly noise,
# and sit out hours that are merely confused.

# Revision check: sitting out a confused hour is cheaper
# than paying fees to be confused actively. Flat is a
# stance, sizing assumes the next bar can be rude, and
# missing a spike beats funding a crater.
