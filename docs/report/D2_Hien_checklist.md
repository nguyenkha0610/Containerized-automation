# D2 — Tái triển khai R1 từ inventory/template (Hiển, nhóm 0850)

Tài liệu thao tác và ghi số liệu. Chỉ đánh dấu hoàn thành sau khi chạy trên Docker lab thật và giữ ảnh/log gốc.

## Điều kiện trước khi chạy

- [ ] Phần A đã chạy ổn định: 7 container, 7 network, SSH từ `netauto` đến đủ ba router.
- [ ] B01–B03 đã merge hoặc được checkout cùng nhánh tích hợp; `deploy.py --dry-run` render đúng ba router.
- [ ] Khiêm đã tích hợp `backup.py` và `verify.py`; hai script chạy được trong container `netauto`.
- [ ] Baseline đang khỏe: OSPF neighbor và route đúng; h1 ping h2 và tải được trang srv3.
- [ ] Nhóm thống nhất không ai thay đổi lab trong lúc D2 diễn ra.
- [ ] `NET_PASS` đã được truyền khi tạo container; không nhập mật khẩu vào file.

**Không chạy D2 nếu chưa có backup.py/verify.py hoặc baseline chưa PASS.**

## Các bước và lệnh PowerShell

Chạy tại thư mục gốc repository. Mở thêm một cửa sổ PowerShell riêng để ghi ping liên tục.

### 1. Ping và backup trước sự cố

Ở cửa sổ ping:

```powershell
docker compose exec h1 ping -i 1 10.108.150.138
```

Giữ ping chạy đến khi hoàn tất D2; sau đó nhấn `Ctrl+C` và lưu toàn bộ output có `icmp_seq`.

Ở cửa sổ thao tác:

```powershell
docker compose exec netauto python backup.py
docker compose exec r1 vtysh -c "show running-config"
```

Chụp/ghi backup list và running-config R1 trước recreate. Không tiếp tục khi backup thất bại.

### 2. Ghi mốc thời gian và recreate R1

Ngay trước lệnh recreate, ghi thời gian theo yêu cầu đề (`date +%T` nếu dùng Git Bash/WSL). Trong PowerShell có thể ghi tương đương:

```powershell
$tFault = Get-Date
$tFault.ToString("HH:mm:ss.fff")

docker compose up -d --force-recreate --no-deps r1
```

Đợi R1 trở lại trạng thái `Up`, sau đó kiểm tra:

```powershell
docker compose ps
docker compose exec r1 vtysh -c "show running-config"
```

Lưu output running-config này làm bằng chứng **R1 chưa có `router ospf` trước khi deploy**. Có thể lọc kiểm tra nhanh:

```powershell
docker compose exec r1 vtysh -c "show running-config" | Select-String "router ospf"
```

Kết quả lọc không được có dòng `router ospf`. Vẫn phải lưu output đầy đủ, không chỉ ảnh kết quả lọc.

### 3. Chạy workflow tự động phục hồi

Workflow phải theo thứ tự backup → deploy → verify. Ghi mốc bắt đầu trước lệnh backup này để tính thời gian khôi phục bằng tự động hóa:

```powershell
$tAutoStart = Get-Date
$tAutoStart.ToString("HH:mm:ss.fff")

docker compose exec netauto python backup.py
docker compose exec netauto python deploy.py
docker compose exec netauto python verify.py --save
$tPass = Get-Date
$tPass.ToString("HH:mm:ss.fff")
```

Chỉ coi phục hồi thành công khi `verify.py --save` in `RESULT: PASS` và exit code là 0. Nếu deploy/verify FAIL thì không được ghi nhận là phục hồi thành công; không tự sửa số liệu hoặc chụp lại output giả định.

### 4. Kiểm tra đầu-cuối và kết thúc

```powershell
docker compose exec h1 ping -c 3 10.108.150.74
docker compose exec h1 wget -qO- http://10.108.150.138
docker compose exec h1 traceroute -n 10.108.150.138
```

Trang web phải hiển thị `Nhóm 0850`. Lưu output và ghi lại đường đi thực tế trong traceroute. Dừng ping liên tục ở cửa sổ riêng bằng `Ctrl+C` và lưu output.

## Bằng chứng cần lưu

- `D2_01_backup_before_recreate`: danh sách backup trước sự cố.
- `D2_02_r1_running_before_recreate`: running-config R1 trước recreate.
- `D2_03_fault_time`: mốc thời gian ngay trước recreate.
- `D2_04_compose_recreate`: lệnh và output recreate, `docker compose ps`.
- `D2_05_r1_no_ospf`: running-config R1 sau recreate, trước deploy; không có `router ospf`.
- `D2_06_backup_after_recreate`: backup trước lần deploy phục hồi.
- `D2_07_deploy`: output deploy.py.
- `D2_08_verify_save_pass`: output verify.py --save có RESULT: PASS và exit 0.
- `D2_09_ping_log`: ping liên tục h1 → srv3, có icmp_seq bị mất (nếu có).
- `D2_10_end_to_end`: ping h2, wget srv3, traceroute sau phục hồi.

## Bảng kết quả D2 — điền bằng số liệu thực tế

| Đại lượng | Mốc/giá trị đo | Cách lấy |
|---|---|---|
| Thời điểm gây sự cố | Chưa đo | Thời điểm ngay trước `docker compose up --force-recreate` |
| Thời gian phát hiện | Chưa đo | Ghi router/neighbor quan sát thay đổi và thời điểm quan sát được; nếu R1 không thể quan sát khi đang recreate, ghi rõ giới hạn, không tự suy diễn |
| Số gói ping mất | Chưa đo | Đếm `icmp_seq` bị thiếu trong log ping h1 → srv3 |
| Thời gian mất kết nối (xấp xỉ) | Chưa đo | Số gói ping mất × chu kỳ ping 1 giây |
| Bắt đầu workflow tự động | Chưa đo | Mốc trước lệnh `backup.py` sau recreate |
| Thời điểm `RESULT: PASS` | Chưa đo | Mốc ngay sau output PASS của `verify.py --save` |
| Thời gian khôi phục tự động hóa | Chưa đo | Thời điểm PASS − thời điểm bắt đầu workflow tự động hóa |

**Lưu ý:** Không lấy thời gian recreate container thay cho thời gian khôi phục tự động hóa. Không dùng số ping thông lại thay cho thời gian tới `RESULT: PASS`. Nếu không quan sát được một đại lượng, ghi rõ N/A và lý do trong báo cáo.
