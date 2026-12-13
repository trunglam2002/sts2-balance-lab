# Phương pháp benchmark Ironclad

Pilot khóa vào Ironclad Vanilla Solo v0.111.1. Mục tiêu là so sánh những gì một deck hoàn chỉnh làm được theo từng chuỗi draw và play cụ thể. Dữ liệu gốc lấy từ snapshot local, các giả thuyết thiết kế lấy từ nghiên cứu Phase 4 và các chương archetype, tài nguyên, scaling và trade-off. [Benchmark gaps](../../../BENCHMARK_GAPS.md) · [Knowledge Base](../../../KNOWLEDGE_INDEX.md) · [Research](../../../research/README.md)

## Các hướng build

| Archetype | Early | Mid | Late | Giá phải trả |
| --- | --- | --- | --- | --- |
| Strength | Inflame và Twin Strike | Thêm bản Twin Strike thứ hai, Uppercut và draw | Một Demon Form nâng cấp tạo trục scaling dài | Energy và lượt bỏ vào Power, đổi lấy damage tăng theo số hit |
| Exhaust | Feel No Pain, Second Wind, Ashen Strike | Burning Pact thêm quyền chọn và draw | Ashen Strike thứ hai, thêm Weak từ Uppercut | Mất card thực khỏi vòng rút, phải cân nhắc Exhaust trước hay giữ Block/draw |
| HP Loss | Rupture, Bloodletting, Hemokinesis và Spite | Nâng cấp engine, có Breakthrough và Blood Wall | Thêm Hemokinesis, tăng access vào Weak | Trả HP để tăng Energy và Strength. Hồi từ Burning Blood phụ thuộc vào thắng |
| Block Scaling | Blood Wall hoặc Taunt vào Body Slam | Body Slam giá 0 và thêm Block/draw | Barricade + hai Body Slam nâng cấp, mẫu high-roll | Block phục vụ cả phòng thủ và damage. Hit lớn tiêu phần Block định mang sang lượt sau |

Deck vẫn giữ Bash. Các hướng chồng lấn khi cần card hỗ trợ độc lập, chẳng hạn Blood Wall ở Block Scaling. Early, Mid và Late tương ứng mẫu cuối Act 1, Act 2 và Act 3 theo giả định của designer. Mỗi bước tăng đầu tư ghi card thêm, card loại, số bản upgrade và rarity trong deck JSON. Mỗi deck chỉ dùng Burning Blood và 3 Energy cơ bản. Hai deck có đúng một Rare mỗi deck. Late Strength coi một Demon Form là điều kiện draft. Late Block được gắn high-roll vì cần Barricade và hai Body Slam có nâng cấp đồng thời. Tần suất offer, thời điểm upgrade, relic, route và xác suất đạt từng cấu hình đều UNKNOWN.

## Khi đọc một replay

1. Chọn deck và một trong năm scenario giả định. Tất cả dùng 80/80 HP, để so chi phí HP trên cùng xuất phát điểm. Heavy-hit và Multi-hit có cùng tổng raw intent từng lượt, phân bố hit khác nhau. Three-target dùng ba mục tiêu giả lập A/B/C.
2. Mỗi deck có ba draw đầu trận. Favorable ưu tiên tiếp cận package, Ordinary trộn starter và card hỗ trợ hoặc core, Unfavorable mở với bốn Defend và một Strike. Đuôi deck và các reshuffle được chốt trong fixture. Các draw được biên soạn với seed riêng nên chênh lệch còn phụ thuộc đuôi draw, reshuffle và hành động sau đó.
3. LLM biên soạn thứ tự chơi theo từng lượt và đọc trạng thái trung gian khi soạn. Verifier nhận action cụ thể và chỉ thực thi. Alias compiler gắn instance theo vị trí trong hand, cắt prefix ở horizon hoặc sau khi combat kết thúc, và xuất các hoán vị discard để kiểm chứng lại độc lập. Không có agent tự chơi, search line tối ưu hoặc quyết định ngầm trong verifier.
4. Mẫu chính tái sử dụng kế hoạch đã chốt ở các profile cho tới khi kết thúc. Điều này giữ cùng chiến lược theo draw để cô lập tác động của schedule. Có thêm hai đối chứng viết riêng cho Heavy-hit và Frontload. Một plan thường ưu tiên A cho đánh đơn và có thể dùng AoE đánh thêm B/C.
5. So theo cùng stage, scenario, draw và strategy trước khi diễn giải. Đọc damage, Effective Block và HP mất cùng hàng. Horizon là điểm dừng đo. Nếu combat thắng trước mốc, đọc kill turn và damage trước khi kết thúc từ các lượt đã quan sát.

Có ba draw minh họa cho từng deck và scenario. Mỗi draw và chiến lược là một quan sát có điều kiện, kể cả draw mang tên Ordinary. Card density, số Rare, upgrade, route và tài nguyên thu được có thể khác giữa deck. Các replay này hỗ trợ đối chiếu chi phí và payoff đã xảy ra. Kỳ vọng, phân phối draw, thứ hạng archetype toàn game và độ phổ biến trong run thực đều UNKNOWN.

## Chạy lại

Từ thư mục STS2-Balance-Lab.

```powershell
python -B -m unittest discover -s tests -v
python -B scripts/ironclad_library.py
python -B scripts/ironclad_library.py --verify benchmarks/vanilla/ironclad/replays/strength-mid-scaling-ordinary-package-balanced.json
```

Lệnh build xuất lại deck, scenario, replay, kết quả và dashboard từ plan. Lệnh verify dùng hoán vị và action đã xuất, độc lập với seed của plan.

