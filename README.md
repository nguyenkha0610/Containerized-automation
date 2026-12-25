# Đồ án 3 – Tự động hóa mạng trên nền container (CSC11004)

Nhóm **0850** — X = 8, Y = 50.

| Thành viên | MSSV | Phần thực hiện | Tỷ lệ đóng góp |
|---|---|---|---:|
| Lê Nguyên Kha | 24120329 | Phần A; viết và tổng hợp báo cáo | 33% |
| Lê Hữu Vinh Hiển | 24120179 | Phần B; viết và tổng hợp báo cáo | 33% |
| Vương Đắc Gia Khiêm | 24120342 | Phần C và thử nghiệm D1–D3 | 34% |

Mô hình gồm 3 router FRR (R1-0850, R2-0850, R3-0850), 2 máy trạm (h1, h2),
1 web server (srv3) và 1 máy tự động hóa (netauto).
Ba router nối thành tam giác, sử dụng OSPF area 0; mạng quản trị dùng cho SSH
và không được đưa vào OSPF.

## 1. Yêu cầu và cấu trúc

- Docker Engine 28 trở lên, Docker Compose v2.
- Chạy các lệnh từ thư mục gốc dự án (có `compose.yaml`).
- Mật khẩu router được truyền qua biến môi trường `NET_PASS`, không ghi vào
  mã nguồn, README hoặc file nộp.
- Mã nguồn: https://github.com/nguyenkha0610/Containerized-automation

```text
compose.yaml
router/
netauto/
web/
scripts/
    inventory.yaml
    deploy.py
    backup.py
    verify.py
README.md
```

## 2. Dựng mô hình từ đầu

Kiểm tra Docker:

```sh
docker version
docker compose version
```

Nhập mật khẩu cho phiên terminal hiện tại. Chọn **một** cách phù hợp hệ điều hành:

**Windows PowerShell:**

```powershell
$pw = Read-Host "Nhap NET_PASS" -AsSecureString
$env:NET_PASS = [System.Net.NetworkCredential]::new("", $pw).Password
Remove-Variable pw
```

**Linux/macOS, Bash:**

```bash
read -rsp "Nhap NET_PASS: " NET_PASS; echo
export NET_PASS
```

Khởi tạo container:

```sh
docker compose up -d --build
docker compose ps
docker network ls
```

Kết quả mong đợi: 7 service (`r1`, `r2`, `r3`, `h1`, `h2`, `srv3`,
`netauto`) đều đang chạy; có 7 mạng của project `da3-0850`.

Nếu router không chạy, kiểm tra `docker compose ps -a` và
`docker compose logs --tail=50 r1 r2 r3`. Nếu lỗi `NET_PASS is not set`,
nhập lại biến môi trường ở terminal hiện tại và chạy lại lệnh up.
Nếu Docker báo pool overlaps, kiểm tra các subnet Docker hiện có trước khi
xử lý; không xóa mạng/container của dự án khác một cách tùy tiện.

Kiểm tra bảng định tuyến ban đầu:

```sh
docker compose exec h1 ip route
docker compose exec h2 ip route
docker compose exec srv3 ip route
docker compose exec r1 ip route
```

Máy trạm có default route qua router của LAN tương ứng; router không dùng
default route do Docker tự gán.

## 3. Backup → deploy → verify → save

Thực hiện theo đúng thứ tự dưới đây. **Chỉ chuyển sang bước kế tiếp nếu
bước trước thành công (mã thoát 0).**

### 3.1. Xem trước cấu hình

```sh
docker compose exec netauto python -B deploy.py --dry-run
```

Cấu hình được sinh từ inventory và template Jinja2 cho cả ba router,
không kết nối SSH, không thay đổi cấu hình.

### 3.2. Backup cấu hình hiện tại

```sh
docker compose exec netauto python -B backup.py
```

Kết quả mong đợi: `Backup completed: 3/3 routers`, `RESULT: PASS`.
Các bản backup được tạo trong `scripts/backups/`.

### 3.3. Áp dụng cấu hình

```sh
docker compose exec netauto python -B deploy.py
```

Kết quả mong đợi: áp dụng thành công cả ba router, chưa lưu cấu hình
(`Configuration was NOT saved`).

### 3.4. Kiểm tra và chỉ lưu khi đạt

```sh
docker compose exec netauto python -B verify.py --save --wait 60
```

Cho OSPF thời gian hội tụ. Script kiểm tra hostname, các neighbor Full,
đường OSPF tới LAN và loopback của hai router còn lại. Mong đợi
`Verified routers: 3/3`, `RESULT: PASS`, mã thoát 0; cấu hình được lưu.
Nếu FAIL, không lưu cấu hình; tìm nguyên nhân rồi kiểm tra lại.

Có thể kiểm tra lại mà không lưu:

```sh
docker compose exec netauto python -B verify.py --wait 60
```

Kiểm tra mã thoát ngay sau lệnh: `$LASTEXITCODE` (PowerShell) hoặc
`echo $?` (Bash).

## 4. Kiểm tra kết nối thực tế

```sh
docker compose exec r1 vtysh -c "show ip ospf neighbor"
docker compose exec r2 vtysh -c "show ip ospf neighbor"
docker compose exec r3 vtysh -c "show ip ospf neighbor"
docker compose exec r1 vtysh -c "show ip route ospf"
docker compose exec h1 ping -c 3 10.108.150.74
docker compose exec h1 wget -qO- http://10.108.150.138
docker compose exec h1 traceroute -n 10.108.150.138
```

Kết quả mong đợi:

- Mỗi router có hai láng giềng Full với router ID đúng.
- Các LAN và loopback từ xa có route OSPF.
- Ping h1 → h2 thành công, 0% packet loss trong trạng thái ổn định.
- HTTP trả nội dung có dòng “Nhóm 0850”.
- Traceroute h1 → srv3 qua R1 → R3 khi tất cả liên kết hoạt động.

### 4.1. Ca kiểm thử verify FAIL có chủ đích (C05, tùy chọn)

Sao chép `scripts/inventory.yaml` thành `scripts/inventory.c05.yaml`.
Trong bản sao, thay LAN3 từ `10.108.150.128/26` thành `10.108.151.128/26`
ở mục dữ liệu mà verify dùng để kiểm tra route; giữ nguyên inventory gốc.
Không chạy deploy với inventory sai.

```sh
docker compose exec netauto python -B verify.py --inventory /lab/inventory.c05.yaml --save
```

Kỳ vọng `RESULT: FAIL`, mã thoát 1 và không lưu cấu hình.
Sau đó xóa bản sao inventory.c05.yaml, chạy verify bằng inventory mặc định:

```sh
docker compose exec netauto python -B verify.py --wait 60
```

Kỳ vọng `RESULT: PASS`. Không đưa inventory kiểm thử sai vào bài nộp.

## 5. Thử nghiệm sự cố (phần D)

Chỉ thực hiện trong môi trường lab của nhóm, sau khi phần 3–4 đã PASS.
Thực hiện từng kịch bản riêng, khôi phục hoàn toàn và verify PASS trước khi
chuyển sang kịch bản kế tiếp. Các lệnh monitor chạy ở terminal riêng.
Ghi mốc thời gian gây sự cố, lần đầu neighbor biến mất, số gói ping mất và
thời gian khôi phục; số đo thực tế có thể khác với báo cáo.

### D1 – Đứt liên kết L13

Terminal giám sát:

```sh
docker compose exec h1 ping -c 120 -i 1 10.108.150.138
```

Terminal thao tác:

```sh
docker compose exec h1 traceroute -n 10.108.150.138
docker network disconnect da3-0850_l13 da3-0850-r1-1
docker compose exec r1 vtysh -c "show ip ospf neighbor"
docker compose exec h1 traceroute -n 10.108.150.138
docker compose exec netauto python -B verify.py --wait 0
```

Mong đợi: liên kết R1–R3 mất; đường đi chuyển qua R2; verify báo FAIL
do thiếu neighbor trực tiếp dù các LAN vẫn có route dự phòng.
Nếu OSPF chưa cập nhật, kiểm tra lại sau khi hội tụ.

Khôi phục baseline bằng cách tạo lại R1 theo Compose rồi chạy lại các bước
3.2 → 3.3 → 3.4 và phần 4. Cách này tránh lỗi kết nối lại mạng do route
OSPF đang trùng subnet. Việc tạo lại container phục vụ khôi phục baseline,
không tính vào số liệu chuyển đường tự động của D1.

```sh
docker compose up -d --force-recreate --no-deps r1
docker compose ps
```

### D2 – Tạo lại R1 và tự động tái cấu hình

Terminal giám sát:

```sh
docker compose exec h1 ping -c 180 -i 1 10.108.150.138
```

Terminal thao tác:

```sh
docker compose up -d --force-recreate --no-deps r1
docker compose exec r1 vtysh -c "show running-config"
docker compose exec r2 vtysh -c "show ip ospf neighbor"
```

Sau khi R1 sẵn sàng, ghi mốc bắt đầu tự động hóa, thực hiện lần lượt đúng
các bước 3.2 (backup), 3.3 (deploy), 3.4 (verify --save).
Dừng đo thời gian khôi phục tự động hóa tại `RESULT: PASS`.
Kiểm tra kết nối lại bằng phần 4.

### D3 – Treo phần điều khiển R2

Terminal giám sát:

```sh
docker compose exec h1 ping -c 180 -i 1 10.108.150.74
```

Terminal thao tác:

```sh
docker pause da3-0850-r2-1
docker compose exec r1 vtysh -c "show ip ospf neighbor"
```

Theo dõi neighbor R2 cho tới khi biến mất sau OSPF dead interval
(khoảng 40 giây); sau đó khôi phục R2:

```sh
docker unpause da3-0850-r2-1
docker compose exec netauto python -B verify.py --wait 60
```

Xác nhận verify PASS và ping thông trở lại. Kiểm tra lại phần 4.
Nếu đang dừng giữa kịch bản, phải unpause R2 trước khi tiếp tục.

## 6. Kết thúc lab

Khi đã hoàn tất, có thể dừng và gỡ các container/mạng thuộc project:

```sh
docker compose down
```

Sau đó xóa biến mật khẩu trong terminal:

```powershell
Remove-Item Env:NET_PASS -ErrorAction SilentlyContinue
```

Hoặc trong Bash:

```bash
unset NET_PASS
```

Khi dựng lại lab từ đầu, thực hiện lại phần 2–4. Không đưa mật khẩu thực tế,
file `.env`, `__pycache__` hoặc các bản backup phát sinh có thể chứa thông tin
nhạy cảm vào bài nộp.
