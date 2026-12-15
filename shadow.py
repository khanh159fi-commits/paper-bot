"""Chay thu song song (shadow): moi ban ung vien chay lai tu ngay 'start' den hien tai tren nen 1h that,
von ao rieng 1000 USD, dung chung engine voi bot that (khop theo high/low nen 1h). Ghi state/shadow.json.
Goi moi gio trong runner sau run_live(); cung chay tay duoc: python3 shadow.py (can mang)."""
import copy, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot
from datetime import datetime, timezone

def metrics(cl, daily):
    """Chi so do luong (Khanh yeu cau 15/12): expectancy/lenh, profit factor, winrate, Sharpe ngay (nam hoa)."""
    p = [float(t["pnl_total_trade"] or 0) for t in cl]; R = [float(t["R"]) for t in cl if t.get("R") not in (None, "")]
    g, l = sum(x for x in p if x > 0), -sum(x for x in p if x < 0)
    eqs = [1000.0] + [daily[k] for k in sorted(daily)]; r = [eqs[i] / eqs[i - 1] - 1 for i in range(1, len(eqs))]
    sd = (sum((x - sum(r) / len(r)) ** 2 for x in r) / (len(r) - 1)) ** .5 if len(r) > 2 else 0
    return {"expectancy_usd": round(sum(p) / len(p), 2) if p else None, "expectancy_R": round(sum(R) / len(R), 2) if R else None,
            "profit_factor": round(g / l, 2) if l else (None if not g else 99), "winrate": round(sum(x > 0 for x in p) / len(p), 2) if p else None,
            "sharpe": round(sum(r) / len(r) / sd * math.sqrt(365), 2) if sd else None}

def run(ctx):
    cfg = json.load(open(os.path.join(bot.ROOT, "shadow.json")))
    start = int(datetime.strptime(cfg["start"], "%Y-%m-%d %H:%M UTC").replace(tzinfo=timezone.utc).timestamp() * 1000)
    idx = {s: df.set_index("ct") for s, df in ctx.data.items()}
    cts = sorted(set().union(*[set(df.ct[df.ct >= start]) for df in ctx.data.values()]))
    base = copy.deepcopy(bot.CFG); out = {"start": cfg["start"], "updated": None, "results": {}}
    try:
        for name, over in cfg["candidates"].items():
            bot.CFG.clear(); bot.CFG.update(copy.deepcopy(base)); bot.CFG.update(over); bot.CFG["live_ticks"] = False
            cx = ctx
            if over.get("fast_h", 4) != base.get("fast_h", 4):  # khung nhanh khac (vd 8h): dung Ctx rieng
                cx = bot.Ctx(ctx.data, live_funding=ctx.live_funding, news=ctx.news)
            tr = []; st = bot.new_state(); eng = bot.Engine(st, tr.append, lambda t, m: None)
            peak, mdd, daily = 1000.0, 0.0, {}
            for ct in cts:
                bars = {s: idx[s].loc[ct] for s in idx if ct in idx[s].index}
                prices = {s: b["c"] for s, b in bars.items()}
                eng.on_hour(ct + 1, bars, cx, lambda s, t: bot.CFG["funding_default"], prices)
                eq = eng.equity(prices); peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak); daily[ct // 86400000] = eq
            cl = [t for t in tr if t["action"] == "CLOSE"]
            out["results"][name] = {**metrics(cl, daily),"equity": round(eq, 2) if cts else 1000.0, "max_dd_pct": round(mdd * 100, 2),
                                    "opened": sum(t["action"] == "OPEN" for t in tr), "closed": len(cl),
                                    "wins": sum(float(t["pnl_total_trade"] or 0) > 0 for t in cl),
                                    "open_now": list(st["positions"]), "config": over}
            out["updated"] = bot.iso(cts[-1] + 1) if cts else None
    finally:
        bot.CFG.clear(); bot.CFG.update(base)
    with open(os.path.join(bot.STATE_DIR, "shadow.json"), "w") as f: json.dump(out, f, ensure_ascii=False, indent=1)
    return out
