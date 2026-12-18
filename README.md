# Đồ án 3 – Tự động hóa mạng trên nền container (CSC11004)

Nhóm **0850** (X = 8, Y = 50)

| Thành viên | MSSV | Phần phụ trách | Nhánh |
|---|---|---|---|
| Kha | 24120329 | A, D1 | `kha/container-d1` |
| Hiển | 24120179 | B, D2 | `hien/deploy-d2` |
| Khiêm | 24120342 | C, D3 | `khiem/verify-backup-d3` |

Phân công chi tiết: [TASK_ASSIGNMENT_DA3_0850.md](TASK_ASSIGNMENT_DA3_0850.md)

## Trạng thái
Mới có khung repo. Còn thiếu:

- [ ] `router/`, `netauto/`, `devices.py` (chép từ bộ netauto-lab)
- [ ] `compose.yaml`
- [ ] Template Jinja2, `deploy.py`, `backup.py`, `verify.py`
- [ ] Hướng dẫn chạy, báo cáo PDF

## Yêu cầu
Docker Engine 28 trở lên, Docker Compose v2. Mật khẩu router chỉ truyền qua biến môi trường `NET_PASS`, không ghi vào file.
