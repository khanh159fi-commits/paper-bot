- 2026-12-08: khoi tao v1 (trend + mean reversion, 4h/1d, BTC ETH SOL BNB XRP).
- 2026-12-08: backtest 4 nam (2/2023-12/2026, du lieu Binance 1h): v1 (4h trend + bat dinh/day) chi +15,6%, DD 34% -> loai.
  Chuyen sang v2: breakout khung ngay theo che do BTC/EMA200 (long khi bo, short khi gau), SL 2,5 ATR ngay, hoa von +1R, trailing 3,5 ATR sau +2R, rui ro 1,5%/lenh, toi da 3 vi the.
  v2 backtest: +45,4%, DD 18,3%, 101 lenh, thang 39%. Train (2/2023-5/2025) +26,4%; test (6/2025-12/2026) +14,9%. BTC giu nguyen cung ky +97% (DD ~60%).
- 2026-12-08: sua loi live chi lay 1000 nen 1h (khong du EMA200 ngay) -> lay 320 ngay. Ghi them candles.json + chi bao khung ngay cho dashboard.
- 2026-12-09: nghien cuu them (bat day qua ban, pullback EMA20, 12 coin, rui ro 2%): khong cai nao tot hon v2 o ca train va test -> giu v2. Chi tiet: SO-TAY.md
- 2026-12-09: them state/decisions.csv (ghi quyet dinh moi lan dong nen ngay, ke ca dung ngoai). Quy tac luu tru append-only.

## 2026-12-15 — v3: thêm lớp breakout 4h (chạy song song v2)
- Lý do: Khánh yêu cầu bot phải giao dịch, không đứng ngoài nhiều tuần (v2 chỉ vào khi đóng NGÀY phá đỉnh/đáy 20 ngày: 0 lệnh trong 7 ngày đầu).
- Luật mới: ngoài v2 lúc 7h sáng VN, mỗi nến 4h kiểm tra breakout 20 nến 4h theo chế độ BTC/EMA200 ngày (short khi BTC dưới EMA200, coin đóng 4h dưới đáy 20 nến 4h, EMA20<EMA50 4h, dưới EMA50 ngày; long ngược lại). SL 2,5 ATR 4h, rủi ro 1%/lệnh. Quản lý lệnh, đòn bẩy ≤5x, trần rủi ro 4,5%, ngắt DD 8/15/25% giữ nguyên.
- Backtest 2/2023–12/2026 (5 coin): v2 +45,5% DD 18,3%, 101 lệnh (train +26,4%, test +15,0%). v3 +38,4% DD 23,4%, 227 lệnh (train +12,2%, test +23,4%); tỉ lệ thắng 33%, R TB +0,13.
- Đánh đổi nói thẳng: số lệnh gấp đôi, lời giai đoạn gần tốt hơn, nhưng DD tệ nhất lên 23,4% (sát ngưỡng dừng 25%) và giai đoạn train kém hơn. Không đạt luật nhận cải tiến cũ; áp dụng vì yêu cầu của Khánh. Theo dõi: nếu DD thực tế >12% sẽ giảm rủi ro lớp 4h xuống 0,5%.

## 2026-12-15 — v4: lệnh chờ tại mốc, quét giá từng giây
- Khánh yêu cầu: không chờ giờ cố định, giá chạm mốc là vào; quét liên tục.
- Mốc giống v3 (đáy/đỉnh 20 nến 4h và 20 ngày, theo chế độ BTC/EMA200 ngày) nhưng khớp ngay khi giá CHẠM mốc, không chờ đóng nến. SL kiểm tra mỗi giây. Sau khi đóng lệnh, chờ 4h mới vào lại cùng coin.
- runner.py: vòng lặp ~5h45 trên GitHub Actions, mỗi giây lấy giá 5 coin; mỗi giờ chạy run_live() xử lý nến đã đóng (hòa vốn, trailing, funding, mốc mới). Không gọi Claude.
- Backtest (khớp theo high/low nến 1h): v3 +38,4% DD 23,4% (train +12,2%, test +23,4%); v4 +22,7% DD 23,5% (train −0,5%, test +23,1%), 263 lệnh, thắng 32%. Thêm vùng đệm 0,25 ATR: +28,8% nhưng test chỉ +3,9% → không dùng.
- Đánh đổi nói thẳng: vào ngay khi chạm dính nhiều cú phá giả hơn chờ đóng nến, lời 4 năm thấp hơn v3; giai đoạn gần tương đương.

## 2026-12-15 — Chạy thử song song (shadow) + tự nâng cấp
- shadow.py: mỗi giờ chạy lại các bản ứng viên trên đúng nến thật từ ngày bắt đầu, vốn ảo riêng 1.000 USD/bản, ghi state/shadow.json (dashboard hiện bảng).
- Ứng viên đầu tiên (15/12): A = v3 chờ đóng nến 4h; B = v4 vùng đệm 0,5 ATR; C = v4 không đuổi giá quá 0,5 ATR so với mốc (thêm tham số max_chase_atr).
- Luật tự đưa lên chạy thật: sau ≥7 ngày, bản nào vốn cao hơn bản đang chạy, sụt vốn không tệ hơn 2 điểm và có ≥3 lệnh đóng → phiên tự học 19:53 đổi CFG, ghi CHANGELOG, báo Khánh 1 dòng.
- Chỉ số đo lường trong shadow.json (Khánh yêu cầu): expectancy (USD và R), profit factor, winrate, max DD, Sharpe ngày năm hóa, số lệnh. Luật lên thật thêm: PF > bản đang chạy, expectancy_R > 0.
- notify.py: mỗi lệnh VÀO/CHỐT mới trong trades.csv → đẩy thông báo ntfy.sh lên điện thoại (coin, chiều, giá, SL, lời/lỗ, số dư). Con trỏ ở state/notified.txt.

## 2026-12-15 tối — Sửa lỗi runner không lưu được 2 tiếng
- Lỗi: job xếp hàng giữ commit cũ lúc xếp hàng (13:23) nhưng chạy lúc 14:04 → push xung đột, kẹt rebase, 14:04–16:05 UTC không lưu state (không có lệnh nào trong khoảng này, đã soát log).
- Sửa: checkout ref main; runner git pull trước khi đọc state; push lỗi thì rebase --abort; 3 lần lỗi liên tiếp → báo điện thoại + dừng job để cron chạy lại.
