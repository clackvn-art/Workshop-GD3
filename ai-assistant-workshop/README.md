# Build Your Own AI Assistant — Full Workshop

Project này hiện thực hóa kiến trúc workshop:

- FastAPI backend
- Tool Calling
- Memory
- RAG + ChromaDB
- SSE Streaming
- Glassmorphism Web UI
- Embeddable Widget
- Page Context Injection

## 1. Chuẩn bị

Yêu cầu:
- Python 3.11+
- VS Code
- OpenAI API key

## 2. Tạo môi trường ảo

### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
```

### macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
```

## 3. Cài thư viện

```bash
pip install -r backend/requirements.txt
```

## 4. Tạo .env

Copy:

```text
.env.example -> .env
```

Sau đó điền:

```env
OPENAI_API_KEY=...
OPENAI_MODEL=gpt-4o-mini
```

## 5. Chuẩn bị tài liệu RAG

Workshop yêu cầu:

```text
data/company_policy.pdf
```

Trong project mẫu có:

```text
data/company_policy.txt
```

Bạn có thể chuyển nội dung TXT này thành PDF rồi đặt tên:

```text
data/company_policy.pdf
```

## 6. Chạy server

Từ thư mục gốc:

```bash
uvicorn backend.main:app --reload
```

Mở:

```text
http://127.0.0.1:8000
```

## 7. Test

Thử:

```text
Nhân viên được nghỉ phép bao nhiêu ngày?
```

→ RAG đọc tài liệu.

```text
Tính 125 * 24 / 100
```

→ Calculator Tool.

```text
Thời tiết Hà Nội hiện tại thế nào?
```

→ Weather Tool demo.

## 8. Embed Widget

Mở:

```text
embed-widget/demo_embed.html
```

Widget dùng Shadow DOM để cô lập CSS.

## 9. Luồng hệ thống

```text
Browser
  ↓
POST /api/chat
  ↓
FastAPI
  ↓
AI Engine
  ├── Memory
  ├── RAG → ChromaDB
  └── Tool Calling
          ↓
        LLM
          ↓
      SSE Stream
          ↓
       Browser
```

## 10. Lưu ý

Weather tool trong workshop là dữ liệu demo, chưa gọi API thời tiết thật.

Memory hiện tại là in-memory theo session, phù hợp workshop/demo. Khi production nên dùng Redis hoặc database.

Không commit `.env` hoặc API key lên GitHub.

## 11. Deployment

Có thể triển khai backend lên một nền tảng cloud như Render và frontend/widget lên hosting phù hợp. Cần cấu hình CORS, HTTPS, environment variables và URL API production trước khi public.
