# Quickstart

1. Mở thư mục release trong Codex, với .agents/skills/ nằm ngay dưới root. Bắt đầu một session mới.
2. Đặt HTML, JSON, source hoặc DLL của bản mod vào data/custom/my-character/v1/. Ghi game build, phạm vi và file đầu vào.
3. Copy một prompt dưới đây. Đổi đường dẫn theo dữ liệu của bạn.
4. Mở dashboard hoặc report.html trong thư mục run được trả về.

## Quick Review

```text
Dùng $balance-character ở chế độ Quick Review. Đọc data/custom/my-character/v1/. Phân tích cardpool, relic, archetype và combo. Dùng vanilla anchor phù hợp nếu cùng build. Ghi các kết luận và khoảng trống bằng chứng vào reports/my-character-quick/.
```

## Full Benchmark

```text
Dùng $balance-character ở chế độ Full Benchmark cho data/custom/my-character/v1/. Đánh giá toàn diện và so với Vanilla Solo v0.111.1, Steam build 26655341 nếu bản mod tương thích. Tự tạo và kiểm thử adapter khi cần, chạy reference decks, phân tích trade-off và counterfactual, rồi xuất báo cáo vào reports/my-character-full/.
```

## Balance Patch

```text
Dùng $balance-character ở chế độ Balance Patch. Dùng baseline report.json và plan trong reports/my-character-full/. Thử riêng từng buff/nerf bạn đề xuất với cùng deck, scenario, profile và seed. Báo before/after, ưu tiên bản vá và điều kiện playtest trong reports/my-character-patch/.
```

Nếu giao diện chưa gợi ý skill, mở .agents/skills/balance-character/SKILL.md trong prompt và yêu cầu Codex thực hiện quy trình. Để xem nhanh cardpool tương thích từ terminal, chạy lệnh dưới đây với đường dẫn input thực tế.

```text
python -B scripts/balance.py inspect data/custom/my-character/v1/cards.html --game-version v0.111.1 --scope vanilla_solo --references --out reports/my-character-inspect
```

Xem [README.md](README.md) để đọc kết quả và cập nhật database.
