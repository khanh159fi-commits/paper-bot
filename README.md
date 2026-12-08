# Paper bot (tien ao, KHONG dung tai khoan that)

- Von gia dinh 1000 USD, futures USDT-M mo phong (long/short), gia public Binance.
- GitHub Actions chay `bot.py live` moi gio (phut 17). Lich su lenh: `state/trades.csv`; duong von: `state/equity.csv`; trang thai: `state/state.json`; su kien: `state/events.jsonl`.
- Rui ro: 1,5%/lenh xu huong, 0,75%/lenh bat dao chieu, SL bat buoc, don bay <=5x va thanh ly cach SL >=3 lan, toi da 3 vi the, tong rui ro mo <=4,5%.
- Drawdown: 8% giam nua khoi luong, 15% nghi 72h, 25% dong het va dung.
- `news.json`: Claude ghi `risk_off_until` truoc tin lon (FOMC, CPI) de bot khong mo lenh moi.
- Backtest: Actions > paper-bot > Run workflow, mode=backtest.
