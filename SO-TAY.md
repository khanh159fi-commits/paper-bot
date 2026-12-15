# Sổ tay giao dịch của bot

## 1. Bot tin vào gì (đã kiểm chứng trên dữ liệu 2/2023–12/2026)
- Crypto có xu hướng kéo dài: phá đỉnh/đáy 20 ngày CÙNG chiều xu hướng lớn (BTC so EMA200 ngày) có lợi thế dương.
- Đi ngược xu hướng lớn là lỗ: trend long trong thị trường gấu, short trong thị trường bò đều âm.
- Bắt đáy quá bán (RSI ngày < 20–30) lỗ ở cả 6 biến thể đã thử. Quá bán có thể quá bán thêm.
- Lệnh 4h nhiễu, phí ăn mòn: v1 khung 4h chỉ +15,6%, sụt 34%.
- Thêm coin nhỏ (DOGE, ADA, AVAX, LINK, LTC, TRX, DOT) làm kết quả tệ hơn: 12 coin -13,8% so với 5 coin lớn +45%.

- Bộ lọc thêm (RSI quá bán, vol targeting, EMA50/200) đã 3 lần làm đẹp train nhưng kém ở test: giữ luật đơn giản, chỉ thêm khi thắng cả hai giai đoạn.

## 2. Quản trị vốn (quan trọng hơn điểm vào)
- Rủi ro cố định 1,5% vốn mỗi lệnh, tính từ khoảng cách SL. Đòn bẩy chỉ là hệ quả, tối đa 5x.
- Tỉ lệ thắng chỉ ~40%. Lời nhờ lệnh thắng trung bình to gấp 2–4 lần lệnh thua: không chốt sớm, để trailing làm việc.
- Chuỗi 5–8 lệnh thua liền là bình thường. Sụt 8% thì giảm nửa khối lượng, 15% nghỉ 72h, 25% dừng hẳn.

## 3. Kỷ luật (thay cho "tâm lý")
- Không sửa luật giữa chừng vì vài lệnh thua. Chỉ sửa khi backtest mới tốt hơn ở CẢ giai đoạn train và test.
- Không mở lệnh mới quanh FOMC, CPI.
- Mọi lệnh có SL ngay lúc vào. Không dời SL ra xa.
- Mọi thay đổi ghi vào CHANGELOG.md kèm số liệu.

## 4. Nhật ký nghiên cứu
| Ngày | Thử | Kết quả 4 năm | Quyết định |
|---|---|---|---|
| 8/12/2026 | v1: 4h trend + bắt đỉnh/đáy | +15,6%, DD 34% | Loại |
| 8/12/2026 | v2: breakout ngày theo chế độ BTC | +45,4%, DD 18%; train +26%, test +15% | **Đang chạy** |
| 9/12/2026 | Bắt hồi quá bán khung ngày | -4% đến -11% | Loại |
| 9/12/2026 | Pullback về EMA20 ngày | +4% đến +17%, train gần 0 | Loại |
| 9/12/2026 | v2 + pullback | +26% đến +57%, nhưng train chỉ +3–11% | Loại (không ổn định) |
| 9/12/2026 | v2 với 12 coin | -13,8% (3 vị thế), +19,9% (5 vị thế) | Loại |
| 9/12/2026 | v2 rủi ro 2%/lệnh | +51,4%, DD 20,5% | Chưa dùng: DD sát ngưỡng dừng 25% |
| 9/12/2026 (tối) | Không short khi quá bán: RSI ngày < 25/30/35 hoặc F&G < 15 (gợi ý từ nghiên cứu momentum crypto, [NBER w25882](https://www.nber.org/papers/w25882.pdf)) | RSI<25: train +28,6% (v2 +26,4%), test +15,0% (bằng); RSI<30: train kém hơn; RSI<35: test +4,4%; F&G<15: train bằng, test +16,5% | Không đạt (chỉ khác 1–5 lệnh, chưa thắng ở cả 2 giai đoạn). Theo dõi lại F&G<15 khi có thêm dữ liệu |

| 9/12/2026 (Khánh hỏi) | Long hồi kỹ thuật trong thị trường gấu: RSI ngày vừa <35, nến ngày vượt lại EMA20, mục tiêu EMA50/BB trên, SL 1–2 ATR | Chỉ 12–13 lệnh/4 năm; train +0,6 đến +1,6%, test -1,3 đến -4,6% | Loại: lời ít ở quá khứ, lỗ ở giai đoạn gần |
| 10/12/2026 | Giảm rủi ro khi biến động ngày cao (vol targeting, [arXiv 2602.11708](https://arxiv.org/abs/2602.11708)): risk × min(1, ngưỡng/ATR%), sàn 0,5; ngưỡng 4/5/6% | v2 (dữ liệu mới): full +44,3%, train +26,4%, test +14,1%. Ngưỡng 4%: full +28,4%, DD 15,2%, train +13,7%, test +12,8%; 5%: +22,6% / +17,5% / +4,2%; 6%: +28,5% / +19,9% / +7,1% | Loại: DD giảm ít (≤3 điểm) nhưng lời giảm mạnh, kém v2 ở cả train và test. Lệnh breakout lời lớn nhất rơi đúng vào lúc biến động cao |
| 11/12/2026 | Lọc chế độ chặt hơn: chỉ short khi EMA50 ngày BTC < EMA200 (death cross), long khi ngược lại ([chế độ thị trường](https://www.cryptotimes.io/2026/12/11/bitcoin-price-today-fed-rate-hike-november-cpi-put-btc-in-46k-range/) chỉ là bối cảnh; ý tưởng từ lọc whipsaw kinh điển của trend following) | v2: full +45,6%, DD 18,3%, train +26,4%, test +15,1%, 90 ngày +5,2%. Lọc chéo: full +33,9%, DD 12,7%, train +32,7%, test +0,8%, 90 ngày −2,0%, 85 lệnh | Loại: tốt hơn ở train nhưng gần như mất hết lời ở test. Đường EMA50 phản ứng chậm, cắt mất các lệnh đầu xu hướng mới |
| 14/12/2026 | Time-series momentum: chỉ vào khi lợi suất 30 ngày cùng chiều lệnh ([Liu & Tsyvinski, Risks and Returns of Cryptocurrency](https://www.nber.org/papers/w24877)) | v2: full +45,5%, DD 18,3%, train +26,4%, test +15,0%, 90 ngày +5,3%. TSMOM: full +40,7%, DD 15,3%, train +21,3%, test +15,9%, 90 ngày +6,9%, 97 lệnh | Không đạt (train kém hơn 5 điểm). Test và DD tốt hơn nhẹ → theo dõi lại sau 2 tuần dữ liệu mới, không áp dụng |
## 5. Nhật ký hằng ngày
| Ngày | Double check dữ liệu | Quyết định của bot | Bài học |
|---|---|---|---|
| 9/12/2026 | Giá bot BTC 48.575 (18:17 VN). Nguồn độc lập gần nhất: CoinGecko 48.284 sáng 7/12 ([CoinStats](https://coinstats.app/news/6d1c43904e97d2289ba2a0244a0b698d7414c139f284cfc3fcf370c9587e0c65_Crypto-market-December-7-2026-Bitcoin-at-48300-after-AI-allclear-Fed-week-ahead/)); chưa có báo giá cùng giờ để đối chiếu, không thấy bất thường. Funding các coin hơi âm, F&G 5. | Đứng ngoài: đang khóa lệnh trước Fed (2h sáng 10/12 VN, thị trường kỳ vọng TĂNG 25bp lên 4,00–4,25%, CME ~95%) và CPI tối 10/12. Không coin nào đóng ngày dưới đáy 20 ngày (BTC 48,6k so mốc 43,1k) nên kể cả không khóa cũng không có lệnh. | Vì sao giá đi ngang ~48k: (dữ kiện) ETF BTC rút ròng 6 tuần liên tiếp, tổng ~7,8 tỷ USD, tuần tới 4/12 rút 1,8 tỷ ([StockAnalysis](https://stockanalysis.com/news/bitcoin-etf-outflows-first-week-december-2026)); hồi từ đáy ~40,8k sau tuyên bố chung OpenAI/Anthropic 5/12 rằng lỗ hổng mã hóa chưa phải mối đe dọa trước mắt; >4 tỷ USD vị thế đòn bẩy bị thanh lý 24h tới sáng 5/12. (Suy luận) Thị trường chờ Fed và phiên điều trần Hạ viện về AI và mật mã 10/12; funding âm cho thấy phe short đông, dễ có cú bật ép short nếu tin tốt. Bài học: sợ hãi cực độ + funding âm là lúc short đuổi rủi ro cao, khớp với luật chỉ short khi nến ngày đóng phá đáy. |
| 9/12/2026 (tối) | BTC bật từ ~47,6k lên ~49,6k trong ngày (+4%). | Không long vì luật chỉ long khi BTC trên EMA200 ngày (71,8k). | Khánh hỏi "nó bay mà không long". Đã backtest lại setup long hồi trong thị trường gấu: lỗ ở giai đoạn gần nên KHÔNG thêm. Bài học: nhịp hồi +4–10% trong xu hướng giảm là thường gặp, phần lớn bị bán lại; bỏ lỡ nhịp hồi là cái giá chấp nhận được của hệ thống theo xu hướng. |
| 10/12/2026 | Giá bot BTC 47.918 (19:00 VN), đóng ngày 10/12 là 50.433. [DailyCoin](https://dailycoin.com/bitcoin-pulls-back-48000-fed-rate-hike-2027-outlook-etf-inflows) ghi BTC lùi về ~48k sau Fed, [FinScans](https://finscans.com/news/2026/12/10/bitcoin-slips-below-50k-as-fed-signals-two-more-rate-hikes) ghi BTC thủng 50k: khớp, lệch <1%. Không có lệnh mới để soát. | Đứng ngoài: khóa tin FOMC/CPI đến 4h sáng 11/12 VN; không coin nào đóng ngày dưới đáy 20 ngày (BTC 50,4k so mốc 43,1k). Đứng ngoài đúng: không có tín hiệu bị bỏ lỡ. | Vì sao giá chạy: (dữ kiện) Fed tăng 25bp lên 4,00–4,25%, dot plot 2027 báo thêm 2 lần tăng ([Forexcrunch](https://www.forexcrunch.com/blog/2026/12/10/fed-raises-rates-25-bps-to-4-4-25-hawkish-2027-dot-plot-knocks-bitcoin-off-50000/), [Tradingpedia](https://www.tradingpedia.com/2026/12/10/bitcoin-holds-50k-as-fed-delivers-expected-25-bp-hike/)); BTC giữ 50k lúc công bố rồi lùi về ~48k. (Suy luận) Tăng lãi suất đã được định giá (~95%), phần làm giá giảm là tín hiệu thắt chặt tiếp năm 2027; CPI tối nay là biến tiếp theo. Bài học: lệnh lời to nhất của v2 đến trong giai đoạn biến động cao, nên không cắt rủi ro theo biến động. |
| 11/12/2026 | Giá bot BTC 46.947, ETH 1.459 (19:00 VN). [CryptoTimes](https://www.cryptotimes.io/2026/12/11/bitcoin-price-today-fed-rate-hike-november-cpi-put-btc-in-46k-range/) ghi BTC vùng 46k, [crypto.news](https://crypto.news/bitcoin-price-prediction-cpi-etf-outflows-42k/) ghi BTC dưới 47k: khớp, lệch <1%. Không có lệnh mới. | Đứng ngoài: hết khóa tin từ 4h sáng 11/12, đóng ngày 11/12 không coin nào phá đáy 20 ngày (BTC 46,9k so 43,1k; SOL 57,99 so 56,63 sát nhất). Đứng ngoài đúng luật. | Vì sao giá giảm: (dữ kiện) CPI tháng 11 ra lẫn lộn, BTC rơi dưới 48k rồi 47k ([KuCoin](https://www.kucoin.com/news/flash/bitcoin-drops-below-48k-after-mixed-november-cpi-report), [crypto.news](https://crypto.news/bitcoin-price-prediction-cpi-etf-outflows-42k/)); ETF quay lại rút ròng; Fed vừa báo thêm 2 lần tăng 2027. (Suy luận) Không có lực mua mới sau Fed, giá trôi về gần đáy 20 ngày; nếu đóng ngày dưới mốc, bot sẽ short. Bài học: lọc chậm (EMA50 cắt EMA200) làm đẹp quá khứ nhưng hỏng giai đoạn gần, lần thứ 3 một bộ lọc thêm thắng ở train mà thua ở test → ưu tiên giữ luật đơn giản. |
| 12–13/12/2026 | Phiên tự học 12/12 và 13/12 không chạy (phiên làm việc của Claude bị gián đoạn); bot trên GitHub vẫn chạy đủ, mỗi giờ đều có bản ghi. | Đứng ngoài cả 2 ngày: BTC đóng 46.963 / 47.625, mốc short 43.079; SOL gần nhất (57,33 / 57,11 so 56,63). | Không có lệnh để chấm. |
| 14/12/2026 | Giá bot BTC 46.889 (19:00 VN); [CryptoTicker](https://cryptoticker.io/en/crypto-market-december-14-2026/) ghi ~47.300 cùng ngày: lệch 0,9%, chấp nhận (khác giờ lấy giá). Mốc đáy 20 ngày 43.079 là giá đóng ngày 5/12, khớp dữ liệu nến. | Đứng ngoài: đóng ngày 14/12 BTC 47.601, ETH 1.470, SOL 57,47 (mốc 56,63), chưa coin nào phá. Đứng ngoài đúng. | Giá đi ngang 46,7–48,7k 4 ngày sau Fed/CPI, khối lượng giảm dần (nến ngày 14/12 ~9k BTC so ~130k ngày 5/12). (Suy luận) Thị trường tích lũy, chờ phá biên; breakout ngày phù hợp hơn đoán hướng. Bài học: bộ lọc thêm lần thứ 4 kém ở train → giữ v2. |

### 15/12 — Thử "chốt 50% ở +1R" (Khánh hỏi winrate >50%)
| Bản | Winrate | Train PF / P&L | Test PF / P&L | Full | DD |
|---|---|---|---|---|---|
| v4 | 32% | 0,99 / −11 USD | 1,40 / +144 USD | +22,7% | 23,5% |
| v4 + TP1 1R | 50% | 0,95 / −42 USD | 1,30 / +106 USD | +12,9% | 15,7% |
Kết luận: winrate lên 50% nhưng lợi nhuận và PF giảm ở cả train lẫn test → KHÔNG ĐẠT, không đưa vào shadow. Ghi nhận: v4 train PF 0,99 (hòa vốn trước 6/2025), lời chủ yếu ở test.

### 15/12 — So khung thời gian + tách long/short (Khánh hỏi), research/timeframes.py (mô phỏng đơn giản, 5 coin, 12/2022–12/2026)
| Khung | Lệnh | PF | Lời | DD | Long khi tăng (R) | Short khi giảm (R) | Train / Test |
|---|---|---|---|---|---|---|---|
| 1h | 1768 | 0,98 | −72% | 85% | +44,6 | −64,8 | −72,5% / +0,3% |
| 4h | 487 | 1,31 | +124% | 48% | +76,1 | +7,3 | +1,8% / +119,9% |
| 8h | 263 | 1,51 | +124% | 32% | +78,1 | −7,7 | +50,8% / +48,5% |
| 12h | 195 | 1,38 | +53% | 30% | +38,2 | +0,3 | +17,8% / +29,8% |
| 1D | 109 | 1,37 | +28% | 22% | +41,6 | −18,1 | +9,8% / +16,8% |
| 3D | 41 | 1,28 | +6,5% | 11% | +9,1 | −2,5 | +6,6% / +4,8% |
Chỉ long (bỏ short): 4h +151%/DD 36% · **8h +161%/DD 19%/PF 1,89 (train +116%, test +21%)** · 12h +38% · 1D +82%/DD 10%/PF 2,51.
Kết luận: lời đến từ long trong xu hướng tăng; short trong xu hướng giảm hòa hoặc lỗ ở mọi khung (cú hồi giảm mạnh quét SL). Khung 1h lỗ nặng (nhiễu + phí). Cảnh báo: mô phỏng đơn giản và chọn sau khi xem dữ liệu → phải chạy shadow trước khi áp dụng.

### 15/12 — Tăng rủi ro (Khánh: tối ưu lợi nhuận)
- v4 ×2 rủi ro (3%/2%, phanh 15/25/40%): +24,1%, DD 45,1% (v4 gốc +22,7%, DD 23,5%) → KHÔNG tăng v4, short ăn mòn.
- 8h chỉ long: 1,5% +161%/DD 19% · 3% +409%/DD 35% · 6% +1001%/DD 60% · 15% DD 94%. Kelly ~15,6% (W 33%, b 3,84) → chọn 3% (~1/5 Kelly). Shadow E đổi lên 3%.

## Nhật ký 15/12/2026 (19:53 VN)
- Vận hành: runner chạy (commit state 12:51 UTC), shadow cập nhật 12:00 UTC, notify khớp (3/3), Pages deploy OK. Đã khởi động lại runner 4 lần trong ngày để nạp code mới (shadow, notify, khung 8h); không mất lệnh.
- Double check giá: BTC 45.791 / ETH 1.402 (Binance spot qua bot, 12:51 UTC). Lao Động 15/12 ghi BTC trượt giá, sàn ít biến động hơn kỳ vọng (https://news.laodong.vn/tien-te-dau-tu/gia-bitcoin-hom-nay-1512-truot-gia-thi-truong-kem-kich-tinh-so-voi-ky-vong-1625860.ldo) → khớp hướng (1 nguồn độc lập có ngày, chưa đủ 2).
- Vì sao giá: sáng VN BTC rơi về ~44.1k theo Nasdaq −1,2% phiên Mỹ (dữ kiện, bản tin sáng); chiều hồi về 45,8k (dữ kiện). Suy luận: chưa có lực bán mới, vẫn dưới EMA200 ngày (70.140) → chế độ gấu giữ nguyên.
- Lệnh: 3 short mở (SOL/BTC/ETH), chưa lệnh nào đóng → chưa chấm điểm. Lời tạm −5,2 USD.
- Học hôm nay (đã đo): (1) short ở mọi khung hòa/lỗ, lời nằm ở long trong uptrend; (2) khung 8h tốt nhất, 1h lỗ nặng; (3) v4 ×2 rủi ro không đạt; (4) TP1 1R winrate 50% nhưng lời giảm. Ghi chi tiết ở các mục 15/12 phía trên.
- Đổi: thêm shadow D (v2), E (8h chỉ long, rủi ro 3%, chờ BTC > EMA200); thông báo ntfy có khối lượng % vốn, winrate lịch sử, hòa vốn, dời SL.
