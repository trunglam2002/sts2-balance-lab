# Trade-off Framework

> Bản tái dựng từ báo cáo Deep Research đã lưu; không phải bản sao file con gốc. Snapshot v0.111.1, build 26655341, Vanilla Solo. Không có playtest.

Framework cuối cùng dùng mô hình **Power–Cost–Risk**, thay vì chỉ so damage/E. Power gồm frontload, sustained damage, burst, defense, AoE, draw, Energy, sustain và consistency. Cost gồm Energy, HP, resource, card slot, setup turn. Risk gồm bad draw, counterplay, dead-card, overcommit và mất tài sản.

Đối với mỗi archetype custom, mình đề xuất chấm 0–5 trên 10 trục sức mạnh và 5 trục “tax”, rồi tính ba biến:

**Breadth** = số power axis đạt ≥4.  
**Tax** = mức setup/resource/HP/deckbuilding/counterplay trung bình.  
**SelfCover** = số điểm yếu archetype có thể tự xóa bằng card/relic trong chính pool mà không phải đổi engine.

Một archetype đáng báo động khi **Breadth cao + Tax thấp + SelfCover cao** cùng lúc. Đây chính xác là cách phát hiện trường hợp một nhân vật có nhiều công cụ tốt không phải vì từng card riêng lẻ quá mạnh, mà vì mọi điểm yếu đều có giải pháp nội bộ rẻ.

Synergy lành mạnh làm cost **đáng trả hơn**, không làm cost biến mất. Rupture thưởng HP loss nhưng HP vẫn mất. Feel No Pain thưởng Exhaust nhưng card vẫn bị loại. Mirage thưởng việc tích Poison nhưng cần Poison trước. Sacrifice trả Block cực lớn nhưng mất Osty. Ngược lại, nếu custom resource generator vừa phòng thủ tốt, resource được giữ lại còn tăng damage, spender hoàn resource, rồi draw/Energy cũng scale theo resource đó, thì vòng lặp đã xóa gần hết trade-off.
