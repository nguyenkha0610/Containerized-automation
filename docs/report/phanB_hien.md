# BÁO CÁO PHẦN B — CẤU HÌNH TỰ ĐỘNG

**Người thực hiện:** Hiển
**MSSV:** 24120179
**Nhóm:** 0850 (K = 0850, X = 8, Y = 50)
**Môn học:** Mạng máy tính nâng cao — CSC11004

## B.1. Inventory

Tập tin `scripts/inventory.yaml` lưu trữ thông tin cấu hình riêng của ba router, bao gồm hostname, địa chỉ quản trị (mgmt), địa chỉ loopback, địa chỉ LAN và các link point-to-point.

Các địa chỉ được xác định theo mã nhóm K = 0850, X = 8, Y = 50.

Bảng thông tin các router:

| Router | Hostname | Mgmt | Loopback |
|---|---|---|---|
| R1 | R1-0850 | 172.20.50.11 | 10.108.50.1/32 |
| R2 | R2-0850 | 172.20.50.12 | 10.108.50.2/32 |
| R3 | R3-0850 | 172.20.50.13 | 10.108.50.3/32 |

Các mạng kết nối:

| Router | LAN | Các link |
|---|---|---|
| R1 | 10.108.150.1/26 | L12: 10.8.50.1/29; L13: 10.8.50.9/29 |
| R2 | 10.108.150.65/26 | L12: 10.8.50.2/29; L23: 10.8.50.17/29 |
| R3 | 10.108.150.129/26 | L13: 10.8.50.10/29; L23: 10.8.50.18/29 |

Script đọc dữ liệu từ inventory thay vì ghi cứng các địa chỉ riêng của từng router trong mã nguồn. Nhờ đó, khi thay đổi thông số cấu hình, có thể cập nhật tại inventory mà không cần sửa trực tiếp logic triển khai.

## B.2. Template Jinja2

Template `scripts/templates/ospf.j2` nhận dữ liệu của từng router từ inventory và sinh cấu hình tương ứng.

Template thực hiện các công việc:

- Cấu hình interface `lo` với địa chỉ loopback của router.
- Thiết lập OSPF router ID bằng địa chỉ loopback.
- Khai báo OSPF area 0.
- Quảng bá các mạng link point-to-point, LAN và loopback.
- Không đưa mạng quản trị mgmt vào cấu hình OSPF.

Kết quả sinh cấu hình:

| Router | Router ID | Các mạng OSPF |
|---|---|---|
| R1 | 10.108.50.1 | L12, L13, Loopback R1, LAN1 |
| R2 | 10.108.50.2 | L12, L23, Loopback R2, LAN2 |
| R3 | 10.108.50.3 | L13, L23, Loopback R3, LAN3 |

Template được kiểm tra bằng cách render cấu hình cho cả ba router thông qua tùy chọn `--dry-run` của chương trình triển khai.

## B.3. Script deploy.py

Script `scripts/deploy.py` đảm nhiệm việc triển khai cấu hình tự động cho ba router.

Quy trình thực hiện:

1. Đọc dữ liệu từ `scripts/inventory.yaml`.
2. Nạp template Jinja2 tại `scripts/templates/ospf.j2`.
3. Render cấu hình riêng cho từng router.
4. Kết nối SSH tới router thông qua địa chỉ mgmt.
5. Chuyển vào chế độ cấu hình FRR, gửi các lệnh cấu hình được sinh từ template.
6. Kiểm tra phản hồi của router và thoát về chế độ EXEC.

Chương trình hỗ trợ hai chế độ:

**Chế độ dry-run**

Khi chạy:

`python deploy.py --dry-run`

Chương trình chỉ hiển thị cấu hình được sinh từ inventory và template, không thực hiện kết nối SSH hoặc thay đổi cấu hình router.

**Chế độ deploy thật**

Khi chạy:

`python deploy.py`

Chương trình kết nối lần lượt tới cả ba router và triển khai cấu hình.

Trong quá trình triển khai, chương trình kiểm tra phản hồi của router. Nếu phát hiện dòng lỗi bắt đầu bằng `%`, chương trình in `[FAIL]` kèm thông tin lỗi và kết thúc với mã thoát khác 0.

Khi cả ba router nhận cấu hình thành công, chương trình in thông báo `[PASS]` và trả mã thoát 0.

Do tài khoản SSH của image router mở trực tiếp FRRouting `vtysh` làm login shell, chương trình sử dụng Netmiko generic SSH và chủ động gửi `configure terminal` cùng `end` để thực hiện cấu hình.

Chương trình không gọi `write memory` hoặc lệnh lưu cấu hình. Việc lưu cấu hình được thực hiện riêng sau khi các bước kiểm tra mạng thành công theo quy trình chung của nhóm.

## B.4. Kết quả kiểm thử

### B.4.1. Môi trường kiểm thử

Mô hình được chạy trên Docker Desktop với các phiên bản:

| Thành phần | Phiên bản |
|---|---|
| Docker Engine | 29.10.2 |
| Docker Compose | 5.8.1 |
| FRRouting | 8.4.4 |
| Python | 3.12 (container netauto) |

Mô hình Docker của nhóm đã khởi động đủ bảy service. Máy netauto kết nối SSH thành công tới cả ba router R1, R2 và R3.

### B.4.2. Kiểm thử inventory và template

Các nội dung đã kiểm tra:

- Đọc inventory và nhận diện đủ ba router.
- Kiểm tra hostname, địa chỉ mgmt, loopback, LAN và các link.
- Render cấu hình Jinja2 riêng cho từng router.
- Kiểm tra router ID bằng địa chỉ loopback.
- Kiểm tra các network được quảng bá đúng theo từng router.
- Xác nhận mạng mgmt không xuất hiện trong cấu hình OSPF.

Kết quả: đạt.

### B.4.3. Kiểm thử dry-run

Thực hiện lệnh:

`docker compose exec netauto python deploy.py --dry-run`

Kết quả:

- Cấu hình R1, R2 và R3 được sinh thành công.
- Router ID và các network đúng theo inventory.
- Không có mạng mgmt trong OSPF.
- Chương trình thông báo `[PASS] Dry-run completed`.
- Exit code: 0.

Dry-run không tạo kết nối SSH và không thay đổi cấu hình router.

### B.4.4. Kiểm thử deploy thật

Để kiểm tra khả năng sao lưu và triển khai cấu hình thực tế, thực hiện quy trình backup trước mỗi lần deploy. Chương trình `backup.py` được sử dụng để lấy `show running-config` của cả ba router và lưu vào thư mục `scripts/backups/`.

**Lần thực hiện thứ nhất**

**Bước 1: Sao lưu cấu hình trước khi deploy**

Thực hiện lệnh:

`docker compose exec netauto python backup.py`

Kết quả:

| Router | File backup | Kết quả |
|---|---|---|
| R1-0850 | `R1-0850-20261222-003204-256915.cfg` | PASS |
| R2-0850 | `R2-0850-20261222-003204-256915.cfg` | PASS |
| R3-0850 | `R3-0850-20261222-003204-256915.cfg` | PASS |

Chương trình thông báo `Backup completed: 3/3 routers`.

Exit code: 0.

**Bước 2: Triển khai cấu hình**

Thực hiện lệnh:

`docker compose exec netauto python deploy.py`

Kết quả:

| Router | Kết quả |
|---|---|
| R1-0850 | PASS |
| R2-0850 | PASS |
| R3-0850 | PASS |

Thông báo kết thúc:

`[PASS] Deployment completed on all routers. Configuration was NOT saved.`

Exit code: 0.

**Lần thực hiện thứ hai**

Để kiểm tra khả năng chạy lặp lại, tiếp tục thực hiện backup trước khi chạy deploy lần thứ hai, không thay đổi inventory hoặc template.

**Bước 1: Sao lưu cấu hình trước lần deploy thứ hai**

Thực hiện lệnh:

`docker compose exec netauto python backup.py`

Kết quả:

| Router | File backup | Kết quả |
|---|---|---|
| R1-0850 | `R1-0850-20261222-003434-836550.cfg` | PASS |
| R2-0850 | `R2-0850-20261222-003434-836550.cfg` | PASS |
| R3-0850 | `R3-0850-20261222-003434-836550.cfg` | PASS |

Chương trình thông báo `Backup completed: 3/3 routers`.

Exit code: 0.

**Bước 2: Triển khai cấu hình lần thứ hai**

Thực hiện lại lệnh:

`docker compose exec netauto python deploy.py`

Kết quả:

| Router | Kết quả |
|---|---|
| R1-0850 | PASS |
| R2-0850 | PASS |
| R3-0850 | PASS |

Thông báo kết thúc:

`[PASS] Deployment completed on all routers. Configuration was NOT saved.`

Exit code: 0.

**Kiểm tra running-config trên ba router**

Sau khi triển khai, thực hiện lệnh `show running-config` trên từng router và lưu kết quả vào các file minh chứng:

- `docker compose exec r1 vtysh -c "show running-config"`
- `docker compose exec r2 vtysh -c "show running-config"`
- `docker compose exec r3 vtysh -c "show running-config"`

Kết quả kiểm tra:

| Router | Hostname | Loopback | OSPF Router ID |
|---|---|---|---|
| R1 | R1-0850 | 10.108.50.1/32 | 10.108.50.1 |
| R2 | R2-0850 | 10.108.50.2/32 | 10.108.50.2 |
| R3 | R3-0850 | 10.108.50.3/32 | 10.108.50.3 |

Các file running-config cũng ghi nhận những khai báo OSPF tương ứng với từng router:

- R1: các mạng `10.8.50.0/29`, `10.8.50.8/29`, `10.108.50.1/32` và `10.108.150.0/26`.
- R2: các mạng `10.8.50.0/29`, `10.8.50.16/29`, `10.108.50.2/32` và `10.108.150.64/26`.
- R3: các mạng `10.8.50.8/29`, `10.8.50.16/29`, `10.108.50.3/32` và `10.108.150.128/26`.

Như vậy, kết quả `show running-config` xác nhận các câu lệnh cấu hình interface loopback, OSPF router ID và các khai báo network đã được áp dụng trên cả ba router.

**Kết luận kiểm thử B04**

- Chương trình `backup.py` sao lưu thành công cả ba router trước mỗi lần deploy.
- Hai lần chạy `deploy.py` đều triển khai cấu hình thành công trên cả ba router.
- Cả hai lần deploy đều trả exit code 0 và không tự động lưu cấu hình.
- Running-config của ba router xác nhận các câu lệnh cấu hình đã được áp dụng.
- Chạy deploy lặp lại không phát sinh lỗi.

### B.4.5. Kiểm thử xử lý lỗi

Chương trình có cơ chế kiểm tra phản hồi bắt đầu bằng `%` của FRRouting.

Khi router trả về phản hồi lỗi, chương trình phải:

- In `[FAIL]` kèm dòng lỗi.
- Dừng triển khai tiếp cấu hình trên router đang lỗi.
- Thoát với mã khác 0.

Các nhánh xử lý lỗi được kiểm tra bằng unit test sử dụng SSH giả lập. Không cố ý gửi lệnh cấu hình sai vào các router đang hoạt động.

Kết quả kiểm thử tự động:

- Tổng số unit test: 10.
- Số test thành công: 10.
- Số test thất bại: 0.
- Kết quả: `OK`.
- Exit code: 0.

Các test bao gồm kiểm tra phát hiện dòng lỗi `%`, xử lý phản hồi lỗi từ router, thoát chế độ cấu hình, xử lý thiếu NET_PASS và điều kiện trả mã thoát khi triển khai ba router.

## B.5. Tổng kết và minh chứng

Qua quá trình triển khai và kiểm thử, phần cấu hình tự động đã đạt các kết quả sau:

| Hạng mục | Kết quả |
|---|---|
| Inventory ba router | Đạt |
| Template Jinja2 | Đạt |
| OSPF router ID | Đúng theo loopback |
| Khai báo các mạng link, LAN và loopback | Đã được cấu hình |
| Loại trừ mạng mgmt khỏi cấu hình OSPF | Đạt |
| Dry-run | PASS |
| Backup trước deploy lần 1 | PASS cả ba router |
| Deploy thật lần 1 | PASS cả ba router |
| Backup trước deploy lần 2 | PASS cả ba router |
| Deploy thật lần 2 | PASS cả ba router |
| Kiểm tra running-config ba router | Đạt |
| Xử lý lỗi `%` | Đạt qua unit test giả lập |
| Không tự động lưu cấu hình | Đạt |

Các file minh chứng được lưu trong repository:

| File | Nội dung |
|---|---|
| `scripts/inventory.yaml` | Dữ liệu cấu hình ba router |
| `scripts/templates/ospf.j2` | Template Jinja2 |
| `docs/evidence/hien/B02_dry_run_output.txt` | Kết quả dry-run |
| `docs/evidence/hien/B03_deploy_repeatability.txt` | Output hai lần deploy thật và exit code trong lần kiểm thử B03 |
| `docs/evidence/hien/B03_R1-0850_running_20261221-100929.txt` | Running-config R1 trong lần kiểm thử B03 |
| `docs/evidence/hien/B03_R2-0850_running_20261221-100929.txt` | Running-config R2 trong lần kiểm thử B03 |
| `docs/evidence/hien/B03_R3-0850_running_20261221-100929.txt` | Running-config R3 trong lần kiểm thử B03 |
| `docs/evidence/hien/B03_unit_tests.txt` | Kết quả unit test |
| `docs/evidence/hien/B04_backup_deploy.txt` | Tổng hợp kết quả hai lần backup và hai lần deploy thật trong B04 |
| `docs/evidence/hien/B04_R1-0850_running.txt` | Running-config R1 sau kiểm thử B04 |
| `docs/evidence/hien/B04_R2-0850_running.txt` | Running-config R2 sau kiểm thử B04 |
| `docs/evidence/hien/B04_R3-0850_running.txt` | Running-config R3 sau kiểm thử B04 |

**Kết luận:**

Phần B đã hoàn thành các nội dung B01, B02, B03 và B04 theo kết quả kiểm thử trên Docker lab của nhóm. Inventory và template tạo được cấu hình tương ứng cho ba router; chương trình deploy triển khai thành công hai lần liên tiếp; chương trình backup sao lưu thành công cấu hình của cả ba router trước mỗi lần deploy. Các file running-config xác nhận cấu hình đã được áp dụng và chương trình không tự động lưu cấu hình.
