# Paper bot (tien ao, KHONG dung tai khoan that)

- Von gia dinh 1000 USD, futures USDT-M mo phong (long/short), gia public Binance.
- GitHub Actions chay `bot.py live` moi gio (phut 17). Lich su lenh: `state/trades.csv`; duong von: `state/equity.csv`; trang thai: `state/state.json`; su kien: `state/events.jsonl`.
- Rui ro: 1,5%/lenh xu huong, 0,75%/lenh bat dao chieu, SL bat buoc, don bay <=5x va thanh ly cach SL >=3 lan, toi da 3 vi the, tong rui ro mo <=4,5%.
- Drawdown: 8% giam nua khoi luong, 15% nghi 72h, 25% dong het va dung.
- `news.json`: Claude ghi `risk_off_until` truoc tin lon (FOMC, CPI) de bot khong mo lenh moi.
- Backtest: Actions > paper-bot > Run workflow, mode=backtest.

## Luu tru (Khanh yeu cau 9/12/2026: KHONG xoa, KHONG sua lich su)
- `state/trades.csv`, `state/equity.csv`, `state/events.jsonl`, `state/decisions.csv` chi GHI THEM, khong bao gio xoa/sua dong cu, ke ca lenh thua.
- Moi lan bot chay la 1 commit tren GitHub: xem toan bo lich su tai trang commits cua repo. Khong force-push, khong rewrite history.
- `decisions.csv`: moi lan dong nen ngay ghi quyet dinh cua tung coin (vao lenh / dung ngoai + ly do).
- `SO-TAY.md`: bai hoc, nguyen nhan gia chay, nghien cuu; chi them, khong xoa.

## Chạy ở đâu (từ 15/12/2026)
- Repo public này chỉ chứa bot giao dịch tiền ẢO (paper trading), không có dữ liệu cá nhân.
- `runner.py` chạy liên tục trên GitHub Actions, quét giá 5 coin mỗi giây, khớp lệnh chờ tại mốc và dừng lỗ ngay khi giá chạm.
- Dashboard realtime: https://khanh159fi-commits.github.io/paper-bot/ (thư mục `docs/`).
- Lịch sử `state/` chỉ ghi thêm, không xóa/sửa dòng cũ, không force-push. Lịch sử commit cũ chuyển nguyên từ repo gốc.
