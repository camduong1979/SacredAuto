# Sacred Auto — Simple Console (`sacred_simple.py`)

Công cụ hỗ trợ chơi **Sacred Gold / Sacred Reborn** (`Sacred_reborn.exe`) gọn nhẹ chạy trên Console, tập trung vào **tự động bơm máu theo RAM**, **bộ phím tối ưu thả diều cho tay trái**, **bảo vệ focus cửa sổ game**, và **Farm Quest Macro**.

---

## Tính năng chính

1. **Tự động bơm máu (`AutoPotionClass.py` + `PotionPump.py`)**
   * Đọc % HP trực tiếp từ bộ nhớ game mỗi `50ms` và kiểm tra bơm máu mỗi `20ms` trên luồng riêng (không bị nghẽn khi đang chạy combo).
   * Mặc định tự nhấn `space` khi HP `< 30%` (cooldown `0.8s`).
2. **Hotkey tối ưu tay trái & Chặn phím gốc có chọn lọc (`HotKeySetClass.py`)**
   * `s`: Giữ chuột trái để di chuyển / đánh thường; nhả `s` để thả chuột. Nếu đang giữ `s` mà bấm nhanh `1–4` ra skill, chuột trái sẽ tự động giữ lại sau khi combo xong giúp thả diều mượt mà.
   * `d`: Giữ chuột phải; nhả `d` để thả chuột.
   * `1` – `4`: Chọn nhanh skill ở các ô `7`, `8`, `9`, `0` -> click chuột phải -> tự trả về ô `6`.
   * **Chặn phím gốc có chọn lọc (`suppress: true`):** Chỉ chặn phím gốc của đúng các phím được bật `suppress` (`s`, `d`, `1–4`) khi cửa sổ `Sacred_reborn.exe` đang focus và Bot đang BẬT — không làm đổi vũ khí `1–4` nhầm trong game, đồng thời giữ nguyên `Tab` (map), `w` (bình), `5`, `6–0` và các tổ hợp `Alt` / `Win` (`Alt+Tab`, `Win+D`).
3. **Focus Guard an toàn**
   * Khi Alt-Tab ra ngoài `Sacred_reborn.exe`, hotkey ngừng chặn phím và tự động nhả toàn bộ phím/chuột đang giữ (`release_all_inputs()`).
4. **Farm Quest Macro**
   * Bấm `.` để bật/tắt chế độ Farm Quest (tự động tắt Auto chính để tránh xung đột).
   * Bấm `/` khi cửa sổ game đang focus để thực thi chuỗi `Ctrl + X -> Click trái -> Enter`.
5. **Thông báo giọng nói (`VoiceAssistant.py`)**
   * Phát thông báo giọng nói khi kết nối thành công game (`"Hệ thống đã sẵn sàng. Chiến thôi đại ca!"`), khi bật/tắt Auto, bật/tắt Quest và khi bơm máu (cache âm thanh lưu tại `google_voice_cache/`).

---

## Cấu trúc thư mục chính

```text
SacredAuto/
├── sacred_simple.py            # File chạy chính (Console)
├── AutoPotionClass.py          # Đọc pointer HP từ RAM game
├── SacredUtils.py              # Helper đọc chuỗi pointer đa tầng
├── PotionPump.py               # Logic cooldown & nhấn phím bơm máu
├── HotKeySetClass.py           # Engine combo + hook chặn phím có chọn lọc
├── VoiceAssistant.py           # Phát thông báo giọng nói (gTTS + pygame)
├── sacred_config.example.json  # Mẫu cấu hình chuẩn cho bản simple
├── sacred_config.json          # Cấu hình thực tế đang chạy (gitignored)
├── requirements.txt            # Danh sách thư viện Python
└── archive/                    # Bản sao lưu & mã nguồn các bản bot cũ
```

---

## Cài đặt & Khởi chạy

1. **Tạo file cấu hình** (nếu chưa có `sacred_config.json`):
   ```powershell
   Copy-Item sacred_config.example.json sacred_config.json
   ```
2. **Cài thư viện** (tối thiểu cho bản simple: `pymem`, `keyboard`, `pydirectinput`, `gTTS`, `pygame`):
   ```powershell
   pip install pymem keyboard pydirectinput gTTS pygame
   ```
3. **Chạy với quyền Administrator** (bắt buộc để đọc RAM `Sacred_reborn.exe` và hook phím DirectInput):
   ```powershell
   .\venv\Scripts\python.exe sacred_simple.py
   ```

---

## Phím điều khiển mặc định

| Phím | Chức năng | Ghi chú |
| :--- | :--- | :--- |
| `,` | Bật / Tắt Auto chính (Bơm máu + Hotkey) | Mặc định khi mới mở đang ở trạng thái NGHỈ |
| `s` | Giữ chuột trái (di chuyển / đánh) | Chặn phím `s` gốc khi game focus |
| `d` | Giữ chuột phải | Chặn phím `d` gốc khi game focus |
| `1` – `4` | Cast skill ô `7`–`0` rồi trả về ô `6` | Chặn đổi vũ khí `1–4` gốc khi game focus |
| `.` | Bật / Tắt chế độ Farm Quest | Tự tạm dừng Auto chính khi bật |
| `/` | Chạy macro Quest (`Ctrl+X -> Click -> Enter`) | Chỉ chạy khi Quest đang bật & game focus |
| `Ctrl + C` | Thoát chương trình an toàn | Nhấn tại cửa sổ Console (đóng game không làm tắt bot) |

---

## Khôi phục & Xử lý sự cố

* **Tắt nhanh cơ chế mới bằng config:** Trong `sacred_config.json`, đặt `"use_selective_suppress": false` để quay về chế độ đọc phím không chặn, hoặc `"focus_guard": false` để tắt kiểm tra focus cửa sổ.
* **Khôi phục về bản trước khi nâng cấp `s`/`d`/`1–4`:**
  ```powershell
  .\archive\backup_before_s_d_14\restore.ps1
  ```
