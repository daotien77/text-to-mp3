# Walkthrough: Quá trình phát triển Text to MP3 & IPA Studio

Tài liệu này lưu lại toàn bộ quá trình xây dựng, các lỗi đã xử lý và kết quả kiểm thử của dự án **Text to MP3 & IPA Studio**.

---

## Phiên bản v1.0 – Khởi tạo ứng dụng cơ bản
**Mục tiêu:** Nhập câu/đoạn văn tiếng Anh → xuất file `.mp3` giọng đọc bản xứ (mặc định Anh-Mỹ `en-US`, có toggle sang Anh-Anh `en-GB`) + phiên âm IPA, hỗ trợ chỉnh tốc độ và chọn nhiều giọng nam/nữ.

### Các thành phần đã xây dựng
- `requirements.txt`: `fastapi`, `uvicorn[standard]`, `edge-tts`, `eng-to-ipa`, `httpx`, `pydantic`.
- `scripts/download_ipa_dicts.py`: Tải bộ từ điển IPA mã nguồn mở từ `open-dict-data/ipa-dict`:
  - `data/en_US.txt`: **125,927** mục từ (Anh-Mỹ).
  - `data/en_UK.txt`: **65,119** mục từ (Anh-Anh).
- `services/ipa_service.py`: Tra cứu IPA offline, giữ ngắt dòng, dùng dạng yếu (`a` → `ə`, `an` → `ən`, `the` → `ðə`), chuẩn hóa `ɹ`/`ɫ` → `r`/`l`, fallback `eng-to-ipa`.
- `services/tts_service.py`: Tích hợp `edge-tts` với 6 giọng Anh-Mỹ (`Ava`, `Andrew`, `Jenny`, `Guy`, `Aria`, `Brian`) và 3 giọng Anh-Anh (`Sonia`, `Ryan`, `Libby`), tự dọn dẹp giữ tối đa 50 file MP3 gần nhất.
- `app.py`: FastAPI server với `/`, `/api/voices`, `/api/generate`, `/api/audio/{filename}` (hỗ trợ `?download=1`).
- `static/index.html`, `static/style.css`, `static/app.js`: Giao diện web hiện đại + nút *Dán câu mẫu*, *Copy IPA*, bộ đếm từ/ký tự, trình phát `<audio>` và tải MP3.
- `start.bat`: File chạy nhanh trên Windows.

### Lỗi đã phát hiện & khắc phục
- Trong `data/en_UK.txt`, dòng `the	/ðə, ði/` có dấu phẩy nằm **bên trong** cặp dấu gạch chéo khiến output bị thừa `/` (`/ðə`).
- Đã cập nhật `_clean_ipa_entry()` và `_normalize_ipa()` trong `services/ipa_service.py` để loại bỏ dấu `/` dư thừa, chuẩn hóa ký hiệu `r`/`l`, và lược bỏ dấu nhấn `ˈ`/`ˌ` ở các từ đơn âm tiết (giữ nguyên dấu nhấn ở từ đa âm tiết).

### Kết quả kiểm thử v1.0
Câu mẫu: `A brief threat made the squad spread out along the street.`
- **US (`en-US`)**: `/ə brif θrɛt meɪd ðə skwɑd sprɛd aʊt əˈlɔŋ ðə strit/` (`missing_words: []`)
- **UK (`en-GB`)**: `/ə briːf θrɛt meɪd ðə skwɒd sprɛd aʊt ɐlˈɒŋ ðə striːt/` (`missing_words: []`)
- `GET /`, `/static/style.css`, `/static/app.js`, `/api/voices`, `/api/generate`, `/api/audio/{filename}?download=1`: tất cả `200 OK`, MP3 hợp lệ (`audio/mpeg`).

---

## Phiên bản v2.0 – Xuất đồng thời 2 cặp Anh-Mỹ & Anh-Anh
**Mục tiêu:** Mỗi lần tạo giọng đọc sẽ sinh **cùng lúc 2 cặp hoàn chỉnh**:
- Cặp **Anh-Mỹ (`en-US`)**: IPA US + MP3 US (`-us-`).
- Cặp **Anh-Anh (`en-GB`)**: IPA UK + MP3 UK (`-uk-`).

### Thay đổi chính
- `services/tts_service.py`: Thêm hậu tố `-us-` / `-uk-` vào tên file MP3 để dễ phân biệt khi tải về.
- `app.py`: Cập nhật `POST /api/generate` nhận `voice_us`, `voice_gb`, `speed` và gọi song song `synthesize_mp3()` bằng `asyncio.gather()`.
- `static/index.html`, `static/style.css`, `static/app.js`: Thay toggle accent đơn bằng 2 dropdown chọn giọng US & UK, hiển thị cả 2 cặp IPA + MP3 và thêm nút **Copy cả 2 IPA**.

### Kết quả kiểm thử v2.0
- `POST /api/generate` trả về cả `pairs["en-US"]` (`21,024 bytes`) và `pairs["en-GB"]` (`24,336 bytes`).
- Cả 2 URL tải MP3 trả về `200 OK` (`audio/mpeg`).

---

## Phiên bản v2.1 – Nút nghe thử giọng đọc & Bố cục 2 hàng
**Mục tiêu:**
- Thêm nút **🔊 Nghe thử** ngay cạnh mỗi dropdown chọn giọng Anh-Mỹ / Anh-Anh.
- Đổi phần kết quả từ **2 cột** sang **2 hàng ngang** rộng rãi, dễ đọc câu dài và IPA.

### Thay đổi chính
- `services/tts_service.py`: Thêm `synthesize_preview_mp3()` lưu cache tại `outputs/previews/preview-{voice}-{rate}.mp3`.
- `app.py`: Thêm endpoint `GET /api/preview?voice=...&speed=...`.
- `static/index.html`, `static/style.css`, `static/app.js`:
  - Thêm nút **🔊 Nghe thử** cho US & UK (chuyển sang **⏹ Dừng** khi đang phát, tự dừng khi phát xong hoặc đổi giọng).
  - Đổi `.pairs-grid` sang `grid-template-columns: 1fr` (2 hàng ngang: Anh-Mỹ trên, Anh-Anh dưới).
  - Đặt `<audio>` và nút `Tải MP3` trên cùng một hàng (`audio-row`) trong mỗi card.

### Kết quả kiểm thử v2.1
| Endpoint | Kết quả |
|---|---|
| `GET /api/preview?voice=en-US-AvaNeural&speed=1.0` (lần đầu) | `200 OK`, `25,488 bytes`, `1476 ms` |
| `GET /api/preview?voice=en-US-AvaNeural&speed=1.0` (cache) | `200 OK`, `25,488 bytes`, **`21 ms`** |
| `GET /api/preview?voice=en-GB-SoniaNeural&speed=1.0` | `200 OK`, `29,808 bytes` |
| `POST /api/generate` | `200 OK` (`['en-US', 'en-GB']`) |

---

## Phiên bản v2.2 – Tương tác từng từ trên phiên âm IPA (Tooltip & Nghe phát âm riêng)
**Mục tiêu:** Rê chuột vào từng từ phiên âm IPA để xem từ tiếng Anh gốc + phiên âm riêng, và nhấn (hoặc bật công tắc tự đọc) để nghe phát âm riêng từng từ theo đúng giọng US/UK đang chọn.

### Thay đổi chính
- `services/ipa_service.py`: Cập nhật `_transcribe_line()` và `text_to_ipa()` trả thêm danh sách token có cấu trúc (`lines`: `word` kèm `ipa` và `found`, `space`, `punct`, `number`).
- `services/tts_service.py`: Thêm `synthesize_word_mp3()` cache file MP3 từng từ đơn tại `outputs/words/`.
- `app.py`: Thêm endpoint `GET /api/word-audio?word=...&voice=...&speed=...` và trả thêm `lines` cho cả 2 cặp US/UK trong `POST /api/generate`.
- `static/index.html`, `static/style.css`, `static/app.js`:
  - Render từng từ IPA dạng `<button class="ipa-word">` kèm hiệu ứng highlight khi hover/phát âm (từ chưa có trong từ điển gạch chân chấm vàng).
  - Thêm floating tooltip `#word-tooltip` hiển thị từ gốc, `/IPA/` riêng và gợi ý nhấn để nghe.
  - Thêm công tắc **Tự đọc khi rê chuột** (mặc định tắt, có độ trễ 300 ms).
  - Giữ nguyên **Copy** và **Copy cả 2 IPA** xuất chuỗi text IPA sạch.

### Kết quả kiểm thử v2.2
| Kiểm tra | Kết quả |
|---|---|
| `POST /api/generate` (`lines` khớp `word_count`) | `200 OK`, `US_WORD_COUNT_MATCH: True` |
| `GET /api/word-audio?word=squad&voice=en-US-AvaNeural&speed=1.0` (lần đầu) | `200 OK`, `audio/mpeg`, `11,232 bytes`, `553 ms` |
| `GET /api/word-audio?word=squad&voice=en-US-AvaNeural&speed=1.0` (cache) | `200 OK`, `11,232 bytes`, **`10 ms`** |
| `GET /api/word-audio?word=squad&voice=en-GB-SoniaNeural&speed=1.0` | `200 OK`, `audio/mpeg`, `11,232 bytes` |

---

## Phiên bản v2.3 – Hiển thị Câu gốc ngay trên mỗi IPA
**Mục tiêu:** Bỏ khung câu gốc dùng chung ở đầu và đặt **Câu gốc** nằm ngay phía trên mỗi khung phiên âm IPA (trong cả 2 card Anh-Mỹ và Anh-Anh) để dễ nhìn và đối chiếu trực tiếp.

### Thay đổi chính
- `static/index.html`: Bỏ `#result-text` dùng chung; thêm `#result-text-us` và `#result-text-uk` kèm đường kẻ mảnh `.ipa-divider` ngay trên từng khung IPA; nâng cache-busting lên `?v=2.3`.
- `static/style.css`: Thêm style `.pair-original-wrap`, `.pair-original`, và `.ipa-divider`.
- `static/app.js`: Cập nhật gán `data.text` cho cả `resultTextUs` và `resultTextUk`.

### Kết quả kiểm thử v2.3
- Live server (`http://127.0.0.1:8000`) xác nhận phục vụ đúng `?v=2.3`, có `result-text-us`, `result-text-uk`, `.pair-original`, `.ipa-divider`, và giữ nguyên `renderInteractiveIpa`.

---

## Ghi chú môi trường
- Python `3.14.7`, Node.js `v24.21.0`, Git `2.49.0.windows.1`.
- Thư mục `.venv/`, `outputs/`, `__pycache__/`, và `data/*.txt` được bỏ qua trong `.gitignore` để repository gọn nhẹ.
