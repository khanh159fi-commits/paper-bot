import numpy as np, bot
def donchian(n=20, trend_ema="ema50", btc_filter=True, shorts=True, stop_atr=3.0):
    hh,ll=f"hh{n}",f"ll{n}"
    def f(sym,c,btc):
        d=c["d1"]; px=d["c"]; a=d["atr"]
        if not np.isfinite(a) or not np.isfinite(d.get(hh,np.nan)) or not np.isfinite(d.get(trend_ema,np.nan)): return None
        if c.get("risk_off"): return None
        bd=btc["d1"] if btc else None
        if px>d[hh] and px>d[trend_ema] and (not btc_filter or sym=="BTCUSDT" or bd["c"]>bd[trend_ema]):
            return dict(sym=sym,side=1,kind="TREND",stop=px-stop_atr*a,atr=a,score=d["roc30"],risk=bot.CFG["risk_trend"],
                        reason=f"Daily breakout long: dong ngay > dinh {n} ngay, > {trend_ema.upper()} ngay, RSI ngay {d['rsi']:.0f}")
        if shorts and px<d[ll] and px<d[trend_ema] and (not btc_filter or sym=="BTCUSDT" or bd["c"]<bd[trend_ema]):
            return dict(sym=sym,side=-1,kind="TREND",stop=px+stop_atr*a,atr=a,score=-d["roc30"],risk=bot.CFG["risk_trend"],
                        reason=f"Daily breakdown short: dong ngay < day {n} ngay, < {trend_ema.upper()} ngay, RSI ngay {d['rsi']:.0f}")
        return None
    return f

def regime(n=20, stop_atr=2.5, n_short=None, use_ema="ema200"):
    """Long chi khi BTC > EMA200 ngay; short chi khi BTC < EMA200 ngay."""
    ns = n_short or n
    def f(sym,c,btc):
        d=c["d1"]; px=d["c"]; a=d["atr"]; b=btc["d1"]
        need=[a,d.get(f"hh{n}"),d.get(f"ll{ns}"),d.get("ema50"),b.get(use_ema)]
        if any(x is None or not np.isfinite(x) for x in need): return None
        if c.get("risk_off"): return None
        bull = b["c"]>b[use_ema]
        if bull and px>d[f"hh{n}"] and px>d["ema50"]:
            return dict(sym=sym,side=1,kind="TREND",stop=px-stop_atr*a,atr=a,score=d["roc30"],risk=bot.CFG["risk_trend"],
                        reason=f"Long breakout ngay: dong > dinh {n} ngay, BTC > {use_ema.upper()} ngay (thi truong bo), RSI ngay {d['rsi']:.0f}")
        if (not bull) and px<d[f"ll{ns}"] and px<d["ema50"]:
            return dict(sym=sym,side=-1,kind="TREND",stop=px+stop_atr*a,atr=a,score=-d["roc30"],risk=bot.CFG["risk_trend"],
                        reason=f"Short breakdown ngay: dong < day {ns} ngay, BTC < {use_ema.upper()} ngay (thi truong gau), RSI ngay {d['rsi']:.0f}")
        return None
    return f

def ensemble(ns=(20,55), stop_atr=2.5):
    fs=[regime(n,stop_atr=stop_atr) for n in ns]
    def f(sym,c,btc):
        for g in fs:
            r=g(sym,c,btc)
            if r: return r
    return f

def v1_gated():
    def f(sym,c,btc):
        b=btc["d1"]
        if not np.isfinite(b.get("ema200",np.nan)): return None
        r=bot.signal(sym,c,btc)
        if not r: return None
        bull=b["c"]>b["ema200"]
        if (r["side"]==1)!=bull: return None
        return r
    return f

def pullback(stop_mult=2.0, rsi_lo=40, rsi_hi=62):
    def f(sym,c,btc):
        d=c["d1"]; b=btc["d1"]; px=d["c"]; a=d["atr"]
        need=[a,d.get("ema20"),d.get("ema50"),b.get("ema200")]
        if any(x is None or not np.isfinite(x) for x in need) or c.get("risk_off"): return None
        bull=b["c"]>b["ema200"]
        if (not bull) and d["ema20"]<d["ema50"] and d["h"]>=d["ema20"] and px<d["ema20"] and px<d["o"] and rsi_lo<=d["rsi"]<=rsi_hi:
            return dict(sym=sym,side=-1,kind="TREND",stop=max(d["h"],px+stop_mult*a*0.5)+0.5*a if False else px+stop_mult*a,atr=a,score=0.5,risk=bot.CFG["risk_trend"],
                        reason=f"Short pullback: hồi chạm EMA20 ngày rồi đóng đỏ dưới EMA20, EMA20<EMA50, BTC dưới EMA200; RSI ngày {d['rsi']:.0f}")
        if bull and d["ema20"]>d["ema50"] and d["l"]<=d["ema20"] and px>d["ema20"] and px>d["o"] and (100-rsi_hi)<=d["rsi"]<=(100-rsi_lo):
            return dict(sym=sym,side=1,kind="TREND",stop=px-stop_mult*a,atr=a,score=0.5,risk=bot.CFG["risk_trend"],
                        reason=f"Long pullback: chỉnh về EMA20 ngày rồi đóng xanh trên EMA20, EMA20>EMA50, BTC trên EMA200; RSI ngày {d['rsi']:.0f}")
    return f

def mr_daily(rsi_th=25, k=2.5, stop_mult=1.5):
    def f(sym,c,btc):
        d=c["d1"]; px=d["c"]; a=d["atr"]
        if not np.isfinite(a) or not np.isfinite(d.get("ema20",np.nan)) or c.get("risk_off"): return None
        if d["rsi"]<rsi_th and px<d["ema20"]-k*a and px>d["o"]:
            return dict(sym=sym,side=1,kind="MR",stop=px-stop_mult*a,atr=a,score=0.3,risk=bot.CFG["risk_mr"],target=d["ema20"],
                        reason=f"Bắt hồi quá bán: RSI ngày {d['rsi']:.0f}, giá dưới EMA20 {k} ATR, nến ngày đóng xanh")
        if d["rsi"]>100-rsi_th and px>d["ema20"]+k*a and px<d["o"]:
            return dict(sym=sym,side=-1,kind="MR",stop=px+stop_mult*a,atr=a,score=0.3,risk=bot.CFG["risk_mr"],target=d["ema20"],
                        reason=f"Bán quá mua: RSI ngày {d['rsi']:.0f}, giá trên EMA20 {k} ATR, nến ngày đóng đỏ")
    return f

def combo(*fs):
    def f(sym,c,btc):
        for g in fs:
            r=g(sym,c,btc)
            if r: return r
    return f

def v2_no_short_oversold(rsi_min=30, fng_min=None):
    """Gia thuyet 9/12: khong short khi RSI ngay < rsi_min (hoac F&G < fng_min) - tranh short luc dau hang."""
    def f(sym,c,btc):
        r=bot.signal_v2(sym,c,btc)
        if r and r["side"]==-1:
            if c["d1"]["rsi"]<rsi_min: return None
            if fng_min is not None and c.get("fng") is not None and c["fng"]<fng_min: return None
        return r
    return f

def bear_bounce(stop_mult=1.5, tgt="ema50"):
    """Gia thuyet 9/12 (Khanh hoi): thi truong gau, RSI ngay vua <30, gia dong ngay vuot lai EMA20 -> long hoi ky thuat, muc tieu EMA50."""
    def f(sym,c,btc):
        d=c["d1"]; b=btc["d1"]; px=d["c"]; a=d["atr"]
        if any(not np.isfinite(x) for x in [a,d["ema20"],d["ema50"],b["ema200"]]) or c.get("risk_off"): return None
        if b["c"]<b["ema200"] and d.get("rsi_min5",d["rsi"])<35 and px>d["ema20"] and d["o"]<d["ema20"] and px<d["ema50"]:
            return dict(sym=sym,side=1,kind="MR",stop=px-stop_mult*a,atr=a,score=0.2,risk=bot.CFG["risk_mr"],target=d[tgt],
                        reason="Long hồi kỹ thuật trong thị trường gấu: đóng ngày vượt lại EMA20")
    return f

def v2_vol_scaled(atr_ref=0.05, floor=0.5):
    """Gia thuyet 10/12 (vol targeting, arXiv 2602.11708): giam rui ro khi bien dong ngay cao.
    risk = risk_trend * clip(atr_ref / (ATR ngay / gia), floor, 1)."""
    def f(sym,c,btc):
        r=bot.signal_v2(sym,c,btc)
        if r:
            ap=c["d1"]["atr"]/c["d1"]["c"]
            r["risk"]=r["risk"]*min(1.0,max(floor,atr_ref/ap))
        return r
    return f

def v2_regime_cross():
    """Gia thuyet 11/12 (che do thi truong): them dieu kien EMA50 ngay cua BTC cung phia EMA200 (death/golden cross) de loc whipsaw."""
    def f(sym,c,btc):
        r=bot.signal_v2(sym,c,btc)
        if r and btc:
            b=btc["d1"]
            if r["side"]==-1 and not b["ema50"]<b["ema200"]: return None
            if r["side"]==1 and not b["ema50"]>b["ema200"]: return None
        return r
    return f

def v2_tsmom(look="roc30"):
    """Gia thuyet 14/12 (time-series momentum, Liu & Tsyvinski 2021): chi vao khi loi suat 30 ngay cung chieu lenh."""
    def f(sym,c,btc):
        r=bot.signal_v2(sym,c,btc)
        if r:
            m=c["d1"].get(look)
            if m is None or m!=m or m*r["side"]<=0: return None
        return r
    return f

def h4_trend(n="20", k=2.5, risk=0.01, need_d=True):
    """15/12: breakout 4h theo che do BTC (EMA200 ngay). Short: 4h dong < day n nen 4h, < EMA50 4h, EMA20<EMA50 4h, (tuy chon) gia < EMA50 ngay."""
    def f(sym,c,btc):
        if not btc: return None
        k4,d,b=c["k4"],c["d1"],btc["d1"]
        px,a=k4["c"],k4["atr"]
        if not(a and a>0) or c.get("risk_off"): return None
        bull=b["c"]>b["ema200"]
        if bull and px>k4["hh"+n] and px>k4["ema50"] and k4["ema20"]>k4["ema50"] and (not need_d or d["c"]>d["ema50"]):
            return dict(sym=sym,side=1,kind="TREND",stop=px-k*a,atr=a,score=k4.get("hist",0),risk=risk,
                        reason=f"Long 4h: đóng 4h {px:.6g} > đỉnh {n} nến 4h {k4['hh'+n]:.6g}, EMA20>EMA50 4h; BTC trên EMA200 ngày")
        if (not bull) and px<k4["ll"+n] and px<k4["ema50"] and k4["ema20"]<k4["ema50"] and (not need_d or d["c"]<d["ema50"]):
            return dict(sym=sym,side=-1,kind="TREND",stop=px+k*a,atr=a,score=-k4.get("hist",0),risk=risk,
                        reason=f"Short 4h: đóng 4h {px:.6g} < đáy {n} nến 4h {k4['ll'+n]:.6g}, EMA20<EMA50 4h; BTC dưới EMA200 ngày")
        return None
    return f

def v2_plus_h4(**kw):
    """v2 luc dong ngay (00 UTC) + h4_trend cac moc 4h con lai."""
    g=h4_trend(**kw)
    def f(sym,c,btc):
        hr=int(((c["k4"]["ot"]+4*3600_000)//3600_000)%24)
        if hr==0:
            r=bot.signal_v2(sym,c,btc)
            if r: return r
        return g(sym,c,btc)
    return f
