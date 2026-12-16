# Project2_PhucPD207698 — Hệ thống Quản lý Đồ án (`quanlydoan`)

Ứng dụng web quản lý đồ án / quản lý đào tạo sử dụng **Django REST Framework** (backend) và **Vue 3 + TypeScript + Vite** (frontend).

---

## Công nghệ sử dụng

### Backend
- **Python / Django** (`Django==6.1.4`)
- **Django REST Framework** (`djangorestframework==3.18.3`)
- **Authentication**: `dj-rest-auth`, `djangorestframework_simplejwt` (JWT & Cookie Auth)
- **API Docs**: `drf-spectacular` (OpenAPI 3, Swagger UI, ReDoc)
- **Database**: PostgreSQL (`psycopg==3.3.10`)

### Frontend (`frontend/`)
- **Vue 3** + **TypeScript** + **Vite**
- **UI & Styling**: Tailwind CSS v4 (`@tailwindcss/vite`), `shadcn-vue`
- **State & Routing**: Pinia, Vue Router
- **HTTP & API Types**: Axios, `openapi-typescript`

---

## Cấu trúc thư mục

```text
DjangoTest/
├── quanlydoan/        # Cấu hình chính của Django (settings.py, urls.py)
├── authentication/    # Quản lý tài khoản, sinh viên, giảng viên, lớp học & lệnh seed
├── teach_subject/     # Quản lý môn học và phân công giảng dạy
├── group/             # Quản lý nhóm đồ án, thành viên và công việc (tasks)
├── meetings/          # Quản lý lịch họp và báo cáo tiến độ
├── common/            # Middleware, base models, serializers và responses dùng chung
├── frontend/          # Ứng dụng SPA (Vue 3 + TypeScript + Vite)
├── templates/         # Django templates
├── static/            # Static files
├── manage.py
└── requirement.txt    # Danh sách package Python
```

---

## Hướng dẫn cài đặt & chạy dự án

### 1. Cài đặt Backend (Django)

#### Bước 1: Tạo và kích hoạt môi trường ảo
Mở terminal tại thư mục gốc của dự án và chạy:

```bash
py -m venv .venv
```

> **Lưu ý cho người dùng Windows 11 (PowerShell):**  
> Nếu gặp lỗi không chạy được script kích hoạt môi trường ảo, hãy mở PowerShell với quyền **Run as administrator** và chạy:
> ```powershell
> Set-ExecutionPolicy RemoteSigned
> ```

Kích hoạt môi trường ảo:
- **Windows (PowerShell):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

#### Bước 2: Cài đặt các thư viện Python
```bash
pip install -r requirement.txt
```

#### Bước 3: Cấu hình cơ sở dữ liệu (PostgreSQL) & biến môi trường
Dự án sử dụng PostgreSQL. Đảm bảo PostgreSQL đang chạy và tạo database tương ứng (mặc định là `quanlydoan_pg`). Có thể cấu hình thông qua các biến môi trường sau (nếu không đặt, hệ thống sẽ dùng giá trị mặc định trong `quanlydoan/settings.py`):

| Biến môi trường | Mô tả | Mặc định |
| --- | --- | --- |
| `DB_NAME` | Tên database PostgreSQL | `quanlydoan_pg` |
| `DB_HOST` | Host database | `localhost` |
| `DB_PORT` | Cổng database | `5432` |
| `DB_USER` | Tên người dùng PostgreSQL | `postgres` |
| `DB_PASSWORD` | Mật khẩu PostgreSQL | *(xem `settings.py`)* |
| `DJANGO_SECRET_KEY` | Secret key của Django | *(dev key mặc định)* |
| `EMAIL_HOST` | SMTP host | `smtp.gmail.com` |
| `EMAIL_PORT` | SMTP port | `587` |
| `EMAIL_HOST_USER` | Email gửi thông báo | *(xem `settings.py`)* |
| `EMAIL_HOST_PASSWORD` | Mật khẩu ứng dụng email | *(xem `settings.py`)* |

#### Bước 4: Chạy migration
```bash
py manage.py migrate
```

#### Bước 5: Tạo dữ liệu mẫu (Tùy chọn)
Lệnh `seed` sẽ tạo sẵn các tài khoản mẫu và bản ghi khởi tạo cho các model:

```bash
py manage.py seed
```
*(Có thể truyền `--password <mat_khau>` để đổi mật khẩu; mặc định là `Admin@12345`)*

Các tài khoản mặc định được tạo:
- Superadmin: `superadmin@example.com`
- Admin: `admin@example.com`
- Teacher: `teacher@example.com`
- Student: `student@example.com`

#### Bước 6: Khởi chạy server Backend
```bash
py manage.py runserver
```
Backend sẽ chạy tại `http://127.0.0.1:8000`.

---

### 2. Cài đặt Frontend (Vue 3 + Vite)

Mở một terminal mới, di chuyển vào thư mục `frontend`:

```bash
cd frontend
```

Cài đặt dependencies (dự án dùng `pnpm` với `pnpm-lock.yaml`):

```bash
pnpm install
```

Chạy dev server:

```bash
pnpm dev
```

Frontend sẽ chạy tại `http://localhost:5173`. Vite đã cấu hình proxy tự động chuyển tiếp các request `/auth`, `/token`, `/teacher_subjects`, `/meetings`, `/groups`, và `/api` sang backend tại `http://127.0.0.1:8000`.

#### Các lệnh hữu ích khác trong `frontend/`
- `pnpm build`: Kiểm tra type (`vue-tsc -b`) và build production (`vite build`)
- `pnpm typecheck`: Kiểm tra lỗi TypeScript
- `pnpm preview`: Xem trước bản build production
- `pnpm gen:api`: Sinh TypeScript types từ `frontend/schema.json` ra `src/api/schema.d.ts`

---

## API & Tài liệu hệ thống

Sau khi chạy backend (`http://127.0.0.1:8000`), có thể truy cập các đường dẫn chính sau:

- **Django Admin**: `/admin/`
- **Authentication**: `/auth/user/` và `/token/`
- **Môn học & Giảng dạy**: `/teacher_subjects/`
- **Nhóm đồ án**: `/groups/`
- **Lịch họp & Báo cáo**: `/meetings/`
- **OpenAPI Schema**: `/api/schema/`
- **Swagger UI**: `/api/schema/swagger-ui/`
- **ReDoc**: `/api/schema/redoc/`
