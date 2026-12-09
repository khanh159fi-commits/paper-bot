import os
import sys, os, json, math, copy, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bot
D=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backtest", "data")
import os
SY=os.environ.get("SY","").split(",") if os.environ.get("SY") else bot.CFG["symbols"]
bot.CFG["symbols"]=SY
data={s: pd.read_csv(f"{D}/{s}.csv.gz") for s in SY}
fng={int(k):v for k,v in json.load(open(f"{D}/fng.json")).items()}
CTX=bot.Ctx(data,fng=fng)
idx={s:df.set_index("ct") for s,df in data.items()}
ALL=sorted(set().union(*[set(df.ct) for df in data.values()]))
BASE=copy.deepcopy(bot.CFG)
SPLIT=int(pd.Timestamp("2025-06-01",tz="UTC").timestamp()*1000)
ROWS={ct:{s: idx[s].loc[ct] for s in idx if ct in idx[s].index} for ct in ALL}
def run(over=None, label=""):
    bot.CFG.clear(); bot.CFG.update(copy.deepcopy(BASE)); bot.CFG.update(over or {})
    trades=[]; ev=[]
    eng=bot.Engine(bot.new_state(), trades.append, lambda t,m: ev.append(m))
    warm=ALL[0]+70*86400_000; curve=[]
    for ct in ALL:
        bars=ROWS[ct]; prices={s:b["c"] for s,b in bars.items()}
        eng.on_hour(ct+1,bars,CTX if ct>=warm else None,lambda s,t:bot.CFG["funding_default"],prices)
        if ((ct+1)//3600_000)%24==0: curve.append((ct+1,eng.s["equity"]))
    t=np.array([c[0] for c in curve]); e=np.array([c[1] for c in curve])
    def stats(m):
        x=e[m]; 
        if len(x)<2: return (0,0)
        return (x[-1]/x[0]-1, (1-x/np.maximum.accumulate(x)).max())
    a=stats(t<SPLIT); b=stats(t>=SPLIT); full=stats(t>0)
    cl=[x for x in trades if x["action"]=="CLOSE"]
    print(f"{label:28s} FULL {full[0]:+7.1%} dd {full[1]:5.1%} | TRAIN {a[0]:+7.1%} dd {a[1]:5.1%} | TEST {b[0]:+7.1%} dd {b[1]:5.1%} | n={len(cl)} kill={eng.s['killed']}", flush=True)
    return trades, curve
