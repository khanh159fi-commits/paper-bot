"""So sanh cung 1 luat breakout xu huong tren nhieu khung (Khanh hoi 15/12/2026).
Luat moi khung: gia cham day/dinh 20 nen -> vao ngay (lenh cho), loc: EMA20<EMA50 cung khung (short) / nguoc lai (long),
BTC duoi/tren EMA200 ngay. SL 2,5 ATR(14) cung khung; hoa von +1R; sau +2R trailing 3,5 ATR. Phi+truot 0,2% khu hoi.
Von: rui ro 1,5%/lenh, tong rui ro mo <=4,5%, toi da 3 vi the, lai kep. Nen 1h that 12/2022-12/2026, 5 coin."""
import sys, numpy as np, pandas as pd
D = "backtest/data"; SYMS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
COST = 0.002; N = 20; K = 2.5

def load(s):
    d = pd.read_csv(f"{D}/{s}.csv.gz"); d["t"] = pd.to_datetime(d.ot, unit="ms"); return d.set_index("t")[["o", "h", "l", "c"]]

def rs(d, tf):
    return d.resample(tf, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()

def atr(x, n=14):
    tr = pd.concat([x.h - x.l, (x.h - x.c.shift()).abs(), (x.l - x.c.shift()).abs()], axis=1).max(axis=1); return tr.rolling(n).mean()

def trades_for(s, h1, tf, btc_reg):
    x = rs(h1, tf); x["hh"] = x.h.rolling(N).max().shift(); x["ll"] = x.l.rolling(N).min().shift()
    x["e20"] = x.c.ewm(span=20).mean().shift(); x["e50"] = x.c.ewm(span=50).mean().shift(); x["atr"] = atr(x).shift()
    x["reg"] = btc_reg.reindex(x.index, method="ffill")
    out = []; pos = None
    for t, r in x.iterrows():
        if pos:
            sd, e, R, stp = pos["side"], pos["e"], pos["R"], pos["stop"]
            hit = (r.l <= stp) if sd == 1 else (r.h >= stp)
            if hit:
                px = min(r.o, stp) if sd == 1 else max(r.o, stp)
                out.append(dict(sym=s, t_in=pos["t"], t_out=t, side=sd, R=(sd * (px - e) - COST * e) / R)); pos = None
            else:
                best = r.h if sd == 1 else r.l; pos["best"] = max(pos["best"], best) if sd == 1 else min(pos["best"], best)
                gain = sd * (pos["best"] - e)
                if gain >= R: pos["stop"] = max(stp, e) if sd == 1 else min(stp, e)
                if gain >= 2 * R:
                    tr = pos["best"] - sd * 3.5 * r.atr
                    pos["stop"] = max(pos["stop"], tr) if sd == 1 else min(pos["stop"], tr)
            continue
        if np.isnan(r.atr) or np.isnan(r.reg): continue
        if r.reg < 0 and r.e20 < r.e50 and r.l <= r.ll:
            e = min(r.o, r.ll); pos = dict(side=-1, e=e, R=K * r.atr, stop=e + K * r.atr, best=e, t=t)
        elif r.reg > 0 and r.e20 > r.e50 and r.h >= r.hh:
            e = max(r.o, r.hh); pos = dict(side=1, e=e, R=K * r.atr, stop=e - K * r.atr, best=e, t=t)
        if pos:  # nen vao lenh: kiem tra SL ngay trong nen (bi quan)
            hit = (r.l <= pos["stop"]) if pos["side"] == 1 else (r.h >= pos["stop"])
            if hit: out.append(dict(sym=s, t_in=t, t_out=t, side=pos["side"], R=-1 - COST * pos["e"] / pos["R"])); pos = None
    return out

def equity(tr, risk=0.015, cap=3):
    tr = sorted(tr, key=lambda z: z["t_in"]); eq = 1000.0; openp = []; curve = []; taken = []
    events = sorted([(z["t_in"], 0, i) for i, z in enumerate(tr)] + [(z["t_out"], 1, i) for i, z in enumerate(tr)], key=lambda e: (e[0], e[1]))
    stake = {}
    for t, kind, i in events:
        if kind == 0:
            if len(stake) < cap: stake[i] = eq * risk
        elif i in stake:
            eq += stake.pop(i) * tr[i]["R"]; curve.append((t, eq)); taken.append(tr[i])
    c = pd.Series([v for _, v in curve], index=[t for t, _ in curve]) if curve else pd.Series([1000.0])
    return eq, c, taken

def stats(taken, c, eq):
    R = np.array([z["R"] for z in taken]); w = R[R > 0]; l = R[R <= 0]
    peak = c.cummax(); dd = ((peak - c) / peak).max() * 100
    wk = c.resample("W").last().ffill(); wk = pd.concat([pd.Series([1000.0], index=[wk.index[0] - pd.Timedelta("7D")]), wk])
    wr = wk.pct_change().dropna()
    return dict(n=len(R), win=round(len(w) / len(R) * 100) if len(R) else 0, avgR=round(R.mean(), 2) if len(R) else 0,
                PF=round(w.sum() / -l.sum(), 2) if len(l) else 0, ret=round((eq / 1000 - 1) * 100, 1), dd=round(dd, 1),
                wk_pos=round((wr > 0).mean() * 100), wk_avg=round(wr.mean() * 100, 2))

if __name__ == "__main__":
    h1 = {s: load(s) for s in SYMS}
    bd = rs(h1["BTCUSDT"], "1D"); reg = np.sign(bd.c - bd.c.ewm(span=200).mean()).shift()
    reg = reg.reindex(pd.date_range(reg.index[0], h1["BTCUSDT"].index[-1], freq="1h"), method="ffill")
    split = pd.Timestamp("2025-06-01")
    rows = []
    for tf in sys.argv[1:] or ["1h", "4h", "8h", "12h", "1D", "3D"]:
        tr = sum((trades_for(s, h1[s], tf, reg) for s in SYMS), [])
        eq, c, tk = equity(tr); a = stats(tk, c, eq)
        e1, c1, t1 = equity([z for z in tr if z["t_in"] < split]); a1 = stats(t1, c1, e1)
        e2, c2, t2 = equity([z for z in tr if z["t_in"] >= split]); a2 = stats(t2, c2, e2)
        for z in tk: z["reg"] = "tang" if reg.asof(z["t_in"]) > 0 else "giam"
        g = pd.DataFrame(tk); g["usd"] = 0.0
        by = g.groupby(["reg", "side"]).R.agg(["size", "sum"]).round(1).to_dict("index")
        print(tf, "theo che do/chieu (so lenh, tong R):", by, flush=True)
        rows.append(dict(tf=tf, **a, train_ret=a1["ret"], train_PF=a1["PF"], test_ret=a2["ret"], test_PF=a2["PF"]))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv("research/timeframes.csv", index=False)
