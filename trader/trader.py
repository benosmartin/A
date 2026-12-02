#!/usr/bin/env python3
"""ASX paper-trading bot: real prices from ASX's public feed, make-believe money.

One run = one hourly check-in:
  1. fetch live quotes for the watchlist
  2. if the ASX is open, apply the balanced strategy (stops, rotation, entries)
  3. value the portfolio, append history, rewrite REPORT.md

State lives in trader/state/ and is committed after every run.
"""
import csv
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, time as dtime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "state")
PORTFOLIO = os.path.join(STATE, "portfolio.json")
STATS_CACHE = os.path.join(STATE, "stats_cache.json")
SNAPSHOTS = os.path.join(STATE, "price_snapshots.csv")
TRADES = os.path.join(STATE, "trades.csv")
EQUITY = os.path.join(STATE, "equity.csv")
REPORT = os.path.join(HERE, "REPORT.md")

API = "https://asx.api.markitdigital.com/asx-research/1.0/companies/{}/{}"
SYD = ZoneInfo("Australia/Sydney")

START_CASH = 1000.00
BROKERAGE = 3.00          # flat A$ per trade (typical low-cost ASX broker)
MAX_POSITIONS = 5
TARGET_WEIGHT = 0.19      # of equity per position, ~5% left as cash buffer
MAX_PER_SECTOR = 2
STOP_LOSS = -0.05         # sell if 5% below entry
TRAIL_ARM = 0.04          # once up 4% from entry...
TRAIL_STOP = -0.04        # ...sell if it falls 4% from its peak
MIN_HOLD_RUNS = 7         # hold at least ~a trading day (7 runs/day) before rotating out
# Aggressive "spare cash" slot (user request): leftover cash goes into the
# single strongest name, held or not, protected by tighter stops.
AGGRO_MIN_CASH = 80.0     # only deploy if at least this much cash is idle
AGGRO_MIN_SCORE = 2.0     # and the best name is clearly strong
AGGRO_MAX_POS = 0.30      # spare-cash buy can't push one stock above 30% of equity
AGGRO_MAX_SECTOR = 0.35   # ...or one sector above 35% of equity
AGGRO_STOP = -0.03
AGGRO_TRAIL_ARM = 0.03
AGGRO_TRAIL_STOP = -0.03
MOVE_CAP = 6.0            # cap (%) on today's move and on own trend inside the score
GAP_MAX = 10.0            # never buy a name up more than this % today (news/takeover spikes)
ROTATE_MARGIN = 5.0       # candidate must beat holding's score by this much (a swap costs A$6)

# Endgame (challenge ends Mon 7 Dec ~11am, holdings valued at bid, no liquidation):
# from Fri 4 Dec noon, protect winners harder and stop paying fees on new trades.
ENDGAME_START = datetime(2026, 12, 4, 12, 0, tzinfo=ZoneInfo("Australia/Sydney"))
ENDGAME_TRAIL_ARM = 0.02  # winners up 2%+ ...
ENDGAME_TRAIL_STOP = -0.02  # ...sell if they give back 2% from peak
ENDGAME_MIN_SCORE = 6.0   # only exceptional names may be bought; no rotation

# Liquid ASX names across sectors, plus broad ETFs. Bad/retired codes are skipped.
WATCHLIST = [
    "BHP", "RIO", "FMG", "S32", "MIN", "PLS", "IGO", "LYC", "NST", "EVN", "WHC",
    "CBA", "WBC", "NAB", "ANZ", "MQG", "QBE", "SUN", "IAG",
    "CSL", "RMD", "COH", "SHL",
    "WES", "WOW", "COL", "JBH", "ALL", "QAN", "BXB",
    "TLS", "REA", "CAR", "SEK", "XRO", "WTC", "PME", "NXT", "TNE", "CPU",
    "WDS", "STO", "ORG", "AGL",
    "GMG", "TCL",
    "IOZ", "NDQ", "QUAL", "GOLD",
]


def get_json(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.load(r)["data"]


def load(path, default):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return default


def save(path, obj):
    with open(path, "w") as f:
        json.dump(obj, f, indent=2, sort_keys=True)


def append_csv(path, header, row):
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(header)
        w.writerow(row)


def market_open(now):
    return now.weekday() < 5 and dtime(10, 0) <= now.time() < dtime(16, 0)


def day_fraction(now):
    """Share of the 10:00-16:00 session elapsed (for pro-rating volume)."""
    mins = (now.hour - 10) * 60 + now.minute
    return min(max(mins / 360, 0.05), 1.0)


def fetch_quotes(now):
    cache = load(STATS_CACHE, {})
    today = now.date().isoformat()
    quotes = {}
    for code in WATCHLIST:
        try:
            h = get_json(API.format(code.lower(), "header"))
            st = cache.get(code)
            if not st or st.get("_date") != today:
                k = get_json(API.format(code.lower(), "key-statistics"))
                st = {
                    "_date": today,
                    "high52": k.get("priceFiftyTwoWeekHigh"),
                    "low52": k.get("priceFiftyTwoWeekLow"),
                    "avgvol": k.get("volumeAverage"),
                    "close": k.get("priceClose"),
                }
                cache[code] = st
                time.sleep(0.2)
            last = h.get("priceLast")
            if not last:
                continue
            bid, ask, vol = h.get("priceBid"), h.get("priceAsk"), h.get("volume") or 0
            # Pre-open auction / no trading yet: bid > ask (crossed) or no volume.
            # Such quotes are not tradeable; value at last and don't trade the name.
            stale = not bid or not ask or bid > ask or vol == 0
            if stale:
                bid = ask = last
            quotes[code] = {
                "name": h.get("displayName", code),
                "sector": h.get("sector") or "Other",
                "last": last,
                "bid": bid,
                "ask": ask,
                "stale": stale,
                "chg_pct": h.get("priceChangePercent") or 0.0,
                "volume": h.get("volume") or 0,
                **st,
            }
        except Exception as e:  # noqa: BLE001 - skip any ticker that fails
            print(f"  skip {code}: {e}", file=sys.stderr)
        time.sleep(0.2)
    save(STATS_CACHE, cache)
    return quotes


def past_prices(code, now, lookback_runs=6):
    """Our own hourly history: price from ~lookback_runs trading snapshots ago."""
    if not os.path.exists(SNAPSHOTS):
        return None
    rows = []
    with open(SNAPSHOTS) as f:
        for r in csv.DictReader(f):
            if r["code"] == code and r["market_open"] == "1":
                rows.append(float(r["last"]))
    if len(rows) < 2:
        return None
    return rows[-min(lookback_runs, len(rows))]


def score(code, q, now):
    """Balanced momentum score: today's move (volume-confirmed), our own multi-hour
    trend, and where price sits in its 52-week range."""
    vol_ratio = 1.0
    if q.get("avgvol"):
        vol_ratio = q["volume"] / (q["avgvol"] * day_fraction(now))
    vol_conf = min(max(vol_ratio, 0.5), 2.0)
    clip = lambda x: max(-MOVE_CAP, min(MOVE_CAP, x))
    s = 0.5 * clip(q["chg_pct"]) * vol_conf

    prev = past_prices(code, now)
    if prev:
        s += 0.8 * clip((q["last"] / prev - 1) * 100)

    hi, lo = q.get("high52"), q.get("low52")
    if hi and lo and hi > lo:
        pos = (q["last"] - lo) / (hi - lo)
        s += 3 * (pos - 0.5)
        if pos > 0.98:          # right at the high: chase risk
            s -= 1.0
    return round(s, 3)


def trade(pf, side, code, shares, price, reason, now):
    gross = shares * price
    if side == "BUY":
        pf["cash"] -= gross + BROKERAGE
        pos = pf["positions"].setdefault(code, {"shares": 0, "cost": 0.0, "px_cost": 0.0})
        pos["cost"] += gross + BROKERAGE      # true cost basis, fees included (for P/L)
        pos["px_cost"] += gross               # share price only (for stops)
        pos["shares"] += shares
        pos["entry"] = pos["px_cost"] / pos["shares"]
        pos["peak"] = max(pos.get("peak", 0), price)
        pos["bought_run"] = pf["trading_runs"]
    else:
        pos = pf["positions"].pop(code)
        pf.setdefault("sold_run", {})[code] = pf["trading_runs"]
        proceeds = gross - BROKERAGE
        pf["cash"] += proceeds
        pf["realized"] += proceeds - pos["cost"]
    pf["cash"] = round(pf["cash"], 2)
    append_csv(TRADES, ["time", "side", "code", "shares", "price", "value", "fee", "reason"],
               [now.isoformat(timespec="minutes"), side, code, shares, price,
                round(gross, 2), BROKERAGE, reason])
    print(f"  {side} {shares} {code} @ {price:.3f}  ({reason})")


def run_strategy(pf, quotes, now):
    scores = {c: score(c, q, now) for c, q in quotes.items() if not q.get("stale")}
    # names that spiked >GAP_MAX% today are not buyable (still scored for holdings)
    no_buy = {c for c, q in quotes.items() if q.get("chg_pct", 0) > GAP_MAX}
    pf["trading_runs"] += 1
    endgame = now >= ENDGAME_START
    min_buy_score = ENDGAME_MIN_SCORE if endgame else 0
    if endgame:
        print("  endgame mode: tight trailing stops, no rotation, exceptional buys only")

    # 1. risk exits: stop-loss and trailing stop
    for code in list(pf["positions"]):
        q = quotes.get(code)
        if not q or q.get("stale"):
            continue
        pos = pf["positions"][code]
        pos["peak"] = max(pos.get("peak", 0), q["last"])
        ret = q["bid"] / pos["entry"] - 1
        stop = pos.get("stop", STOP_LOSS)
        arm = pos.get("trail_arm", TRAIL_ARM)
        trail = pos.get("trail", TRAIL_STOP)
        if endgame:
            arm, trail = min(arm, ENDGAME_TRAIL_ARM), max(trail, ENDGAME_TRAIL_STOP)
        if ret <= stop:
            trade(pf, "SELL", code, pos["shares"], q["bid"], f"stop-loss {ret:+.1%}", now)
        elif pos["peak"] >= pos["entry"] * (1 + arm) and q["bid"] <= pos["peak"] * (1 + trail):
            trade(pf, "SELL", code, pos["shares"], q["bid"], f"trailing stop, locked {ret:+.1%}", now)

    # cooldown: never buy back a name sold within the last MIN_HOLD_RUNS runs (incl. this one)
    sold = pf.get("sold_run", {})
    ranked = [c for c in sorted(scores, key=scores.get, reverse=True)
              if pf["trading_runs"] - sold.get(c, -999) >= MIN_HOLD_RUNS]

    # 2. rotation: swap the weakest seasoned holding for a much stronger candidate
    if not endgame and len(pf["positions"]) >= MAX_POSITIONS:
        # only rotate out of losers ("dead money"); winners are managed by their trailing stops
        held = [c for c in pf["positions"] if c in scores
                and pf["trading_runs"] - pf["positions"][c].get("bought_run", 0) >= MIN_HOLD_RUNS
                and quotes[c]["bid"] < pf["positions"][c]["entry"]]
        if held:
            weakest = min(held, key=scores.get)
            # only candidates we could actually buy after selling `weakest`:
            # affordable (>=1 share in budget) and within the sector cap
            wq = quotes[weakest]
            cash_after = pf["cash"] + pf["positions"][weakest]["shares"] * wq["bid"] - BROKERAGE
            budget = min(portfolio_value(pf, quotes) * TARGET_WEIGHT, cash_after - BROKERAGE)
            remaining = [c for c in pf["positions"] if c != weakest]

            def feasible(c):
                sec = quotes[c]["sector"]
                return (c not in pf["positions"] and c not in no_buy and quotes[c]["ask"] <= budget
                        and sum(1 for h in remaining if quotes.get(h, {}).get("sector") == sec) < MAX_PER_SECTOR)
            cands = [c for c in ranked if feasible(c)]
            best = cands[0] if cands else None
            if best and scores[best] > 0 and scores[best] - scores[weakest] > ROTATE_MARGIN:
                q = quotes[weakest]
                trade(pf, "SELL", weakest, pf["positions"][weakest]["shares"], q["bid"],
                      f"rotate out (score {scores[weakest]} vs {best} {scores[best]})", now)

    # 3. entries: fill open slots with top-scoring names, sector-capped
    equity = portfolio_value(pf, quotes)
    for code in ranked:
        if len(pf["positions"]) >= MAX_POSITIONS:
            break
        if code in pf["positions"] or code in no_buy or scores[code] <= min_buy_score or sold.get(code) == pf["trading_runs"]:
            continue
        sector = quotes[code]["sector"]
        if sum(1 for c in pf["positions"] if quotes.get(c, {}).get("sector") == sector) >= MAX_PER_SECTOR:
            continue
        ask = quotes[code]["ask"]
        budget = min(equity * TARGET_WEIGHT, pf["cash"] - BROKERAGE)
        shares = int(budget // ask)
        if shares < 1 or shares * ask < 50:  # skip dust positions
            continue
        trade(pf, "BUY", code, shares, ask, f"score {scores[code]}", now)

    # 4. aggressive spare-cash slot: idle cash -> strongest name, tight stops
    ranked = [c for c in ranked if sold.get(c) != pf["trading_runs"] and c not in no_buy]
    equity = portfolio_value(pf, quotes)

    def held_value(pred):
        return sum(p["shares"] * quotes.get(c, {}).get("bid", p["entry"])
                   for c, p in pf["positions"].items() if pred(c))

    def aggro_room(c):
        """A$ that can go into c without breaching the stock or sector caps."""
        sec = quotes[c]["sector"]
        pos_room = AGGRO_MAX_POS * equity - held_value(lambda h: h == c)
        sec_room = AGGRO_MAX_SECTOR * equity - held_value(lambda h: quotes.get(h, {}).get("sector") == sec)
        return min(pos_room, sec_room, pf["cash"] - BROKERAGE)

    aggro_cands = [c for c in ranked if scores[c] >= max(AGGRO_MIN_SCORE, min_buy_score)
                   and aggro_room(c) >= max(quotes[c]["ask"], AGGRO_MIN_CASH - BROKERAGE)]
    if pf["cash"] >= AGGRO_MIN_CASH and aggro_cands:
        code = aggro_cands[0]
        ask = quotes[code]["ask"]
        shares = int(aggro_room(code) // ask)
        if shares >= 1 and shares * ask >= AGGRO_MIN_CASH - BROKERAGE:
            trade(pf, "BUY", code, shares, ask, f"aggressive spare cash, score {scores[code]}", now)
            pf["positions"][code].update(stop=AGGRO_STOP, trail_arm=AGGRO_TRAIL_ARM,
                                         trail=AGGRO_TRAIL_STOP, aggro=True)
    return scores


def portfolio_value(pf, quotes):
    v = pf["cash"]
    for code, pos in pf["positions"].items():
        price = quotes.get(code, {}).get("bid") or pos.get("last_bid") or pos["entry"]
        v += pos["shares"] * price
    return round(v, 2)


def write_report(pf, quotes, scores, now, is_open):
    equity = portfolio_value(pf, quotes)
    pnl = equity - START_CASH
    lines = [
        "# ASX Paper Trader",
        "",
        f"_Real ASX prices, make-believe money. Last run: {now:%a %d %b %Y %H:%M} Sydney "
        f"({'market OPEN' if is_open else 'market closed'})._",
        "",
        f"| Equity | P/L | Cash | Realised P/L | Trades |",
        f"|---|---|---|---|---|",
        f"| **A${equity:,.2f}** | {pnl:+,.2f} ({pnl / START_CASH:+.2%}) | A${pf['cash']:,.2f} "
        f"| {pf['realized']:+,.2f} | {count_trades()} |",
        "",
        "## Holdings",
        "",
        "| Code | Shares | Entry price | Now (bid) | Value | Return (after fees) |",
        "|---|---|---|---|---|---|",
    ]
    for code, pos in sorted(pf["positions"].items()):
        bid = quotes.get(code, {}).get("bid") or pos.get("last_bid") or pos["entry"]
        lines.append(f"| {code}{'*' if pos.get('aggro') else ''} | {pos['shares']} | {pos['entry']:.3f} | {bid:.3f} | "
                     f"{pos['shares'] * bid:,.2f} | {pos['shares'] * bid / pos['cost'] - 1:+.2%} |")
    if not pf["positions"]:
        lines.append("| _all cash_ | | | | | |")
    if scores:
        top = sorted(scores, key=scores.get, reverse=True)[:8]
        lines += ["", "## Top-scored watchlist (this run)", "",
                  ", ".join(f"{c} {scores[c]:+.2f}" for c in top)]
    lines += ["", "## Rules", "",
              f"Balanced: up to {MAX_POSITIONS} positions at ~{TARGET_WEIGHT:.0%} each, max "
              f"{MAX_PER_SECTOR} per sector, whole shares, buy at ask / sell at bid, A${BROKERAGE:.0f} "
              f"brokerage per trade. Stop-loss {STOP_LOSS:.0%}; trailing stop {TRAIL_STOP:.0%} from peak "
              f"once up {TRAIL_ARM:.0%}. Aggressive slot: idle cash over A${AGGRO_MIN_CASH:.0f} goes into the "
              f"top-scored name with a {AGGRO_STOP:.0%} stop and {AGGRO_TRAIL_STOP:.0%} trailing stop once up "
              f"{AGGRO_TRAIL_ARM:.0%} (marked * in holdings). Swaps need a score edge of {ROTATE_MARGIN:.0f} and {MIN_HOLD_RUNS} runs held. "
              f"Endgame from {ENDGAME_START:%a %d %b %H:%M}: trailing stop {ENDGAME_TRAIL_STOP:.0%} once up "
              f"{ENDGAME_TRAIL_ARM:.0%}, no swaps, buys only at score {ENDGAME_MIN_SCORE:.0f}+. Trades only while the ASX is open (10:00-16:00 Sydney, Mon-Fri).",
              "", "Full logs: `state/trades.csv`, `state/equity.csv`."]
    with open(REPORT, "w") as f:
        f.write("\n".join(lines) + "\n")
    return equity


def count_trades():
    if not os.path.exists(TRADES):
        return 0
    with open(TRADES) as f:
        return max(sum(1 for _ in f) - 1, 0)


def main():
    os.makedirs(STATE, exist_ok=True)
    now = datetime.now(SYD)
    is_open = market_open(now)
    pf = load(PORTFOLIO, {"cash": START_CASH, "positions": {}, "realized": 0.0,
                          "trading_runs": 0, "started": now.isoformat(timespec="minutes")})
    print(f"Run {now:%Y-%m-%d %H:%M} Sydney, market {'OPEN' if is_open else 'closed'}")

    quotes = fetch_quotes(now)
    print(f"  {len(quotes)} quotes fetched")
    if not quotes:
        print("  no quotes - feed unavailable, nothing changed")
        return 1

    for code, q in quotes.items():
        append_csv(SNAPSHOTS, ["time", "code", "last", "bid", "ask", "chg_pct", "volume", "market_open"],
                   [now.isoformat(timespec="minutes"), code, q["last"], q["bid"], q["ask"],
                    round(q["chg_pct"], 3), q["volume"], int(is_open)])

    scores = run_strategy(pf, quotes, now) if is_open else {}
    for code, pos in pf["positions"].items():
        if code in quotes:
            pos["last_bid"] = quotes[code]["bid"]

    equity = write_report(pf, quotes, scores, now, is_open)
    append_csv(EQUITY, ["time", "equity", "cash", "positions", "market_open"],
               [now.isoformat(timespec="minutes"), equity, pf["cash"],
                " ".join(f"{c}x{p['shares']}" for c, p in pf["positions"].items()), int(is_open)])
    save(PORTFOLIO, pf)
    print(f"  equity A${equity:,.2f} ({equity - START_CASH:+.2f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
