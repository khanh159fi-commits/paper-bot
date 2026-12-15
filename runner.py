"""Chay lien tuc (15/12/2026, Khanh yeu cau quet tung giay): moi giay lay gia 5 coin, khop lenh cho tai moc va
dung lo ngay khi gia cham. Moi gio goi bot.run_live() de xu ly nen da dong (trailing, hoa von, funding, moc moi).
Thuan code, khong goi Claude. Moi lenh moi -> ghi file + commit/push ngay. Lich su chi ghi them, khong xoa/sua."""
import json, os, subprocess, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot, notify

DUR = float(os.environ.get("RUN_SECONDS", 20700))  # ~5h45, de job sau noi tiep
TICK = float(os.environ.get("TICK_SECONDS", 1))
REPO_ROOT = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=bot.ROOT, text=True).strip()
PX_URLS = ["https://data-api.binance.vision/api/v3/ticker/price", "https://api.binance.com/api/v3/ticker/price"]
bot.CFG["live_ticks"] = True

def sh(*a):
    return subprocess.run(a, cwd=REPO_ROOT, capture_output=True, text=True)

FAILS = 0

def commit(msg):
    try: notify.run()  # bao len dien thoai moi lenh vao/chot moi (ntfy.sh)
    except Exception as e: print("notify loi", e, file=sys.stderr)
    sh("git", "add", os.path.relpath(bot.STATE_DIR, REPO_ROOT))
    if sh("git", "diff", "--cached", "--quiet").returncode == 0: return
    sh("git", "commit", "-q", "-m", msg)
    global FAILS
    for i in range(4):
        if sh("git", "pull", "--rebase", "-q").returncode == 0 and sh("git", "push", "-q").returncode == 0:
            FAILS = 0; return
        sh("git", "rebase", "--abort")  # khong de ket trong trang thai rebase
        time.sleep(3 * (i + 1))
    FAILS += 1
    print("WARN push that bai", FAILS, file=sys.stderr)
    if FAILS >= 3:  # 15/12: ket push 2 tieng -> dung job, de cron chay lai tu main moi nhat; bao Khanh
        try: notify.send(notify.topic(), {"title": "BOT LỖI: không lưu được lên GitHub", "tags": ["warning"], "priority": 4,
                                          "message": "Runner dừng để chạy lại từ bản mới nhất. Lệnh đang mở vẫn giữ nguyên."})
        except Exception: pass
        sys.exit(1)

def prices():
    q = "?symbols=" + urllib.request.quote(json.dumps(bot.CFG["symbols"], separators=(",", ":")))
    for u in PX_URLS:
        try:
            with urllib.request.urlopen(urllib.request.Request(u + q, headers=bot.UA), timeout=5) as r:
                return {d["symbol"]: float(d["price"]) for d in json.loads(r.read().decode())}
        except Exception as e:
            last = e
    print("WARN gia:", last, file=sys.stderr); return None

def build_orders(st, ctx, now):
    t0 = now - now % 3600_000
    btc = ctx.latest("BTCUSDT", t0); out = {}
    if btc is None: return out
    for s in bot.CFG["symbols"]:
        c = ctx.latest(s, t0)
        if c is None: continue
        out[s] = {"orders": bot.touch_orders(s, c, btc), "risk_off": c.get("risk_off")}
    return out

def save(st, new_trades, events, px, now):
    sp = os.path.join(bot.STATE_DIR, "state.json")
    eq = bot.Engine(st, lambda t: None, lambda t, m: None).equity(px)
    st["equity"] = eq; st["peak"] = max(st["peak"], eq); st["updated"] = bot.iso(now)
    for s, v in st.get("market", {}).items():
        if s in px: v["price"] = px[s]
    st["positions_view"] = [{"symbol": s, "side": "LONG" if p["side"] == 1 else "SHORT", "kind": p["kind"],
                             "entry": p["entry"], "stop": p["stop"], "init_stop": p["init_stop"], "liq": p["liq"],
                             "lev": p["lev"], "qty": p["qty"], "margin": round(p["margin"], 2),
                             "upnl": round(p["side"] * p["qty"] * (px.get(s, p["entry"]) - p["entry"]), 2),
                             "opened": bot.iso(p["opened"]), "reason": p["reason"]} for s, p in st["positions"].items()]
    with open(sp, "w") as f: json.dump(st, f, indent=1, default=float)
    if new_trades:
        tp = os.path.join(bot.STATE_DIR, "trades.csv")
        with open(tp, "a", newline="") as f:
            import csv; csv.DictWriter(f, bot.TRADE_COLS).writerows(new_trades)
    if new_trades or events:
        with open(os.path.join(bot.STATE_DIR, "events.jsonl"), "a") as f:
            for t in new_trades: f.write(json.dumps({"type": "trade", **t}, ensure_ascii=False) + "\n")
            for e in events: f.write(json.dumps({"type": "event", **e}, ensure_ascii=False) + "\n")
    with open(os.path.join(bot.STATE_DIR, "equity.csv"), "a") as f:
        f.write(f"{bot.iso(now)},{eq:.2f},{st['cash']:.2f},{len(st['positions'])},{1 - eq / st['peak']:.4f}\n")

def main():
    sh("git", "pull", "--rebase", "-q")  # doc state moi nhat truoc khi bat dau
    t_end = time.time() + DUR
    st, ctx, funding = bot.run_live(); commit("paper-bot: xu ly nen da dong " + bot.iso(int(time.time() * 1000)))
    last_hour = int(time.time() // 3600); orders = build_orders(st, ctx, int(time.time() * 1000))
    last_save = time.time(); n = 0
    while time.time() < t_end:
        t1 = time.time(); now = int(t1 * 1000)
        if int(t1 // 3600) != last_hour and t1 % 3600 > 40:  # nen 1h moi da dong -> xu ly day du
            st, ctx, funding = bot.run_live()
            try:
                import shadow; shadow.run(ctx)
            except Exception as e:
                print("WARN shadow:", e, file=sys.stderr)
            commit("paper-bot: xu ly nen da dong " + bot.iso(now))
            last_hour = int(t1 // 3600); orders = build_orders(st, ctx, now); last_save = time.time()
            continue
        px = prices()
        if px:
            new_trades, events = [], []
            eng = bot.Engine(st, new_trades.append, lambda t, m: events.append({"time": bot.iso(t), "msg": m}))
            # 1) dung lo theo gia tung giay
            for s in list(st["positions"]):
                p = st["positions"][s]; x = px.get(s)
                if x is None: continue
                if (p["side"] == 1 and x <= p["stop"]) or (p["side"] == -1 and x >= p["stop"]):
                    why = "Chạm cắt lỗ (SL)" if p["stop"] == p["init_stop"] else "Chạm SL dời (hòa vốn/trailing)"
                    eng.close(s, 1.0, x, now, why + f" lúc giá {x:.6g}")
            # 2) lenh cho tai moc
            eq = eng.equity(px)
            if not st["killed"] and now >= st["pause_until"]:
                for s, o in orders.items():
                    if s in st["positions"] or o["risk_off"] or s not in px: continue
                    if len(st["positions"]) >= bot.CFG["max_positions"]: break
                    if now - st.get("cool", {}).get(s, 0) < bot.CFG.get("cooldown_h", 4) * 3600_000: continue
                    x = px[s]
                    for od in o["orders"]:
                        lv = od["level"] + od["side"] * bot.CFG.get("touch_buf", 0) * od["atr"]
                        mc = bot.CFG.get("max_chase_atr")
                        if mc is not None and abs(x - lv) > mc * od["atr"]: continue
                        if (od["side"] == -1 and x <= lv) or (od["side"] == 1 and x >= lv):
                            stop = x - od["side"] * od["k"] * od["atr"]
                            eng.open(s, od["side"], "TREND", x, stop, od["atr"], now,
                                     od["reason"] + f" (khớp lúc giá {x:.6g})", od["risk"], eng.equity(px))
                            break
            if new_trades or events:
                save(st, new_trades, events, px, now); last_save = time.time()
                commit("paper-bot: lenh moi " + bot.iso(now) + " " + ", ".join(f"{t['action']} {t['symbol']}" for t in new_trades))
                print(bot.iso(now), [f"{t['action']} {t['symbol']} {t['price']}" for t in new_trades], flush=True)
            elif time.time() - last_save > 600:
                save(st, [], [], px, now); last_save = time.time()
                commit("paper-bot: cap nhat " + bot.iso(now))
        n += 1
        time.sleep(max(0, TICK - (time.time() - t1)))
    print("ket thuc vong", n, "luot quet")

if __name__ == "__main__":
    main()
