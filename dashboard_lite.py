"""Dashboard nhe cho dien thoai (15/12/2026): so du, lenh dang mo, 20 lenh gan nhat. Khong JS, khong bieu do.
Chay: python3 paper-bot/dashboard_lite.py > out.html"""
import csv, json, os, subprocess, html
from datetime import datetime, timezone, timedelta

D = os.path.dirname(os.path.abspath(__file__))
ST = os.environ.get("DASH_STATE_ROOT", os.path.join(D, "state"))
REPO = "https://github.com/khanh159fi-commits/paper-bot"
VN = timezone(timedelta(hours=7))

def vn(t):
    try:
        return datetime.strptime(t, "%Y-%m-%d %H:%M UTC").replace(tzinfo=timezone.utc).astimezone(VN).strftime("%d/%m %H:%M")
    except Exception:
        return t or ""

def f(x, n=2):
    try: return f"{float(x):,.{n}f}"
    except Exception: return ""

def px(x):
    x = float(x); return f"{x:,.2f}" if x >= 100 else f"{x:.4g}"

s = json.load(open(os.path.join(ST, "state.json")))
eq, start, peak = s["equity"], 1000.0, max(s.get("peak", 1000), 1000)
pnl = eq - start; dd = (1 - eq / peak) * 100
mk = s.get("market", {})
trades = list(csv.DictReader(open(os.path.join(ST, "trades.csv"), encoding="utf-8")))
try:
    sha = subprocess.check_output(["git", "-C", D, "log", "-1", "--format=%H", "--", "state"], text=True).strip()
except Exception:
    sha = ""
upd = s.get("updated", "")
c = lambda v: "g" if v >= 0 else "r"

out = [f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Bot paper trade</title><style>
body{{margin:0;font:14px/1.4 -apple-system,system-ui,sans-serif;background:#0b0e11;color:#eaecef;padding:12px}}
h1{{font-size:15px;margin:0 0 8px;color:#848e9c;font-weight:500}}.big{{font-size:28px;font-weight:700}}
.g{{color:#0ecb81}}.r{{color:#f6465d}}.m{{color:#848e9c;font-size:12px}}
.card{{background:#1e2329;border-radius:8px;padding:10px;margin:10px 0}}
table{{width:100%;border-collapse:collapse;font-size:13px}}td,th{{padding:5px 4px;border-bottom:1px solid #2b3139;text-align:right}}
th{{color:#848e9c;font-weight:500}}td:first-child,th:first-child{{text-align:left}}a{{color:#f0b90b}}
</style></head><body>
<h1>Bot paper trade · vốn ảo 1.000 USD</h1>
<div class="big">{f(eq)} USD</div>
<div class="{c(pnl)}">{'+' if pnl>=0 else ''}{f(pnl)} USD ({'+' if pnl>=0 else ''}{pnl/10:.2f}%) từ đầu</div>
<div class="m">Sụt vốn {dd:.1f}% · Cập nhật {html.escape(str(upd))}</div>"""]

pv = s.get("positions_view") or []
out.append('<div class="card"><b>Lệnh đang mở</b>')
if not pv:
    out.append('<div class="m">Không có lệnh mở.</div>')
for p in pv:
    cur = mk.get(p["symbol"], {}).get("price")
    u = p.get("upnl", 0); risk = abs(p["entry"] - p["init_stop"]) * p["qty"]
    out.append(f"""<table><tr><td><b>{p['symbol'].replace('USDT','')}</b> <span class="{'r' if p['side']=='SHORT' else 'g'}">{p['side']}</span> {p['lev']}x</td>
<td class="{c(u)}"><b>{'+' if u>=0 else ''}{f(u)} USD</b></td></tr>
<tr><td>Giá vào</td><td>{px(p['entry'])}</td></tr><tr><td>Giá hiện tại</td><td>{px(cur) if cur else ''}</td></tr>
<tr><td>Khối lượng</td><td>{p['qty']:.5g} {p['symbol'].replace('USDT','')} ≈ {f(p['qty']*(cur or p['entry']))} USD</td></tr>
<tr><td>Ký quỹ · thanh lý</td><td>{f(p.get('margin',0))} USD · {px(p['liq']) if p.get('liq') else ''}</td></tr>
<tr><td>Dừng lỗ</td><td>{px(p['stop'])}</td></tr><tr><td>Lỗ tối đa ban đầu</td><td>{f(risk)} USD</td></tr>
<tr><td>Mở lúc (VN)</td><td>{vn(p['opened'])}</td></tr></table>
<div class="m">{html.escape(p.get('reason',''))}</div>""")
out.append("</div>")

out.append('<div class="card"><b>20 lệnh gần nhất</b><table><tr><th>Giờ VN</th><th>Coin</th><th>Lệnh</th><th>Giá</th><th>Lãi/lỗ</th></tr>')
rows = trades[-20:][::-1]
if not rows:
    out.append('<tr><td colspan="5" class="m">Chưa có lệnh.</td></tr>')
for t in rows:
    act = {"OPEN": "Mở", "CLOSE": "Đóng", "PARTIAL": "Chốt 1 phần"}.get(t["action"], t["action"])
    pl = t["pnl_total_trade"] if t["action"] == "CLOSE" else ""
    plv = float(pl) if pl else None
    out.append(f"<tr><td>{vn(t['time'])}</td><td>{t['symbol'].replace('USDT','')}</td><td>{act} {t['side']}</td>"
               f"<td>{px(t['price'])}</td><td class=\"{c(plv) if plv is not None else ''}\">{(('+' if plv>=0 else '')+f(plv)) if plv is not None else ''}</td></tr>")
out.append("</table></div>")

try:
    sh = json.load(open(os.path.join(ST, "shadow.json")))
    out.append('<div class="card"><b>Bản chạy thử song song</b><table><tr><th>Bản</th><th>Vốn</th><th>Sụt</th><th>Lệnh</th></tr>')
    for k, v in sh["results"].items():
        out.append(f'<tr><td>{html.escape(k)}</td><td class="{c(v["equity"]-1000)}">{f(v["equity"])}</td><td>{v["max_dd_pct"]:.1f}%</td><td>{v["closed"]}/{v["opened"]}</td></tr>')
    out.append(f'</table><div class="m">Từ {sh["start"]}. Sau 7 ngày bản thắng được đưa lên chạy thật.</div></div>')
except Exception:
    pass
out.append('<div class="card"><b>Giá thị trường</b><table>')
for k, v in mk.items():
    out.append(f"<tr><td>{k.replace('USDT','')}</td><td>{px(v['price'])}</td></tr>")
out.append("</table></div>")

out.append(f"""<div class="m">Bằng chứng gốc trên GitHub (bản này chỉ để xem nhanh): bản ghi
<a href="{REPO}/commit/{sha}">{sha[:10]}</a> · <a href="{REPO}/blob/main/state/trades.csv">trades.csv</a></div></body></html>""")
print("\n".join(out))
