"""Bao tuc thi len dien thoai qua ntfy.sh moi khi bot VAO / CHOT lenh.
Doc cac dong moi trong state/trades.csv (id > state/notified.txt), gui 1 tin/dong, roi luu con tro.
Topic: bien moi truong NTFY_TOPIC, neu khong co thi doc ntfy_topic.txt."""
import csv, json, os, urllib.request
ROOT = os.path.dirname(os.path.abspath(__file__)); ST = os.path.join(ROOT, "state")
PTR = os.path.join(ST, "notified.txt")

def topic():
    t = os.environ.get("NTFY_TOPIC")
    if t: return t.strip()
    p = os.path.join(ROOT, "ntfy_topic.txt")
    return open(p).read().strip() if os.path.exists(p) else None

def fmt(x, d=2):
    try: x = float(x)
    except Exception: return str(x)
    if abs(x) >= 1000: return f"{x:,.0f}"
    return f"{x:,.{d if abs(x) >= 1 else 4}f}"

def odds(reason):
    """Ti le thang lich su cua setup tuong tu (backtest), khong phai xac suat chac chan."""
    try:
        st = json.load(open(os.path.join(ROOT, "setup_stats.json")))
        k = ("4h" if "nến 4h" in reason or "nến 8h" in reason else "ngay") + "|" + ("Long" if reason.startswith("Long") else "Short")
        v = st[k]; return f"Setup này trong lịch sử: thắng {v['win']}% ({v['n']} lệnh), TB {v['avgR']:+.2f}R/lệnh\n"
    except Exception:
        return ""

def build(r):
    coin = r["symbol"].replace("USDT", ""); side = r["side"]; act = r["action"]
    sl = r["reason"].split("SL ")[-1].split(" ")[0] if "SL " in r["reason"] else "?"
    if act == "OPEN":
        title = f"VÀO {side} {coin} @ {fmt(r['price'])}"
        usd = float(r["qty"]) * float(r["price"]); pct = usd / float(r["equity_after"]) * 100
        msg = f"Khối lượng {fmt(usd)} USD = {pct:.0f}% vốn (vốn bạn X USD → vào {pct:.0f}% × X)\nSL {fmt(sl)} | đòn bẩy {r['lev']}x | rủi ro ~1-1,5% vốn\n{odds(r['reason'])}Số dư: {fmt(r['equity_after'])} USD\n{r['reason'][:180]}"
        tags, prio = ["green_circle" if side == "LONG" else "red_circle"], 4
    else:
        pnl = float(r["pnl_total_trade"] or r["pnl"] or 0)
        kind = "CHỐT" if act == "CLOSE" else "CHỐT 1 PHẦN"
        title = f"{kind} {side} {coin} @ {fmt(r['price'])}: {'+' if pnl >= 0 else ''}{pnl:.2f} USD"
        R = f" ({r['R']}R)" if r.get("R") else ""
        msg = f"Vào {fmt(r['entry'])} → ra {fmt(r['price'])}{R}\nSố dư: {fmt(r['equity_after'])} USD\nLý do: {r['reason'][:150]}"
        tags, prio = ["moneybag" if pnl >= 0 else "x"], 4
    return {"title": title, "message": msg, "tags": tags, "priority": prio,
            "click": "https://github.com/khanh159fi-commits/paper-bot/blob/main/state/trades.csv"}

def send(t, body):
    urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/", data=json.dumps(dict(body, topic=t)).encode(),
                           headers={"Content-Type": "application/json"}), timeout=10).read()

def run_be(t):
    """Bao khi lenh da doi SL ve hoa von (het rui ro). Ghi nho id da bao o state/notified_be.json."""
    sp, bp = os.path.join(ST, "state.json"), os.path.join(ST, "notified_be.json")
    if not os.path.exists(sp): return
    done = json.load(open(bp)) if os.path.exists(bp) else []
    tp = os.path.join(ST, "notified_trail.json"); trail = json.load(open(tp)) if os.path.exists(tp) else {}
    for p in json.load(open(sp)).get("positions_view", []):
        key = f"{p['symbol']}|{p['opened']}"
        if key in done:
            # trailing: bao khi SL doi them >= 0,5R so voi lan bao truoc
            last = trail.get(key, p["stop"]); R = abs(p["entry"] - p["init_stop"])
            if R and (p["stop"] - last) * (1 if p["side"] == "LONG" else -1) >= 0.5 * R:
                try:
                    send(t, {"title": f"DỜI SL {p['side']} {p['symbol'].replace('USDT','')} → {fmt(p['stop'])}", "tags": ["arrow_right"], "priority": 3,
                             "message": f"Khóa lời: SL mới {fmt(p['stop'])} (vào {fmt(p['entry'])}). Lời tạm {p.get('upnl', 0):+.2f} USD."})
                    trail[key] = p["stop"]
                except Exception as e:
                    print("ntfy loi:", e)
            continue
        safe = (p["stop"] >= p["entry"]) if p["side"] == "LONG" else (p["stop"] <= p["entry"])
        if not safe: continue
        coin = p["symbol"].replace("USDT", "")
        try:
            send(t, {"title": f"HÒA VỐN {p['side']} {coin}: lệnh hết rủi ro", "tags": ["shield"], "priority": 3,
                     "message": f"SL dời về {fmt(p['stop'])} (giá vào {fmt(p['entry'])}). Lời tạm {p.get('upnl', 0):+.2f} USD. Giờ chỉ còn lời hoặc hòa."})
        except Exception as e:
            print("ntfy loi:", e); return
        done.append(key); trail[key] = p["stop"]
    json.dump(done, open(bp, "w")); json.dump(trail, open(tp, "w"))

def run():
    t = topic()
    if not t: return 0
    try: run_be(t)
    except Exception as e: print("be loi", e)
    p = os.path.join(ST, "trades.csv")
    if not os.path.exists(p): return 0
    last = int(open(PTR).read().strip() or 0) if os.path.exists(PTR) else 0
    rows = [r for r in csv.DictReader(open(p, encoding="utf-8")) if r["id"].isdigit() and int(r["id"]) > last]
    sent = 0
    for r in rows:
        body = dict(build(r), topic=t)
        try:
            urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/", data=json.dumps(body).encode(),
                                   headers={"Content-Type": "application/json"}), timeout=10).read()
        except Exception as e:
            print("ntfy loi:", e); break
        last = int(r["id"]); sent += 1
    open(PTR, "w").write(str(last))
    return sent

if __name__ == "__main__":
    print("sent", run())
