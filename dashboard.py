#!/usr/bin/env python3
"""Tao trang dashboard HTML (du lieu nhung san) tu state/ va backtest/.
python3 paper-bot/dashboard.py > /tmp/dash.html
"""
import csv, json, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
SROOT = os.environ.get("DASH_STATE_ROOT", ROOT)

def rcsv(p):
    try:
        with open(p) as f: return list(csv.DictReader(f))
    except FileNotFoundError: return []

st = json.load(open(os.path.join(SROOT, "state", "state.json")))
trades = rcsv(os.path.join(SROOT, "state", "trades.csv"))
eq = rcsv(os.path.join(SROOT, "state", "equity.csv"))
bt_eq = rcsv(os.path.join(ROOT, "backtest", "equity.csv"))
bt_tr = rcsv(os.path.join(ROOT, "backtest", "trades.csv"))
try: bt_rep = open(os.path.join(ROOT, "backtest", "report.md")).read()
except FileNotFoundError: bt_rep = ""
import subprocess
decisions = rcsv(os.path.join(SROOT, "state", "decisions.csv"))
try:
    gl = subprocess.run(["git", "-C", ROOT, "log", "-25", "--format=%H|%cI|%s", "--", "state"], capture_output=True, text=True).stdout
    commits = [dict(zip(["sha", "time", "msg"], l.split("|", 2))) for l in gl.strip().split("\n") if l]
except Exception:
    commits = []
for t in trades:  # ma commit dau tien chua dong lenh nay -> doi chieu tren GitHub
    key = ",".join([t["id"], t["symbol"], t["side"], t["kind"], t["action"], t["time_open"], t["time"]])
    try:
        out = subprocess.run(["git", "-C", ROOT, "log", "--reverse", "--format=%H", "-S", key, "--", "state/trades.csv"],
                             capture_output=True, text=True).stdout.split()
        t["commit"] = out[0] if out else ""
    except Exception:
        t["commit"] = ""
candles = {}
try: candles = json.load(open(os.path.join(SROOT, "state", "candles.json")))
except Exception: pass
news = {}
try: news = json.load(open(os.path.join(ROOT, "news.json")))
except Exception: pass

def thin(rows, n=400):
    if len(rows) <= n: return rows
    step = len(rows) / n
    return [rows[int(i * step)] for i in range(n)] + [rows[-1]]

data = {
    "updated": st.get("updated"), "equity": st.get("equity"), "cash": st.get("cash"), "peak": st.get("peak"),
    "start": 1000, "started": st.get("started"), "killed": st.get("killed"), "pause_until": st.get("pause_until"),
    "positions": st.get("positions_view", []), "market": st.get("market", {}), "fng": st.get("fng"),
    "trades": trades, "equity_curve": [[r["time"], float(r["equity"])] for r in thin(eq)],
    "bt_curve": [[r["time"], float(r["equity"])] for r in thin(bt_eq)],
    "bt_report": bt_rep, "bt_trades": len([t for t in bt_tr if t["action"] == "CLOSE"]), "news": news, "candles": candles, "decisions": decisions[-300:], "decisions_total": len(decisions), "commits": commits,
}
tpl = open(os.path.join(ROOT, "dashboard_template.html")).read()
sys.stdout.write(tpl.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
