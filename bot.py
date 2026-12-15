#!/usr/bin/env python3
"""Paper trading bot: futures USDT-M mo phong, tien ao 1000 USD.

Che do:
  python3 paper-bot/bot.py live              # chay 1 lan (GitHub Actions moi gio)
  python3 paper-bot/bot.py backtest --days 730

Khong dung tai khoan/API key that. Chi doc gia public.
"""
import csv, json, math, os, sys, time, urllib.request, urllib.parse
from datetime import datetime, timezone, timedelta
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
STATE_DIR = os.path.join(ROOT, "state")

CFG = {
    "symbols": ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"],
    "start_equity": 1000.0,
    "risk_trend": 0.015,      # 1.5% von moi lenh theo xu huong
    "risk_mr": 0.0075,        # 0.75% von moi lenh bat dao chieu
    "max_positions": 3,
    "max_open_risk": 0.045,   # tong rui ro cac lenh mo <= 4.5% von
    "max_lev": 5,
    "liq_buffer": 3.0,        # khoang cach thanh ly >= 3 lan khoang cach SL
    "max_notional_mult": 2.0, # notional 1 lenh <= 2x von
    "max_margin_frac": 0.8,   # tong ky quy <= 80% von
    "mmr": 0.005,             # maintenance margin rate
    "fee": 0.0005,            # taker 0.05%/chieu
    "slip": 0.0005,           # truot gia 0.05%
    "funding_default": 0.0001,  # 0.01%/8h khi khong co du lieu funding
    "atr_stop_trend": 2.5,
    "atr_stop_mr": 2.0,
    "atr_trail": 3.0,
    "tp1_r": 2.0,
    "be_r": 1.0,              # doi SL ve hoa von khi lai +1R             # chot 50% o +2R
    "mr_time_stop_h": 48,
    "dd_half": 0.08, "dd_pause": 0.15, "dd_kill": 0.25,
    "pause_hours": 72,
    "funding_crowded": 0.0005,  # 0.05%/8h -> dam dong, khong vao cung chieu
    # --- chien luoc dang chay (v2, xem CHANGELOG.md)
    "strategy": "v4", "entry_every_h": 4, "touch_buf": 0.0, "cooldown_h": 4, "risk_h4": 0.01, "atr_stop_d": 2.5,
    "tp1_r": 0, "be_r": 1.0, "trail_after_r": 2.0, "atr_trail": 3.5,
}

# ---------------------------------------------------------------- data
UA = {"User-Agent": "paper-bot/1.0"}

def get_json(url, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())
        except Exception as e:  # noqa
            last = e
            time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"{url}: {last}")

KLINE_HOSTS = [
    "https://fapi.binance.com/fapi/v1/klines",        # futures (co the bi chan o US)
    "https://data-api.binance.vision/api/v3/klines",   # spot public mirror
    "https://api.binance.com/api/v3/klines",
]
_kline_host = None

def klines(symbol, interval, limit=1000, start=None, end=None):
    global _kline_host
    hosts = [_kline_host] if _kline_host else KLINE_HOSTS
    for h in hosts:
        q = {"symbol": symbol, "interval": interval, "limit": limit}
        if start is not None: q["startTime"] = int(start)
        if end is not None: q["endTime"] = int(end)
        try:
            data = get_json(h + "?" + urllib.parse.urlencode(q), tries=2)
            if isinstance(data, list):
                _kline_host = h
                return data
        except Exception as e:
            print("WARN", e, file=sys.stderr)
    raise RuntimeError("khong lay duoc nen " + symbol)

def to_df(rows):
    df = pd.DataFrame(rows, columns=["ot","o","h","l","c","v","ct","qv","n","tb","tq","x"]).astype(
        {"ot":"int64","o":float,"h":float,"l":float,"c":float,"v":float,"ct":"int64"})
    return df[["ot","o","h","l","c","v","ct"]].drop_duplicates("ot").sort_values("ot").reset_index(drop=True)

def history_1h(symbol, days):
    end = int(time.time() * 1000)
    start = end - days * 86400_000
    rows, cur = [], start
    while cur < end:
        r = klines(symbol, "1h", 1000, start=cur)
        if not r: break
        rows += r
        cur = r[-1][0] + 3600_000
        if len(r) < 1000: break
    return to_df(rows)

def funding_now(symbol):
    for url in [f"https://fapi.binance.com/fapi/v1/premiumIndex?symbol={symbol}",
                f"https://www.okx.com/api/v5/public/funding-rate?instId={symbol[:-4]}-USDT-SWAP"]:
        try:
            d = get_json(url, tries=1)
            if "lastFundingRate" in d: return float(d["lastFundingRate"]), "binance"
            if d.get("data"): return float(d["data"][0]["fundingRate"]), "okx"
        except Exception:
            pass
    return None, None

def open_interest(symbol):
    for url in [f"https://fapi.binance.com/fapi/v1/openInterest?symbol={symbol}",
                f"https://www.okx.com/api/v5/public/open-interest?instType=SWAP&instId={symbol[:-4]}-USDT-SWAP"]:
        try:
            d = get_json(url, tries=1)
            if "openInterest" in d: return float(d["openInterest"])
            if d.get("data"): return float(d["data"][0]["oiCcy"])
        except Exception:
            pass
    return None

def fear_greed_history():
    try:
        d = get_json("https://api.alternative.me/fng/?limit=0&format=json", tries=2)
        return {int(x["timestamp"]) // 86400: int(x["value"]) for x in d["data"]}
    except Exception as e:
        print("WARN fng", e, file=sys.stderr)
        return {}

# ---------------------------------------------------------------- indicators
def ema(s, n): return s.ewm(span=n, adjust=False).mean()

def rsi(s, n=14):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))

def atr(df, n=14):
    pc = df.c.shift()
    tr = pd.concat([df.h - df.l, (df.h - pc).abs(), (df.l - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/n, adjust=False).mean()

def resample(df1h, hours):
    g = (df1h.ot // (hours * 3600_000))
    out = df1h.groupby(g).agg(ot=("ot","first"), o=("o","first"), h=("h","max"), l=("l","min"),
                               c=("c","last"), v=("v","sum"), ct=("ct","last"), n=("ot","count"))
    out = out[out.n == hours].drop(columns="n").reset_index(drop=True)
    return out

def add_ind(df):
    df = df.copy()
    df["ema20"], df["ema50"], df["ema200"] = ema(df.c, 20), ema(df.c, 50), ema(df.c, 200)
    df["rsi"] = rsi(df.c)
    m = ema(df.c, 12) - ema(df.c, 26)
    df["hist"] = m - ema(m, 9)
    df["atr"] = atr(df)
    df["vma"] = df.v.rolling(20).mean()
    mid = df.c.rolling(20).mean(); sd = df.c.rolling(20).std()
    df["bbm"], df["bbu"], df["bbl"] = mid, mid + 2 * sd, mid - 2 * sd
    df["hh10"] = df.c.shift(1).rolling(10).max()
    df["ll10"] = df.c.shift(1).rolling(10).min()
    df["hh20"] = df.c.shift(1).rolling(20).max()
    df["ll20"] = df.c.shift(1).rolling(20).min()
    df["hh55"] = df.c.shift(1).rolling(55).max()
    df["ll55"] = df.c.shift(1).rolling(55).min()
    df["roc30"] = df.c / df.c.shift(30) - 1
    return df

# ---------------------------------------------------------------- engine
def new_state():
    return {"cash": CFG["start_equity"], "equity": CFG["start_equity"], "peak": CFG["start_equity"],
            "positions": {}, "last_ts": None, "pause_until": 0, "killed": False,
            "next_id": 1, "started": None, "last_funding_ts": None}

class Engine:
    def __init__(self, state, log_trade, log_event):
        self.s = state
        self.log_trade = log_trade
        self.log_event = log_event

    # --- helpers
    def equity(self, prices):
        eq = self.s["cash"]
        for sym, p in self.s["positions"].items():
            px = prices.get(sym, p["entry"])
            eq += p["margin"] + p["side"] * p["qty"] * (px - p["entry"])
        return eq

    def open_risk(self):
        return sum(p["qty"] * abs(p["entry"] - p["stop"]) for p in self.s["positions"].values()
                   if (p["side"] == 1 and p["stop"] < p["entry"]) or (p["side"] == -1 and p["stop"] > p["entry"]))

    def close(self, sym, frac, px_raw, ts, reason):
        p = self.s["positions"][sym]
        side = p["side"]
        px = px_raw * (1 - side * CFG["slip"])
        qty = p["qty"] * frac
        pnl = side * qty * (px - p["entry"])
        fee = qty * px * CFG["fee"]
        margin_back = p["margin"] * frac
        self.s["cash"] += margin_back + pnl - fee
        p["realized"] += pnl - fee
        p["qty"] -= qty; p["margin"] -= margin_back
        full = frac >= 0.999 or p["qty"] <= 1e-12
        self.log_trade({
            "id": p["id"], "symbol": sym, "side": "LONG" if side == 1 else "SHORT", "kind": p["kind"],
            "action": "CLOSE" if full else "PARTIAL",
            "time_open": iso(p["opened"]), "time": iso(ts), "entry": round(p["entry"], 6),
            "price": round(px, 6), "qty": round(qty, 8), "lev": p["lev"],
            "pnl": round(pnl - fee, 4), "pnl_total_trade": round(p["realized"], 4) if full else "",
            "R": round((pnl - fee) / (p["risk_usd"] * frac), 2) if p["risk_usd"] else "",
            "reason": reason, "equity_after": round(self.s["cash"] + sum(
                q["margin"] for k, q in self.s["positions"].items()), 2)})
        if full:
            del self.s["positions"][sym]
            self.s.setdefault("cool", {})[sym] = ts

    def open(self, sym, side, kind, px_raw, stop, atr_v, ts, reason, risk_pct, equity):
        px = px_raw * (1 + side * CFG["slip"])
        dist = abs(px - stop)
        if dist <= 0: return
        mult = self.dd_mult(equity)
        risk_usd = equity * risk_pct * mult
        room = equity * CFG["max_open_risk"] - self.open_risk()
        risk_usd = min(risk_usd, room)
        if risk_usd <= equity * 0.002: return
        qty = risk_usd / (dist + px * CFG["fee"] * 2)
        notional = min(qty * px, equity * CFG["max_notional_mult"])
        # don bay: thanh ly phai xa hon SL >= liq_buffer lan
        dist_pct = dist / px
        lev_cap = int(1 / (dist_pct * CFG["liq_buffer"] + CFG["mmr"]))
        lev = max(1, min(CFG["max_lev"], lev_cap))
        used_margin = sum(p["margin"] for p in self.s["positions"].values())
        free = min(self.s["cash"], equity * CFG["max_margin_frac"] - used_margin)
        notional = min(notional, max(0, free - notional * CFG["fee"]) * lev)
        if notional < 10: return
        qty = notional / px
        margin = notional / lev
        fee = notional * CFG["fee"]
        self.s["cash"] -= margin + fee
        liq = px * (1 - side * (1 / lev - CFG["mmr"]))
        pid = self.s["next_id"]; self.s["next_id"] += 1
        self.s["positions"][sym] = {
            "id": pid, "side": side, "kind": kind, "entry": px, "qty": qty, "margin": margin, "lev": lev,
            "stop": stop, "init_stop": stop, "liq": liq, "risk_usd": qty * dist, "R": dist,
            "best": px, "tp1_done": False, "opened": ts, "realized": -fee, "atr": atr_v,
            "target": None, "reason": reason}
        self.log_trade({"id": pid, "symbol": sym, "side": "LONG" if side == 1 else "SHORT", "kind": kind,
                        "action": "OPEN", "time_open": iso(ts), "time": iso(ts), "entry": round(px, 6),
                        "price": round(px, 6), "qty": round(qty, 8), "lev": lev, "pnl": round(-fee, 4),
                        "pnl_total_trade": "", "R": "", "reason": reason + f" | SL {stop:.6g} liq {liq:.6g}",
                        "equity_after": round(equity - fee, 2)})
        return self.s["positions"][sym]

    def dd_mult(self, equity):
        dd = 1 - equity / self.s["peak"]
        return 0.5 if dd >= CFG["dd_half"] else 1.0

    # --- 1 nen 1h cho tat ca symbol
    def on_hour(self, ts_close, bars, ctx_fn, funding_fn, prices_close):
        """bars: {sym: row 1h (o,h,l,c)}; ts_close: ms dong nen."""
        # 1) quan ly vi the theo high/low (SL truoc - bao thu)
        for sym in list(self.s["positions"].keys()):
            if sym not in bars: continue
            b = bars[sym]; p = self.s["positions"][sym]; side = p["side"]
            if p["opened"] > ts_close - 3600_000:  # mo trong chinh nen nay: chi xet gia dong (khong biet thu tu high/low)
                b = {"o": b["c"], "h": b["c"], "l": b["c"], "c": b["c"]}
            hit_stop = (b["l"] <= p["stop"]) if side == 1 else (b["h"] >= p["stop"])
            if hit_stop:
                fill = min(b["o"], p["stop"]) if side == 1 else max(b["o"], p["stop"])
                why = "Chạm cắt lỗ (SL)" if p["stop"] == p["init_stop"] else "Chạm SL dời (hòa vốn/trailing)"
                self.close(sym, 1.0, fill, ts_close, why); continue
            if p["kind"] == "MR" and p["target"]:
                hit_t = (b["h"] >= p["target"]) if side == 1 else (b["l"] <= p["target"])
                if hit_t:
                    self.close(sym, 1.0, p["target"], ts_close, "Chốt lời mục tiêu (BB giữa)"); continue
            tp1 = p["entry"] + side * CFG["tp1_r"] * p["R"]
            if p["kind"] == "TREND" and not p["tp1_done"] and CFG["tp1_r"]:
                if (b["h"] >= tp1) if side == 1 else (b["l"] <= tp1):
                    self.close(sym, 0.5, tp1, ts_close, f"TP1 +{CFG['tp1_r']}R chot 50%")
                    p = self.s["positions"].get(sym)
                    if not p: continue
                    p["tp1_done"] = True
            p["best"] = max(p["best"], b["h"]) if side == 1 else min(p["best"], b["l"])
            # breakeven sau +1R, trailing sau TP1
            if CFG.get("be_r") and side * (p["best"] - p["entry"]) >= CFG["be_r"] * p["R"]:
                be = p["entry"] * (1 + side * 2 * CFG["fee"])
                p["stop"] = max(p["stop"], be) if side == 1 else min(p["stop"], be)
            if p["tp1_done"] or (CFG.get("trail_after_r") is not None and side * (p["best"] - p["entry"]) >= CFG["trail_after_r"] * p["R"]):
                tr = p["best"] - side * CFG["atr_trail"] * p["atr"]
                p["stop"] = max(p["stop"], tr) if side == 1 else min(p["stop"], tr)
            if p["kind"] == "MR" and ts_close - p["opened"] >= CFG["mr_time_stop_h"] * 3600_000:
                self.close(sym, 1.0, b["c"], ts_close, "Hết thời gian 48h")

        # 2) funding moi 8h (00,08,16 UTC)
        if (ts_close // 3600_000) % 8 == 0:
            for sym, p in list(self.s["positions"].items()):
                fr = funding_fn(sym, ts_close)
                cost = p["side"] * fr * p["qty"] * prices_close.get(sym, p["entry"])
                self.s["cash"] -= cost; p["realized"] -= cost

        eq = self.equity(prices_close)
        self.s["equity"] = eq
        self.s["peak"] = max(self.s["peak"], eq)
        dd = 1 - eq / self.s["peak"]

        # 3) cong tac drawdown
        if self.s["killed"]: return
        if dd >= CFG["dd_kill"]:
            for sym in list(self.s["positions"].keys()):
                self.close(sym, 1.0, bars[sym]["c"], ts_close, "Dừng khẩn: sụt 25%")
            self.s["killed"] = True
            self.log_event(ts_close, f"KILL SWITCH: drawdown {dd:.1%}, dung bot")
            return
        if dd >= CFG["dd_pause"] and self.s["pause_until"] < ts_close - CFG["pause_hours"] * 3600_000:
            self.s["pause_until"] = ts_close + CFG["pause_hours"] * 3600_000
            self.s["peak"] = eq  # reset de tranh pause lien tuc; dd_half van ap dung theo dinh moi
            self.log_event(ts_close, f"Tam nghi 72h: drawdown {dd:.1%}")

        # 4) vao lenh moi
        if CFG.get("strategy") == "v4":
            if not CFG.get("live_ticks"):  # runner quet tung giay tu vao lenh; o day chi dung cho backtest
                self.touch_entries(ts_close, bars, ctx_fn, prices_close)
            return
        if (ts_close // 3600_000) % CFG.get("entry_every_h", 4) != 0: return
        if ts_close < self.s["pause_until"]: return
        if ctx_fn is None: return
        cands = []
        for sym in CFG["symbols"]:
            if sym in self.s["positions"] or sym not in bars: continue
            c = ctx_fn(sym, ts_close)
            if c is None: continue
            sig = SIGNALS[CFG.get("strategy", "v1")](sym, c, ctx_fn("BTCUSDT", ts_close))
            if sig: cands.append(sig)
        cands.sort(key=lambda x: -x["score"])
        for sig in cands:
            if len(self.s["positions"]) >= CFG["max_positions"]: break
            eq = self.equity(prices_close)
            p = self.open(sig["sym"], sig["side"], sig["kind"], bars[sig["sym"]]["c"], sig["stop"],
                          sig["atr"], ts_close, sig["reason"], sig["risk"], eq)
            if p and sig.get("target"): p["target"] = sig["target"]


    def touch_entries(self, ts, bars, ctx_fn, prices, bar_open=None):
        """v4: lenh cho (stop-entry) dat san o moc pha vo; nen 1h (hoac nen dang chay) cham moc la khop ngay tai moc."""
        if ctx_fn is None or not hasattr(ctx_fn, "latest") or self.s["killed"]: return
        if ts < self.s["pause_until"]: return
        t0 = bar_open if bar_open is not None else ts - 3600_000
        btc = ctx_fn.latest("BTCUSDT", t0)
        if btc is None: return
        hits = []
        for sym in CFG["symbols"]:
            if sym in self.s["positions"] or sym not in bars: continue
            if ts - self.s.get("cool", {}).get(sym, 0) < CFG.get("cooldown_h", 4) * 3600_000: continue
            c = ctx_fn.latest(sym, t0)
            if c is None or c.get("risk_off"): continue
            b = bars[sym]
            for o in touch_orders(sym, c, btc):
                lv = o["level"] + o["side"] * CFG.get("touch_buf", 0) * o["atr"]
                if o["side"] == -1 and b["l"] <= lv: fill = min(b["o"], lv)
                elif o["side"] == 1 and b["h"] >= lv: fill = max(b["o"], lv)
                else: continue
                mc = CFG.get("max_chase_atr")
                if mc is not None and abs(fill - lv) > mc * o["atr"]: continue  # gia da chay qua xa moc: khong duoi
                o["fill"] = fill; hits.append(o); break
        hits.sort(key=lambda x: -x["score"])
        for o in hits:
            if len(self.s["positions"]) >= CFG["max_positions"]: break
            eq = self.equity(prices)
            stop = o["fill"] - o["side"] * o["k"] * o["atr"]
            self.open(o["sym"], o["side"], "TREND", o["fill"], stop, o["atr"], ts, o["reason"], o["risk"], eq)


def touch_orders(sym, c, btc):
    """v4 (15/12/2026, Khanh: vao ngay khi co tin hieu, khong cho gio): danh sach lenh cho theo thu tu se khop truoc.
    Lop 4h: moc = day/dinh 20 nen 4h (tinh ca nen 4h vua dong), loc EMA20/50 4h, EMA50 ngay; rui ro 1%, SL 2,5 ATR 4h.
    Lop ngay: moc = day/dinh 20 ngay; loc EMA50 ngay; rui ro 1,5%, SL 2,5 ATR ngay. Che do theo BTC/EMA200 ngay."""
    k4, d, b = c["k4"], c["d1"], btc["d1"]
    need = [k4.get("atr"), k4.get("ll20"), k4.get("hh20"), k4.get("ema20"), k4.get("ema50"), d.get("atr"),
            d.get("ll20"), d.get("hh20"), d.get("ema50"), b.get("ema200")]
    if any(x is None or not np.isfinite(x) for x in need) or k4["atr"] <= 0 or d["atr"] <= 0: return []
    bull = b["c"] > b["ema200"]; fr = c.get("funding"); cr = CFG["funding_crowded"]
    if CFG.get("long_only") and not bull: return []  # 15/12: ban "chi long mua tang" dung ngoai khi BTC duoi EMA200
    fh = CFG.get("fast_h", 4); daily = not CFG.get("no_daily_layer")
    out = []
    if bull:
        if fr is not None and fr > cr: return []
        l4 = max(k4["hh20"], k4["c"]); ld = max(d["hh20"], d["c"])
        if l4 > k4["ema50"] and k4["ema20"] > k4["ema50"] and l4 > d["ema50"]:
            out.append(dict(sym=sym, side=1, level=l4, k=2.5, atr=k4["atr"], risk=CFG.get("risk_h4", 0.01), score=0,
                            reason=f"Long: giá chạm {l4:.6g} = đỉnh 20 nến {fh}h, EMA20>EMA50 {fh}h, trên EMA50 ngày; BTC trên EMA200 ngày; SL 2,5 ATR {fh}h"))
        if daily and ld > d["ema50"]:
            out.append(dict(sym=sym, side=1, level=ld, k=CFG["atr_stop_d"], atr=d["atr"], risk=CFG["risk_trend"], score=1,
                            reason=f"Long: giá chạm {ld:.6g} = đỉnh 20 ngày, trên EMA50 ngày; BTC trên EMA200 ngày; SL 2,5 ATR ngày"))
        out.sort(key=lambda o: o["level"])
    else:
        if fr is not None and fr < -cr: return []
        l4 = min(k4["ll20"], k4["c"]); ld = min(d["ll20"], d["c"])
        if l4 < k4["ema50"] and k4["ema20"] < k4["ema50"] and l4 < d["ema50"]:
            out.append(dict(sym=sym, side=-1, level=l4, k=2.5, atr=k4["atr"], risk=CFG.get("risk_h4", 0.01), score=0,
                            reason=f"Short: giá chạm {l4:.6g} = đáy 20 nến {fh}h, EMA20<EMA50 {fh}h, dưới EMA50 ngày; BTC dưới EMA200 ngày; SL 2,5 ATR {fh}h"))
        if daily and ld < d["ema50"]:
            out.append(dict(sym=sym, side=-1, level=ld, k=CFG["atr_stop_d"], atr=d["atr"], risk=CFG["risk_trend"], score=1,
                            reason=f"Short: giá chạm {ld:.6g} = đáy 20 ngày, dưới EMA50 ngày; BTC dưới EMA200 ngày; SL 2,5 ATR ngày"))
        out.sort(key=lambda o: -o["level"])
    return out


def signal(sym, c, btc):
    """c: dict chi bao 4h + 1d + phu (funding, fng, news). Tra ve lenh hoac None."""
    k4, d1 = c["k4"], c["d1"]
    px, a = k4["c"], k4["atr"]
    if not np.isfinite(a) or a <= 0 or not np.isfinite(d1.get("ema50", np.nan)): return None
    fr, fng = c.get("funding"), c.get("fng")
    if c.get("risk_off"): return None
    vol_ok = k4["v"] >= k4["vma"]
    btc_up = btc is None or btc["k4"]["c"] > btc["k4"]["ema50"]
    btc_dn = btc is None or btc["k4"]["c"] < btc["k4"]["ema50"]
    out = []
    # --- TREND LONG
    if (px > k4["ema50"] and k4["ema20"] > k4["ema50"] and px > d1["ema50"] and k4["hist"] > 0
            and k4["hist"] > k4["hist_prev"] and 50 <= k4["rsi"] <= 72 and vol_ok and px > k4["hh10"]
            and (sym == "BTCUSDT" or btc_up)
            and not (fr is not None and fr > CFG["funding_crowded"])
            and not (fng is not None and fng >= 85)):
        score = 1 + (px > d1["ema200"]) * 0.5 + (k4["v"] / k4["vma"] - 1) * 0.3
        out.append({"side": 1, "kind": "TREND", "stop": px - CFG["atr_stop_trend"] * a, "score": score,
                    "risk": CFG["risk_trend"],
                    "reason": f"Trend long: gia>EMA20>EMA50 4h, >EMA50 ngay, MACD hist tang, RSI {k4['rsi']:.0f}, pha dinh 10 nen, vol x{k4['v']/k4['vma']:.1f}"})
    # --- TREND SHORT
    if (px < k4["ema50"] and k4["ema20"] < k4["ema50"] and px < d1["ema50"] and k4["hist"] < 0
            and k4["hist"] < k4["hist_prev"] and 28 <= k4["rsi"] <= 50 and vol_ok and px < k4["ll10"]
            and (sym == "BTCUSDT" or btc_dn)
            and not (fr is not None and fr < -CFG["funding_crowded"])
            and not (fng is not None and fng <= 12)):
        score = 1 + (px < d1["ema200"]) * 0.5 + (k4["v"] / k4["vma"] - 1) * 0.3
        out.append({"side": -1, "kind": "TREND", "stop": px + CFG["atr_stop_trend"] * a, "score": score,
                    "risk": CFG["risk_trend"],
                    "reason": f"Trend short: gia<EMA20<EMA50 4h, <EMA50 ngay, MACD hist giam, RSI {k4['rsi']:.0f}, thung day 10 nen, vol x{k4['v']/k4['vma']:.1f}"})
    # --- MEAN REVERSION LONG (qua ban)
    if (k4["rsi"] < 28 and px < k4["bbl"] and (d1["rsi"] < 35 or (fng is not None and fng <= 20))
            and not (fr is not None and fr > CFG["funding_crowded"])):
        out.append({"side": 1, "kind": "MR", "stop": px - CFG["atr_stop_mr"] * a, "score": 0.8,
                    "risk": CFG["risk_mr"], "target": k4["bbm"],
                    "reason": f"Bat day: RSI4h {k4['rsi']:.0f}, duoi BB duoi, RSI ngay {d1['rsi']:.0f}, F&G {fng}"})
    # --- MEAN REVERSION SHORT (qua mua)
    if (k4["rsi"] > 75 and px > k4["bbu"] and (d1["rsi"] > 70 or (fng is not None and fng >= 80))
            and not (fr is not None and fr < -CFG["funding_crowded"])):
        out.append({"side": -1, "kind": "MR", "stop": px + CFG["atr_stop_mr"] * a, "score": 0.8,
                    "risk": CFG["risk_mr"], "target": k4["bbm"],
                    "reason": f"Bat dinh: RSI4h {k4['rsi']:.0f}, tren BB tren, RSI ngay {d1['rsi']:.0f}, F&G {fng}"})
    if not out: return None
    best = max(out, key=lambda x: x["score"])
    best.update(sym=sym, atr=a)
    return best

def signal_v2(sym, c, btc):
    """v2 (chon sau backtest 2023-2026): breakout khung ngay theo che do thi truong.
    Long: BTC dong ngay > EMA200 ngay (bo) + coin dong ngay > dinh 20 ngay + > EMA50 ngay.
    Short: BTC < EMA200 ngay (gau) + coin dong ngay < day 20 ngay + < EMA50 ngay.
    SL 2.5 ATR ngay, hoa von o +1R, trailing 3.5 ATR sau +2R."""
    d, b = c["d1"], btc["d1"] if btc else None
    if b is None: return None
    px, a = d["c"], d["atr"]
    need = [a, d.get("hh20"), d.get("ll20"), d.get("ema50"), b.get("ema200")]
    if any(x is None or not np.isfinite(x) for x in need) or a <= 0: return None
    if c.get("risk_off"): return None
    fr, fng = c.get("funding"), c.get("fng")
    bull = b["c"] > b["ema200"]
    k = CFG["atr_stop_d"]
    if bull and px > d["hh20"] and px > d["ema50"] and not (fr is not None and fr > CFG["funding_crowded"]):
        return dict(sym=sym, side=1, kind="TREND", stop=px - k * a, atr=a, score=d["roc30"], risk=CFG["risk_trend"],
                    reason=f"Long: đóng ngày {px:.6g} > đỉnh 20 ngày {d['hh20']:.6g}, trên EMA50 ngày; BTC trên EMA200 ngày (thị trường bò); RSI ngày {d['rsi']:.0f}; funding {fr}; F&G {fng}")
    if (not bull) and px < d["ll20"] and px < d["ema50"] and not (fr is not None and fr < -CFG["funding_crowded"]):
        return dict(sym=sym, side=-1, kind="TREND", stop=px + k * a, atr=a, score=-d["roc30"], risk=CFG["risk_trend"],
                    reason=f"Short: đóng ngày {px:.6g} < đáy 20 ngày {d['ll20']:.6g}, dưới EMA50 ngày; BTC dưới EMA200 ngày (thị trường gấu); RSI ngày {d['rsi']:.0f}; funding {fr}; F&G {fng}")
    return None

def signal_h4(sym, c, btc, n="20", k=2.5):
    """v3 lop 4h (15/12/2026, Khanh yeu cau bot giao dich nhieu hon): breakout 20 nen 4h theo che do BTC/EMA200 ngay.
    Short: BTC < EMA200 ngay, dong 4h < day 20 nen 4h, < EMA50 4h, EMA20<EMA50 4h, gia ngay < EMA50 ngay. Long nguoc lai.
    SL 2.5 ATR 4h, rui ro 1%/lenh, quan ly lenh nhu v2."""
    if not btc: return None
    k4, d, b = c["k4"], c["d1"], btc["d1"]
    px, a = k4["c"], k4["atr"]
    need = [a, k4.get("hh"+n), k4.get("ll"+n), k4.get("ema50"), k4.get("ema20"), d.get("ema50"), b.get("ema200")]
    if any(x is None or not np.isfinite(x) for x in need) or a <= 0: return None
    if c.get("risk_off"): return None
    bull = b["c"] > b["ema200"]; r = CFG.get("risk_h4", 0.01)
    if bull and px > k4["hh"+n] and px > k4["ema50"] and k4["ema20"] > k4["ema50"] and d["c"] > d["ema50"]:
        return dict(sym=sym, side=1, kind="TREND", stop=px - k * a, atr=a, score=k4.get("hist", 0), risk=r,
                    reason=f"Long 4h: đóng nến 4h {px:.6g} > đỉnh 20 nến 4h {k4['hh'+n]:.6g}, EMA20>EMA50 4h, trên EMA50 ngày; BTC trên EMA200 ngày; SL 2,5 ATR 4h")
    if (not bull) and px < k4["ll"+n] and px < k4["ema50"] and k4["ema20"] < k4["ema50"] and d["c"] < d["ema50"]:
        return dict(sym=sym, side=-1, kind="TREND", stop=px + k * a, atr=a, score=-k4.get("hist", 0), risk=r,
                    reason=f"Short 4h: đóng nến 4h {px:.6g} < đáy 20 nến 4h {k4['ll'+n]:.6g}, EMA20<EMA50 4h, dưới EMA50 ngày; BTC dưới EMA200 ngày; SL 2,5 ATR 4h")
    return None

def signal_v3(sym, c, btc):
    """v3 = v2 (luc dong ngay 00 UTC) + lop 4h (cac moc 4h)."""
    hr = int(((c["k4"]["ot"] + 4 * 3600_000) // 3600_000) % 24)
    if hr == 0:
        r = signal_v2(sym, c, btc)
        if r: return r
    return signal_h4(sym, c, btc)

SIGNALS = {"v1": signal, "v2": signal_v2, "v3": signal_v3}

# ---------------------------------------------------------------- context build
def iso(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

class Ctx:
    """Tra cuu chi bao 4h/1d da DONG truoc thoi diem t (khong nhin tuong lai)."""
    def __init__(self, data1h, fng=None, live_funding=None, news=None):
        self.k4, self.d1 = {}, {}
        self.data = data1h
        for sym, df in data1h.items():
            k = add_ind(resample(df, CFG.get("fast_h", 4))); k["hist_prev"] = k["hist"].shift()
            self.k4[sym] = k.set_index("ct")
            d = add_ind(resample(df, 24)); self.d1[sym] = d.set_index("ct")
        self.fng = fng or {}
        self.live_funding = live_funding or {}
        self.news = news or {}

    def latest(self, sym, ts):
        """Nen 4h va ngay da DONG gan nhat truoc thoi diem ts (dung cho lenh cho cham moc trong nen)."""
        if sym not in self.k4: return None
        kk = self.k4[sym].loc[:ts - 1]
        if len(kk) < 60: return None
        d = self.d1[sym]; dd = d[d.index <= ts]
        if len(dd) < 60: return None
        risk_off = False
        ro = self.news.get("risk_off_until")
        if ro:
            try:
                risk_off = ts < datetime.fromisoformat(ro.replace("Z", "+00:00")).timestamp() * 1000
            except Exception:
                pass
        return {"k4": kk.iloc[-1].to_dict(), "d1": dd.iloc[-1].to_dict(), "funding": self.live_funding.get(sym),
                "fng": None, "risk_off": risk_off}

    def __call__(self, sym, ts):
        if sym not in self.k4: return None
        k = self.k4[sym]; key = ts - 1
        if key not in k.index: return None
        row = k.loc[key]
        d = self.d1[sym]
        dd = d[d.index <= ts]
        if len(dd) < 60: return None
        drow = dd.iloc[-1]
        if len(k.loc[:key]) < 60: return None
        risk_off = False
        ro = self.news.get("risk_off_until")
        if ro:
            try:
                risk_off = ts < datetime.fromisoformat(ro.replace("Z", "+00:00")).timestamp() * 1000
            except Exception:
                pass
        return {"k4": row.to_dict(), "d1": drow.to_dict(),
                "funding": self.live_funding.get(sym),
                "fng": self.fng.get(int(ts // 1000) // 86400 - 1, self.fng.get(int(ts // 1000) // 86400)),
                "risk_off": risk_off}

# ---------------------------------------------------------------- runners
TRADE_COLS = ["id","symbol","side","kind","action","time_open","time","entry","price","qty","lev",
              "pnl","pnl_total_trade","R","reason","equity_after"]

def run_backtest(days):
    print(f"Backtest {days} ngay, symbols {CFG['symbols']}")
    cache = os.environ.get("BT_CACHE")
    syms = os.environ.get("BT_SYMBOLS", "").split(",") if os.environ.get("BT_SYMBOLS") else CFG["symbols"]
    CFG["symbols"] = syms
    data = {}
    for s in syms:
        fp = os.path.join(cache, s + ".csv.gz") if cache else None
        if fp and os.path.exists(fp):
            data[s] = pd.read_csv(fp)
            if os.environ.get("BT_REFRESH"):  # noi them nen moi tu lan cache truoc
                last = int(data[s].ot.max()); rows = []
                cur = last + 3600_000
                while cur < time.time() * 1000 - 3600_000:
                    r = klines(s, "1h", 1000, start=cur)
                    if not r: break
                    rows += r; cur = r[-1][0] + 3600_000
                    if len(r) < 1000: break
                if rows:
                    new = to_df(rows); new = new[new.ct < time.time() * 1000]
                    data[s] = pd.concat([data[s], new]).drop_duplicates("ot").sort_values("ot").reset_index(drop=True)
                    data[s].to_csv(fp, index=False)
        else:
            data[s] = history_1h(s, days)
            if cache:
                os.makedirs(cache, exist_ok=True); data[s].to_csv(fp, index=False)
    fp = os.path.join(cache, "fng.json") if cache else None
    if fp and os.path.exists(fp):
        fng = {int(k): v for k, v in load_json(fp, {}).items()}
    else:
        fng = fear_greed_history()
        if cache: json.dump(fng, open(fp, "w"))
    ctx = Ctx(data, fng=fng)
    trades, events = [], []
    eng = Engine(new_state(), trades.append, lambda t, m: events.append((iso(t), m)))
    idx = {s: df.set_index("ct") for s, df in data.items()}
    all_ts = sorted(set().union(*[set(df.ct) for df in data.values()]))
    warm = all_ts[0] + 70 * 86400_000
    curve = []
    for ct in all_ts:
        bars = {s: idx[s].loc[ct] for s in idx if ct in idx[s].index}
        prices = {s: b["c"] for s, b in bars.items()}
        tsc = ct + 1
        eng.on_hour(tsc, bars, ctx if ct >= warm else None, lambda s, t: CFG["funding_default"], prices)
        if (tsc // 3600_000) % 24 == 0:
            curve.append((tsc, eng.s["equity"]))
    eq = np.array([c[1] for c in curve])
    peak = np.maximum.accumulate(eq)
    mdd = (1 - eq / peak).max()
    closes = [t for t in trades if t["action"] == "CLOSE"]
    wins = [t for t in closes if float(t["pnl_total_trade"]) > 0]
    rets = np.diff(eq) / eq[:-1]
    sharpe = rets.mean() / rets.std() * math.sqrt(365) if rets.std() > 0 else 0
    # buy & hold BTC
    b = data["BTCUSDT"]; bh = b.c.iloc[-1] / b[b.ct >= warm].c.iloc[0] - 1
    lines = [f"# Backtest {iso(warm)} -> {iso(all_ts[-1]+1)}",
             f"- Von: {CFG['start_equity']:.0f} -> **{eq[-1]:.2f} USD** ({eq[-1]/CFG['start_equity']-1:+.1%})",
             f"- Max drawdown: {mdd:.1%} | Sharpe (ngay, nam hoa): {sharpe:.2f}",
             f"- So lenh dong: {len(closes)} | Thang: {len(wins)} ({(len(wins)/max(1,len(closes))):.0%})",
             f"- Buy&hold BTC cung ky: {bh:+.1%}",
             f"- Su kien: {events[:10]}",
             "", "| ky | lenh | P&L USD |", "|---|---|---|"]
    by = {}
    for t in closes:
        k = (t["kind"], t["side"]); by.setdefault(k, []).append(float(t["pnl_total_trade"]))
    for k, v in sorted(by.items()):
        lines.append(f"| {k[0]} {k[1]} | {len(v)} | {sum(v):+.2f} (thang {sum(1 for x in v if x>0)}/{len(v)}) |")
    rep = "\n".join(lines)
    print(rep)
    os.makedirs(os.path.join(ROOT, "backtest"), exist_ok=True)
    with open(os.path.join(ROOT, "backtest", "report.md"), "w") as f: f.write(rep + "\n")
    with open(os.path.join(ROOT, "backtest", "trades.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, TRADE_COLS); w.writeheader(); w.writerows(trades)
    with open(os.path.join(ROOT, "backtest", "equity.csv"), "w") as f:
        f.write("time,equity\n" + "".join(f"{iso(t)},{e:.2f}\n" for t, e in curve))

def load_json(path, default):
    try:
        with open(path) as f: return json.load(f)
    except Exception:
        return default

def run_live():
    os.makedirs(STATE_DIR, exist_ok=True)
    sp = os.path.join(STATE_DIR, "state.json")
    st = load_json(sp, None) or new_state()
    now = int(time.time() * 1000)
    if not st.get("started"):
        st["started"] = now - (now % 3600_000)
        st["last_ts"] = st["started"] - 1
    news = load_json(os.path.join(ROOT, "news.json"), {})
    data = {}
    for s in CFG["symbols"]:
        try:
            data[s] = history_1h(s, 320)  # du cho EMA200 khung ngay
        except Exception as e:
            print("WARN", s, e, file=sys.stderr)
    data = {s: df[df.ct < now] for s, df in data.items()}  # chi nen da dong
    funding, oi = {}, {}
    for s in data:
        fr, src = funding_now(s)
        if fr is not None: funding[s] = fr
        oi[s] = open_interest(s)
    fng_hist = fear_greed_history()
    ctx = Ctx(data, fng=fng_hist, live_funding=funding, news=news)
    new_trades, events = [], []
    eng = Engine(st, new_trades.append, lambda t, m: events.append({"time": iso(t), "msg": m}))
    idx = {s: df.set_index("ct") for s, df in data.items()}
    pending = sorted(set().union(*[set(df.ct[df.ct > st["last_ts"]]) for df in data.values()]))
    dec_rows = []
    def log_decisions(tsc):
            bctx = ctx("BTCUSDT", tsc)
            for s in CFG["symbols"]:
                c = ctx(s, tsc)
                if c is None or bctx is None: continue
                d, b = c["d1"], bctx["d1"]
                bull = b["c"] > b["ema200"]
                lvl = d["hh20"] if bull else d["ll20"]
                opened = [t for t in new_trades if t["symbol"] == s and t["action"] == "OPEN" and t["time"] == iso(tsc)]
                if opened: act = "VAO LENH " + opened[0]["side"]
                elif s in st["positions"]: act = "dang giu vi the"
                elif c.get("risk_off"): act = "dung ngoai: khoa tin (" + str(news.get("note", ""))[:60] + ")"
                elif tsc < st.get("pause_until", 0): act = "dung ngoai: dang nghi do drawdown"
                else: act = "dung ngoai: chua pha moc"
                dec_rows.append({"time": iso(tsc), "symbol": s, "close": round(float(d["c"]), 6),
                                 "regime": "bo (chi long)" if bull else "gau (chi short)",
                                 "trigger": ("long > " if bull else "short < ") + f"{lvl:.6g}",
                                 "rsi_d": round(float(d["rsi"]), 1), "funding": funding.get(s), "action": act})

    for ct in pending:
        bars = {s: idx[s].loc[ct] for s in idx if ct in idx[s].index}
        prices = {s: b["c"] for s, b in bars.items()}
        eng.on_hour(ct + 1, bars, ctx, lambda s, t: funding.get(s, CFG["funding_default"]), prices)
        st["last_ts"] = ct
        if ((ct + 1) // 3600_000) % 24 == 0:
            log_decisions(ct + 1)
    if dec_rows:
        dp = os.path.join(STATE_DIR, "decisions.csv")
        newf = not os.path.exists(dp)
        with open(dp, "a", newline="") as f:
            w = csv.DictWriter(f, list(dec_rows[0].keys()))
            if newf: w.writeheader()
            w.writerows(dec_rows)
    last_prices = {s: float(df.c.iloc[-1]) for s, df in data.items() if len(df)}
    st["equity"] = eng.equity(last_prices)
    st["peak"] = max(st["peak"], st["equity"])
    st["updated"] = iso(now)
    st["data_source"] = _kline_host
    # ghi file
    tp = os.path.join(STATE_DIR, "trades.csv")
    newf = not os.path.exists(tp)
    with open(tp, "a", newline="") as f:
        w = csv.DictWriter(f, TRADE_COLS)
        if newf: w.writeheader()
        w.writerows(new_trades)
    ep = os.path.join(STATE_DIR, "equity.csv")
    newf = not os.path.exists(ep)
    with open(ep, "a") as f:
        if newf: f.write("time,equity,cash,open_positions,drawdown\n")
        f.write(f"{iso(now)},{st['equity']:.2f},{st['cash']:.2f},{len(st['positions'])},{1-st['equity']/st['peak']:.4f}\n")
    evp = os.path.join(STATE_DIR, "events.jsonl")
    with open(evp, "a") as f:
        for t in new_trades: f.write(json.dumps({"type": "trade", **t}, ensure_ascii=False) + "\n")
        for e in events: f.write(json.dumps({"type": "event", **e}, ensure_ascii=False) + "\n")
    # snapshot thi truong de bao cao
    snap = {}
    for s in data:
        c = ctx(s, int(data[s].ct.iloc[-1]) + 1) if len(data[s]) else None
        k = ctx.k4[s].iloc[-1]
        snap[s] = {"price": last_prices.get(s), "rsi4h": round(float(k["rsi"]), 1), "ema20_4h": round(float(k["ema20"]), 6),
                   "ema50_4h": round(float(k["ema50"]), 6), "macd_hist_4h": round(float(k["hist"]), 6),
                   "atr4h": round(float(k["atr"]), 6), "funding": funding.get(s), "oi": oi.get(s)}
        dd_ = ctx.d1[s].iloc[-1]
        snap[s].update({"d_close": float(dd_["c"]), "d_ema50": float(dd_["ema50"]), "d_ema200": float(dd_["ema200"]),
                        "d_hh20": float(dd_["hh20"]), "d_ll20": float(dd_["ll20"]), "d_rsi": round(float(dd_["rsi"]), 1),
                        "d_atr": float(dd_["atr"])})
    st["market"] = snap
    st["fng"] = fng_hist.get(now // 1000 // 86400) or fng_hist.get(now // 1000 // 86400 - 1)
    st["positions_view"] = [{"symbol": s, "side": "LONG" if p["side"] == 1 else "SHORT", "kind": p["kind"],
                              "entry": p["entry"], "stop": p["stop"], "init_stop": p["init_stop"], "liq": p["liq"], "lev": p["lev"],
                              "qty": p["qty"], "margin": round(p["margin"], 2),
                              "upnl": round(p["side"] * p["qty"] * (last_prices.get(s, p["entry"]) - p["entry"]), 2),
                              "opened": iso(p["opened"]), "reason": p["reason"]}
                             for s, p in st["positions"].items()]
    with open(sp, "w") as f: json.dump(st, f, indent=1, default=float)
    # nen cho dashboard
    cand = {}
    for s_ in data:
        try:
            d1 = to_df(klines(s_, "1d", 150))
        except Exception:
            d1 = resample(data[s_], 24)
        cand[s_] = {"1h": data[s_][["ot","o","h","l","c","v"]].tail(240).values.round(8).tolist(),
                    "1d": d1[["ot","o","h","l","c","v"]].tail(150).values.round(8).tolist()}
    with open(os.path.join(STATE_DIR, "candles.json"), "w") as f: json.dump(cand, f)
    print(f"{iso(now)} equity {st['equity']:.2f} | lenh moi {len(new_trades)} | vi the {list(st['positions'])} | nguon {_kline_host}")
    return st, ctx, funding

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "live"
    if mode == "backtest":
        days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 730
        run_backtest(days)
    else:
        run_live()
