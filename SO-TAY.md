# Sổ tay giao dịch của bot

## 1. Bot tin vào gì (đã kiểm chứng trên dữ liệu 2/2023–12/2026)
- Crypto có xu hướng kéo dài: phá đỉnh/đáy 20 ngày CÙNG chiều xu hướng lớn (BTC so EMA200 ngày) có lợi thế dương.
- Đi ngược xu hướng lớn là lỗ: trend long trong thị trường gấu, short trong thị trường bò đều âm.
- Bắt đáy quá bán (RSI ngày < 20–30) lỗ ở cả 6 biến thể đã thử. Quá bán có thể quá bán thêm.
- Lệnh 4h nhiễu, phí ăn mòn: v1 khung 4h chỉ +15,6%, sụt 34%.
- Thêm coin nhỏ (DOGE, ADA, AVAX, LINK, LTC, TRX, DOT) làm kết quả tệ hơn: 12 coin -13,8% so với 5 coin lớn +45%.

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

## 5. Nhật ký hằng ngày
| Ngày | Double check dữ liệu | Quyết định của bot | Bài học |
|---|---|---|---|
