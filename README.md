# Text to MP3 & IPA Studio

Ứng dụng web chạy cục bộ (local) giúp chuyển đổi câu hoặc đoạn văn tiếng Anh thành **2 cặp hoàn chỉnh song song**:
- **Anh-Mỹ (`en-US`)**: Phiên âm IPA chuẩn Mỹ + file MP3 giọng đọc Neural bản xứ.
- **Anh-Anh (`en-GB`)**: Phiên âm IPA chuẩn Anh + file MP3 giọng đọc Neural bản xứ.

## Tính năng chính
- Tạo đồng thời cả 2 cặp **IPA + MP3** (US & UK) bằng `asyncio.gather()`.
- Chọn riêng nhiều giọng nam/nữ cho cả **Anh-Mỹ** và **Anh-Anh** (Microsoft Neural Voices qua `edge-tts`, miễn phí, không cần API key).
- Nút **🔊 Nghe thử** bên cạnh mỗi dropdown giọng đọc (tự cache cục bộ trong `outputs/previews/` để phát lại tức thì).
- Tùy chỉnh tốc độ đọc (`0.5x`, `0.75x`, `1.0x`, `1.25x`, `1.5x`).
- Hiển thị kết quả dạng **2 hàng ngang** rộng rãi, kèm nút **Copy** từng IPA, **Copy cả 2 IPA**, trình phát âm thanh tích hợp và nút **Tải MP3**.
- Phiên âm IPA tra cứu **offline** từ bộ từ điển mở `open-dict-data/ipa-dict` (`en_US.txt`: ~125,927 từ, `en_UK.txt`: ~65,119 từ) kèm fallback `eng-to-ipa`.

---

## Cách sử dụng cho lần sau (trên máy hiện tại)

### Cách 1: Nhanh nhất (Windows)
1. Nhấp đúp vào file `start.bat` trong thư mục dự án.
2. Trình duyệt sẽ tự động mở tại `http://127.0.0.1:8000`.
3. Khi dùng xong, chỉ cần đóng cửa sổ dòng lệnh (hoặc nhấn `Ctrl + C`).

### Cách 2: Chạy bằng lệnh terminal
```powershell
.\.venv\Scripts\activate
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```
Sau đó mở trình duyệt tại `http://127.0.0.1:8000`.

### Mẹo thao tác nhanh trên giao diện
- Nhấn **Dán câu mẫu** để thử nhanh với câu có sẵn.
- Nhấn `Ctrl + Enter` trong ô nhập liệu để tạo ngay 2 cặp US & UK.
- Nhấn **🔊 Nghe thử** để nghe trước giọng đọc ở tốc độ đang chọn.
- Nhấn **Copy cả 2 IPA** để sao chép đồng thời câu gốc kèm cả `US: /.../` và `UK: /.../`.

---

## Hướng dẫn cài đặt trên máy khác

### Yêu cầu
- **Python 3.10+** (đã kiểm thử tốt trên Python 3.14).
- Kết nối internet (dùng để cài package, tải từ điển IPA lần đầu và gọi giọng đọc `edge-tts`).

### Các bước cài đặt

#### 1. Lấy mã nguồn
Clone bằng Git (hoặc copy toàn bộ thư mục dự án, không cần copy `.venv/` và `outputs/`):
```powershell
git clone <url-repo-cua-ban>
cd "text to mp3"
```

#### 2. Tạo môi trường ảo (virtual environment)
```powershell
python -m venv .venv
```

#### 3. Cài đặt thư viện
**Windows (PowerShell):**
```powershell
.\.venv\Scripts\pip install -r requirements.txt
```

**macOS / Linux:**
```bash
./.venv/bin/pip install -r requirements.txt
```

#### 4. Tải từ điển IPA cục bộ (chỉ cần chạy 1 lần)
**Windows:**
```powershell
.\.venv\Scripts\python scripts/download_ipa_dicts.py
```

**macOS / Linux:**
```bash
./.venv/bin/python scripts/download_ipa_dicts.py
```
> Nếu muốn tải lại/cập nhật từ điển mới nhất, thêm cờ `--force`.

#### 5. Chạy ứng dụng
- **Windows:** nhấp đúp `start.bat` (hoặc chạy lệnh bên dưới).
- **macOS / Linux / Windows (manual):**
  ```bash
  ./.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8000
  ```
Mở trình duyệt tại `http://127.0.0.1:8000`.

---

## Cấu trúc thư mục
```text
text to mp3/
├── app.py                      # FastAPI server (/, /api/voices, /api/preview, /api/generate, /api/audio/{filename})
├── requirements.txt            # Danh sách thư viện Python
├── start.bat                   # File khởi chạy nhanh trên Windows
├── README.md                   # Hướng dẫn sử dụng & cài đặt
├── WALKTHROUGH.md              # Nhật ký quá trình phát triển & kiểm thử
├── scripts/
│   └── download_ipa_dicts.py   # Script tải từ điển IPA en_US & en_UK
├── services/
│   ├── __init__.py
│   ├── ipa_service.py          # Xử lý chuyển đổi text → IPA (offline)
│   └── tts_service.py          # Xử lý Edge TTS, tốc độ đọc & cache preview
├── static/
│   ├── index.html              # Giao diện web
│   ├── style.css               # Giao diện CSS (responsive, bố cục 2 hàng)
│   └── app.js                  # Logic frontend, gọi API, phát preview & copy
├── data/                       # (tự tạo, gitignored) Chứa en_US.txt & en_UK.txt
└── outputs/                    # (tự tạo, gitignored) Chứa file MP3 & outputs/previews/
```

## Xử lý sự cố thường gặp
- **Lỗi không tạo được âm thanh (`502`):** Kiểm tra kết nối internet (Edge TTS cần gọi máy chủ giọng đọc của Microsoft).
- **Cổng `8000` đang bị chiếm:** Đổi sang cổng khác, ví dụ `--port 8001` rồi mở `http://127.0.0.1:8001`.
- **Thiếu từ điển IPA hoặc hiển thị giữ nguyên từ gốc:** Chạy lại `.\.venv\Scripts\python scripts/download_ipa_dicts.py --force`.
- **Lệnh `python` không nhận trên máy mới:** Cài lại Python từ python.org và nhớ tích chọn **Add Python to PATH**.
