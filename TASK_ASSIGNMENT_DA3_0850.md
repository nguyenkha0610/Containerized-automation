# PHÂN CHIA CÔNG VIỆC – ĐỒ ÁN 3
## Container Network Automation – CSC11004

> Nhóm `0850` | Kha – Khiêm – Hiển | Kế hoạch nội bộ đề xuất: 6 ngày.
> Căn cứ: `Do-an-3-Container-Network-Automation-CSC11004.pdf`, trang 1–7.
> Đề không nêu ngày nộp cụ thể. Các ngày 11–16/12/2026 bên dưới là mốc nội bộ đề xuất, giả định bắt đầu ngày 11/12; nếu lịch chính thức khác, dịch chuyển kế hoạch tương ứng. Đây không phải hạn của giảng viên.

## 1. Thành viên và phân công tổng quan

| Thành viên | MSSV | Phần chính | Thử nghiệm D | Công việc bổ sung | Tỷ lệ dự kiến |
|---|---|---|---|---|---:|
| Kha | 24120329 | A – Container, mô hình mạng | D1 – Đứt link L13 | Quản lý môi trường chung, README phần dựng, kiểm tra và đóng gói | 34% |
| Khiêm | 24120342 | C – Kiểm tra và sao lưu | D3 – Control plane R2 bị treo | Kiểm thử tích hợp, bảng số liệu D, rà soát minh chứng | 33% |
| Hiển | 24120179 | B – Cấu hình tự động | D2 – Tái triển khai R1 | README phần tự động hóa, tổng hợp báo cáo PDF | 33% |

Tỷ lệ trên là đề xuất cân bằng công việc, không phải tỷ lệ đóng góp đã xác nhận. Cuối dự án điều chỉnh theo commit, minh chứng và công việc thực tế; cả nhóm xác nhận trước khi nộp. Mỗi người tự viết nội dung báo cáo và thu thập bằng chứng cho phần của mình.

## 2. Thông số dùng chung – tuyệt đối không dùng mã ví dụ của đề

- K = 0329 + 0342 + 0179 = 850 → **0850**.
- X = 8; Y = 50; 100 + X = 108; 100 + Y = 150.
- Project Compose: `da3-0850`.
- 7 service: `r1`, `r2`, `r3`, `h1`, `h2`, `srv3`, `netauto`.
- Trang web phải có dòng `Nhóm 0850`.
- Tên ZIP cuối: `DA3-0850-24120329-24120342-24120179.zip` (thứ tự MSSV chọn theo bảng thành viên).

### 2.1. Bảng địa chỉ IPv4

| Mạng | Subnet | Địa chỉ container | Gateway bridge Docker |
|---|---|---|---|
| mgmt | 172.20.50.0/24 | netauto: 172.20.50.10; R1: 172.20.50.11; R2: 172.20.50.12; R3: 172.20.50.13 | 172.20.50.254 |
| l12 | 10.8.50.0/29 | R1: 10.8.50.1; R2: 10.8.50.2 | 10.8.50.6 |
| l13 | 10.8.50.8/29 | R1: 10.8.50.9; R3: 10.8.50.10 | 10.8.50.14 |
| l23 | 10.8.50.16/29 | R2: 10.8.50.17; R3: 10.8.50.18 | 10.8.50.22 |
| lan1 | 10.108.150.0/26 | R1: 10.108.150.1; h1: 10.108.150.10 | 10.108.150.62 |
| lan2 | 10.108.150.64/26 | R2: 10.108.150.65; h2: 10.108.150.74 | 10.108.150.126 |
| lan3 | 10.108.150.128/26 | R3: 10.108.150.129; srv3: 10.108.150.138 | 10.108.150.190 |

| Router | Hostname | Loopback /32 |
|---|---|---|
| r1 | R1-0850 | 10.108.50.1/32 |
| r2 | R2-0850 | 10.108.50.2/32 |
| r3 | R3-0850 | 10.108.50.3/32 |

Default route của h1 qua `10.108.150.1`, h2 qua `10.108.150.65`, srv3 qua `10.108.150.129`. Không dùng gateway bridge làm default route của các máy trạm; router không có default route. OSPF area 0 trên link, LAN và loopback, không chạy trên mgmt.

## 3. Môi trường và quy ước phối hợp

- Docker Engine >= 28, Docker Compose v2; dùng bộ `netauto-lab` của bài lab Network Automation (`router/`, `netauto/`, `devices.py`). Router FRRouting 8.4.4 trên Ubuntu 24.04 theo bộ lab; h1/h2 dùng `alpine:3.20`; srv3 dùng `nginx:1.27-alpine`.
- Đề không yêu cầu dựng nhiều VM. Có thể dùng một máy có Docker tương thích (Windows dùng Docker Desktop chế độ Linux containers hoặc môi trường Linux phù hợp). Kha được đề xuất giữ môi trường tích hợp chung; mọi người có thể clone và chạy riêng nếu đủ tài nguyên. Nếu dùng máy chung, chỉ một người được thay đổi trạng thái lab tại một thời điểm; không tự ý `down`, `pause`, `disconnect`, `recreate` khi người khác đang kiểm thử.
- Sử dụng Git private. Nhánh đề xuất: `main`, `kha/container-d1`, `hien/deploy-d2`, `khiem/verify-backup-d3`. Mỗi người commit và gửi pull request phần mình làm; merge sau khi người phụ trách kiểm tra. Không ghi đè file của người khác; thay đổi giao diện chung phải trao đổi trước.
- Truyền mật khẩu bằng biến môi trường `NET_PASS` từ phiên chạy, không ghi mật khẩu trong bất kỳ file nào (kể cả script, inventory, README, backup, log, báo cáo hoặc Git). Rà soát output/backup trước khi chia sẻ và nộp; nếu phát hiện bí mật thì xử lý an toàn và kiểm tra lại. Không nộp `__pycache__`.
- Hiển quản lý `scripts/inventory.yaml`, template và `deploy.py`; Khiêm quản lý `verify.py`, `backup.py`; Kha quản lý `compose.yaml`, `router/`, `netauto/`, `web/`. Thống nhất cách mount thư mục `scripts/`, thư mục chạy script, schema inventory, và cách dùng `devices.py` ngay ngày đầu. Không hard-code địa chỉ trong script; địa chỉ riêng nằm trong inventory/Compose theo chức năng.
- Hình/log minh chứng dùng mã nhóm 0850 (hiển thị hostname, tên project hoặc ngữ cảnh terminal có mã nhóm); không tự tạo số liệu hoặc hình minh chứng. Các tên file trong kế hoạch là quy ước nội bộ, không phải tên bắt buộc của đề.

## 4. Danh sách nhiệm vụ theo thứ tự và phụ thuộc

Ký hiệu: `A01`–`D03` là mã công việc nội bộ; `G` là mốc phối hợp. Các nhiệm vụ cùng giai đoạn có thể chạy song song nếu không vi phạm phụ thuộc. Mốc giờ theo giờ Việt Nam.

| Mã | Tên – Người phụ trách | Công việc | Phụ thuộc | Hạn nội bộ | Bàn giao / tiêu chí xong |
|---|---|---|---|---|---|
| G01 | Cả nhóm (Kha điều phối) | Chốt IP, schema inventory, đường dẫn script, Git và môi trường lab | Không | 11/12 15:00 | Bảng IP, hợp đồng dữ liệu, repo và quyền truy cập |
| A01 | Kha | Chuẩn bị Docker Engine/Compose, bộ lab, cấu trúc repo | G01 | 11/12 18:00 | `docker version`, `docker compose version`, thư mục nguồn |
| A02 | Kha | Viết Compose 7 service, 7 network, static IP, hostname, capability, gateway | A01 | 12/12 12:00 | `compose.yaml` hợp lệ, subnet đúng |
| A03 | Kha | Route mặc định, cấu hình bridge, trang web, NET_PASS, mount scripts, SSH mgmt | A02 | 12/12 17:00 | Lab chạy, SSH 3 router, kiểm tra route đúng |
| A04 | Kha | Chạy nghiệm thu A, chụp bằng chứng, bàn giao môi trường | A03 | 12/12 20:00 | 7 container chạy, 7 network dự án, 4 output bắt buộc |
| B01 | Hiển | Tạo `inventory.yaml` đủ dữ liệu, thống nhất schema cho C | G01 | 11/12 18:00 | Inventory đủ dữ liệu, đúng bảng IP |
| B02 | Hiển | Template Jinja2 sinh loopback và OSPF, router ID đúng | B01 | 12/12 12:00 | Render đúng cả 3 router |
| B03 | Hiển | Viết `deploy.py` có dry-run, kiểm tra lỗi `%`, exit khác 0, không lưu | B02 | 12/12 20:00 | Code và output dry-run; sẵn sàng chạy thật |
| C01 | Khiêm | Viết `backup.py` lưu running-config, timestamp và hostname | B01 | 12/12 12:00 | Script đọc inventory, tạo backup đúng tên |
| C02 | Khiêm | Viết `verify.py` kiểm tra hostname, neighbor Full đúng router ID, OSPF route | B01 | 12/12 20:00 | Script kiểm tra đủ mục, dùng inventory |
| C03 | Khiêm | Retry OSPF, kết quả PASS/FAIL, exit 0/1, `--save` chỉ khi PASS | C02 | 13/12 12:00 | Hoàn tất verify, sẵn sàng tích hợp |
| G02 | Cả nhóm (Khiêm chạy backup) | Kiểm tra SSH và chạy backup trước lần deploy thật đầu tiên | A04, C01, B03 | 13/12 13:00 | Backup đủ 3 router; Hiển nhận bàn giao |
| B04 | Hiển | Deploy thật hai lần, backup trước mỗi lần; kiểm tra lỗi và running-config | G02, B03 | 13/12 16:00 | Hai lần deploy không lỗi, không lưu; bằng chứng B |
| C04 | Khiêm | Kiểm thử verify và `--save`, xác nhận backup; ping, wget, traceroute | B04, C03 | 13/12 18:00 | RESULT: PASS, exit 0, bằng chứng end-to-end |
| C05 | Khiêm | Ca inventory cố ý sai, xác nhận FAIL đúng mục, exit 1; sửa lại inventory và verify | C04 | 13/12 20:00 | Bằng chứng FAIL/exit 1 và PASS sau hoàn nguyên |
| G03 | Cả nhóm | Chốt baseline khỏe trước thử nghiệm sự cố | C05 | 14/12 09:00 | OSPF đủ neighbor/routes, end-to-end OK, backup có sẵn |
| D01 | Kha | D1 đứt L13, đo và chụp, khôi phục L13 về baseline | G03 | 14/12 12:00 | D1 đầy đủ, verify PASS lại |
| D02 | Hiển | D2 recreate R1, triển khai lại tự động, đo thời gian, chụp | D01 | 14/12 16:00 | D2 đầy đủ, verify --save PASS |
| D03 | Khiêm | D3 pause/unpause R2, đo và chụp, phục hồi baseline | D02 | 14/12 20:00 | D3 đầy đủ, verify PASS lại |
| R01 | Kha | Viết báo cáo A, D1; README dựng lab và route, chuẩn bị đóng gói | A04, D01 | 15/12 12:00 | Nội dung A/D1, README phần A, hình/log |
| R02 | Hiển | Viết báo cáo B, D2; README workflow và script | B04, D02 | 15/12 12:00 | Nội dung B/D2, README phần B, hình/log |
| R03 | Khiêm | Viết báo cáo C, D3; so sánh D1/D3, bảng kết quả D, README kiểm thử | C05, D03 | 15/12 15:00 | Nội dung C/D3, bảng đo, giải thích, hình/log |
| R04 | Hiển | Tổng hợp PDF, đồng bộ README với Kha và Khiêm | R01, R02, R03 | 15/12 20:00 | PDF nháp đủ mục, README hoàn chỉnh |
| G04 | Cả nhóm (Kha điều phối, Khiêm kiểm thử) | Chạy lại từ `docker compose down`, đối chiếu code/báo cáo, tập vấn đáp | R04 | 16/12 15:00 | Clean run PASS, 3 lệnh end-to-end OK, checklist xác nhận |
| R05 | Kha | Chốt phiên bản, rà soát secret/cache, đóng gói ZIP; cả nhóm duyệt | G04 | 16/12 18:00 | ZIP cuối đúng tên, PDF, README, xác nhận tỷ lệ |

G02 là điểm chặn bắt buộc: không deploy thật nếu backup chưa thành công. B04 có thể hoàn tất việc áp dụng cấu hình trước khi `verify.py` sẵn sàng, nhưng tuyệt đối chưa lưu; chỉ C04 được lưu sau PASS. Mỗi lần deploy/thay đổi cấu hình cần backup trước; không ghi đè bản backup cũ. Không lưu không đồng nghĩa với rollback.

## 5. Chi tiết công việc từng thành viên

### 5.1. Kha – 24120329 (A, D1)

**Phần A:**
- [ ] Docker Engine >= 28, Compose v2; chuẩn bị bộ lab đúng đề.
- [ ] Compose `name: da3-0850`, 7 service và 7 mạng, static IP/gateway theo bảng; hostname đặt bằng `hostname:`.
- [ ] Router có `NET_ADMIN`, `NET_RAW`, `SYS_ADMIN`, `net.ipv4.ip_forward: 1`; khởi động xóa default route do Docker cấp.
- [ ] 6 mạng link/LAN có `com.docker.network.bridge.gateway_mode_ipv4: nat-unprotected`.
- [ ] h1/h2/srv3 có `NET_ADMIN`, thay default route qua router LAN tương ứng; không nối mgmt. netauto chỉ nối mgmt; SSH cả 3 router thành công.
- [ ] Mount trang `web/index.html` có `Nhóm 0850` cho srv3; mật khẩu chỉ truyền qua NET_PASS. Không mount volume lưu cấu hình FRR của R1 (đảm bảo D2 recreate làm mất cấu hình).
- [ ] Chạy `docker compose config` để tự kiểm tra (không ghi/chụp nội dung secret), xác nhận lab và chuyển giao cho Hiển/Khiêm.

**Minh chứng A (trang 4):**

| File gợi ý | Output cần thấy |
|---|---|
| A01_compose_ps.png | `docker compose ps` – 7 service chạy |
| A02_network_ls.png | `docker network ls` – 7 mạng của project |
| A03_h1_route.png | `docker compose exec h1 ip route` – default qua 10.108.150.1 |
| A04_r1_route.png | `docker compose exec r1 ip route` – không có default |
| A05_ssh.png (bổ sung) | SSH từ netauto tới 3 router, hostname đúng |

**D1 – Đứt L13 (chỉ sau G03):**
- [ ] Kiểm tra baseline, lưu backup trước thao tác thay đổi cấu hình nếu có; ghi traceroute h1 → srv3 trước sự cố.
- [ ] Ping liên tục h1 → srv3 (`10.108.150.138`) với chu kỳ 1 giây. Ghi `date +%T` ngay trước sự cố; theo dõi neighbor trên R1.
- [ ] Kiểm tra tên thực tế với `docker compose ps` và `docker network ls`, rồi disconnect R1 khỏi L13: `docker network disconnect da3-0850_l13 da3-0850-r1-1` (tên mặc định dự kiến).
- [ ] Ghi thời điểm phát hiện neighbor mất, số `icmp_seq` bị thiếu, traceroute sau sự cố và output `verify.py` (FAIL đúng mục, giải thích dịch vụ vẫn chạy qua R2).
- [ ] Khôi phục kết nối L13 với IP tĩnh đúng (ví dụ `docker network connect --ip 10.8.50.9 da3-0850_l13 da3-0850-r1-1`); nếu cần tái dựng router thì phối hợp Hiển triển khai lại theo workflow backup → deploy → verify --save.
- [ ] Kiểm tra baseline PASS và kết nối end-to-end trước bàn giao cho Hiển làm D2; nếu chưa PASS thì không bắt đầu D2.

Minh chứng D1: `D1_01_before_trace`, `D1_02_disconnect_time`, `D1_03_neighbor`, `D1_04_ping`, `D1_05_after_trace`, `D1_06_verify_fail`, `D1_07_restored_pass` (PNG hoặc log). Giữ đầy đủ mốc thời gian và chuỗi ping để tính số liệu.

### 5.2. Hiển – 24120179 (B, D2)

**Phần B:**
- [ ] `scripts/inventory.yaml`: đầy đủ hostname, mgmt, loopback, LAN và link của từng router. Chốt schema với Khiêm ngay B01.
- [ ] Template Jinja2: cấu hình `interface lo`, OSPF area 0, router ID bằng loopback; quảng bá các link, LAN và loopback, không chạy trên mgmt.
- [ ] `scripts/deploy.py --dry-run`: chỉ in config, không thay đổi router.
- [ ] Deploy thật qua SSH/Netmiko tới cả ba router, không lưu cấu hình; nếu bất kỳ dòng phản hồi bắt đầu `%` thì in `[FAIL]` kèm dòng lỗi và thoát khác 0.
- [ ] Bảo đảm chạy lại hai lần liên tiếp không lỗi; Khiêm chạy backup trước từng lần deploy thật. Dùng inventory, không hard-code địa chỉ.
- [ ] Chủ động kiểm tra nhánh xử lý lỗi `%` bằng test an toàn (ví dụ mock output hoặc lab tách biệt); nếu thử thật phải backup, không lưu lỗi và phục hồi trước khi tích hợp.
- [ ] Chụp `show running-config` cả ba router và bàn giao trạng thái cho Khiêm kiểm tra/lưu.

**Minh chứng B (trang 4–5):**

| File gợi ý | Output cần thấy |
|---|---|
| B01_dry_run.png | Config render đúng cả 3 router |
| B02_deploy_first.png | Deploy lần 1 không lỗi |
| B03_deploy_second.png | Deploy lần 2 không lỗi |
| B04_r1_running.png, B05_r2_running.png, B06_r3_running.png | Running-config từng router, hostname/loopback/OSPF đúng |
| B07_error_handling.png (bổ sung) | Dòng `%` dẫn tới [FAIL] và exit khác 0 |

**D2 – Tái triển khai R1 (chỉ sau D1 đã phục hồi):**
- [ ] Kiểm tra baseline, backup trước thay đổi; ghi thời điểm sự cố, chạy `docker compose up -d --force-recreate --no-deps r1`.
- [ ] Chờ R1/SSH sẵn sàng; `show running-config` chứng minh R1 không còn `router ospf` trước deploy.
- [ ] Chạy workflow tự động: backup trước deploy (bản backup sau recreate không thay thế bản trước sự cố), `deploy.py` rồi `verify.py --save` đến `RESULT: PASS`. Ghi riêng thời điểm bắt đầu quy trình tự động và thời điểm PASS; nếu đo thêm deploy→PASS, ghi rõ cách tính, không trộn hai mốc.
- [ ] Kiểm tra end-to-end và bàn giao lại cho Khiêm. Không dùng bản backup để thay cho deploy từ inventory/template vì D2 yêu cầu tái triển khai.
- [ ] Để có đủ các đại lượng phần D, theo dõi thêm neighbor R1 (ghi rõ nếu R1 đang không truy cập được) và ping liên tục h1 → srv3 trong quá trình recreate; đánh dấu thiếu số liệu nếu không đo được.

Minh chứng D2: `D2_01_before_recreate`, `D2_02_recreate_time`, `D2_03_r1_no_ospf`, `D2_04_deploy`, `D2_05_verify_save_pass`, `D2_06_end_to_end` và log thời gian/ping/neighbor.

### 5.3. Khiêm – 24120342 (C, D3)

**Phần C – có thể bắt đầu viết script khi B01 bàn giao, chưa cần đợi mô hình chạy:**
- [ ] `scripts/backup.py`: kết nối từng router bằng inventory, lấy `show running-config`, lưu `scripts/backups/<hostname>-<thời gian>.cfg`; tránh ghi đè, kiểm tra lỗi, không lưu/chia sẻ mật khẩu. Backup trước mỗi lần thay đổi cấu hình.
- [ ] `scripts/verify.py`: kiểm tra hostname khớp inventory; OSPF neighbor Full đúng router ID của những router có chung link (không chỉ đếm số lượng); route OSPF tới loopback và LAN của hai router còn lại.
- [ ] Mỗi kiểm tra in `[PASS]`/`[FAIL]`; retry đủ thời gian hội tụ khoảng 40 giây theo đề; cuối cùng `RESULT: PASS`/`RESULT: FAIL`, exit code 0/1 tương ứng.
- [ ] `--save` chỉ lưu cấu hình cả ba router khi toàn bộ kết quả PASS; khi FAIL không lưu router nào. Xác nhận bằng kiểm thử an toàn; không coi việc không lưu là tự hoàn tác.
- [ ] Chạy verify --save sau deploy thành công; kiểm tra file backup đủ ba router, đúng timestamp/hostname.
- [ ] Chạy ba lệnh đầu-cuối tại thư mục dự án trên laptop:

```bash
docker compose exec h1 ping -c 3 10.108.150.74
docker compose exec h1 wget -qO- http://10.108.150.138
docker compose exec h1 traceroute -n 10.108.150.138
```

- [ ] Giải thích traceroute theo đường đi thật, không điền trước số hop giả định.
- [ ] Ca cố ý sai: lưu bản inventory đúng, đổi một giá trị (ví dụ LAN R3) chỉ trong inventory rồi chạy verify; phải FAIL đúng mục, exit 1. Không deploy inventory sai. Khôi phục inventory và chạy verify lại đến PASS. Kiểm tra exit code ngay sau lệnh (`echo $?` trong bash, `$LASTEXITCODE` trong PowerShell, tùy nơi chạy).

**Minh chứng C (trang 5):**

| File gợi ý | Output cần thấy |
|---|---|
| C01_backup_list.png | Danh sách file backup đúng hostname và timestamp |
| C02_verify_save_pass.png | Từng mục PASS, RESULT: PASS, lưu cấu hình, exit 0 |
| C03_inventory_wrong.png | Giá trị inventory được sửa có chủ đích |
| C04_verify_fail_exit1.png | FAIL đúng mục, RESULT: FAIL, exit 1 |
| C05_inventory_restored.png | Inventory đúng trở lại, verify PASS |
| C06_ping_h2.png | h1 ping h2 |
| C07_web_srv3.png | Trang web hiển thị Nhóm 0850 |
| C08_traceroute.png | Traceroute h1 → srv3; kèm giải thích trong báo cáo |

**D3 – Control plane R2 bị treo (chỉ sau D2 PASS):**
- [ ] Ping liên tục h1 → h2 (`10.108.150.74`) qua R2; ghi trạng thái neighbor ban đầu. Ghi `date +%T` ngay trước `docker pause da3-0850-r2-1` (xác nhận tên thật trước khi chạy).
- [ ] Theo dõi `show ip ospf neighbor` trên R1; ghi thời gian từ lúc pause đến khi R1 phát hiện neighbor R2 mất. Theo dõi ping để biết còn thông bao lâu sau pause, số gói mất, và khi nào thông lại.
- [ ] Ghi mốc unpause, chạy `docker unpause da3-0850-r2-1`, theo dõi ping và OSPF hội tụ; verify lại đến PASS. Nếu cần thay đổi cấu hình, backup trước rồi dùng workflow chung.
- [ ] Giải thích control plane FRR bị dừng nhưng kernel có thể vẫn chuyển tiếp theo FIB đã có; không mặc định ping chắc chắn mất ngay khi pause. So sánh cơ chế phát hiện D1 và D3 dựa trên số liệu thực tế (trạng thái link so với mất hello/dead timer, kiểm chứng bằng quan sát).
- [ ] Tổng hợp bảng đo của Kha, Hiển và Khiêm; ghi rõ trường nào không áp dụng hoặc không quan sát được, không suy đoán số liệu.

Minh chứng D3: `D3_01_ping_before`, `D3_02_pause_time`, `D3_03_neighbor`, `D3_04_ping_during`, `D3_05_unpause_time`, `D3_06_ping_after`, `D3_07_verify_pass` và log thời gian.

## 6. Tiến độ theo ngày và các điểm bàn giao

| Ngày (đề xuất) | Kha | Hiển | Khiêm | Mốc hoàn thành |
|---|---|---|---|---|
| 11/12 – Ngày 1 | A01, bắt đầu A02 | B01, bắt đầu B02 | Thống nhất schema, bắt đầu C01/C02 | G01, schema và IP chốt |
| 12/12 – Ngày 2 | A02–A04 | B02–B03, dry-run | C01–C02, tiếp tục C03 | Lab SSH OK; script sẵn sàng tích hợp |
| 13/12 – Ngày 3 | Hỗ trợ lỗi môi trường, kiểm tra lab | B04 | C03–C05, backup và nghiệm thu | Baseline PASS, phần A–C hoàn tất |
| 14/12 – Ngày 4 | D1 (09:00–12:00) | D2 (12:00–16:00) | D3 (16:00–20:00) | D1 → D2 → D3, phục hồi giữa các ca |
| 15/12 – Ngày 5 | R01 | R02, R04 | R03 | Báo cáo PDF nháp + README |
| 16/12 – Ngày 6 | G04, R05 | G04, sửa báo cáo | G04, kiểm thử cuối | 15:00 nghiệm thu; 18:00 chốt ZIP |

Các khung giờ là hạn tối đa/khung phối hợp, không yêu cầu làm liên tục toàn bộ thời gian. Nếu một mốc bị trễ, báo ngay cho nhóm, cập nhật lịch các nhiệm vụ phụ thuộc; không chạy sự cố khi baseline chưa khỏe. Nếu chưa có bộ lab hoặc quyền truy cập máy Docker thì G01/A01 là điểm chặn, không thể xác nhận phần chạy thật trước khi có môi trường.

### 6.1. Sơ đồ phụ thuộc (Mermaid)

```mermaid
flowchart TD
    G1[G01: Chốt IP, schema, repo] --> A[A01-A04: Kha dựng lab]
    G1 --> B1[B01: Hiển bàn giao inventory]
    B1 --> B[B02-B03: Template và deploy]
    B1 --> C1[C01: Khiêm viết backup]
    B1 --> C2[C02-C03: Khiêm viết verify]
    A --> G2[G02: SSH và backup ban đầu]
    B --> G2
    C1 --> G2
    G2 --> B4[B04: Deploy hai lần, backup mỗi lần]
    B4 --> C4[C04: Verify PASS rồi save, end-to-end]
    C2 --> C4
    C4 --> C5[C05: Inventory sai, FAIL, hoàn nguyên PASS]
    C5 --> G3[G03: Baseline khỏe]
    G3 --> D1[D1: Kha - đứt L13]
    D1 --> P1[Khôi phục và verify PASS]
    P1 --> D2[D2: Hiển - recreate R1]
    D2 --> P2[Verify --save PASS]
    P2 --> D3[D3: Khiêm - pause R2]
    D3 --> P3[Unpause và verify PASS]
    D1 --> R1[R01: A và D1]
    D2 --> R2[R02: B và D2]
    P3 --> R3[R03: C, D3 và bảng đo]
    R1 --> R4[R04: Hiển tổng hợp PDF và README]
    R2 --> R4
    R3 --> R4
    R4 --> G4[G04: Clean run và vấn đáp thử]
    G4 --> R5[R05: Kha đóng gói, cả nhóm duyệt]
```

### 6.2. Những công việc không cần chờ Kha dựng xong lab

Sau G01/B01, Hiển viết inventory/template/deploy dry-run; Khiêm viết backup/verify, dùng dữ liệu mẫu hoặc mock để kiểm tra parsing, exit code và điều kiện save. Có thể chuẩn bị khung báo cáo và checklist trước. Chỉ các thử nghiệm SSH thật, deploy thật, backup thật, end-to-end và D1–D3 mới cần mô hình thực tế. Không coi mock/dry-run là minh chứng thay thế cho kiểm thử thật bắt buộc.

## 7. Quy trình đo Phần D (theo trang 5–6)

Ghi thời gian bằng `date +%T` trên laptop ngay trước lệnh gây sự cố (dùng shell Linux/macOS hoặc shell tương thích có `date`). Đồng bộ cách lấy thời gian trong các ca; giữ log gốc. Ba đại lượng không được gộp thành một thời gian hội tụ:

1. Thời gian phát hiện = mốc router quan sát thay đổi − mốc gây sự cố. Nếu không thể quan sát R1 trong lúc recreate thì ghi giới hạn quan sát, không biến thời gian khởi động thành thời gian phát hiện.
2. Thời gian mất kết nối = số gói ping mất tính từ `icmp_seq` thiếu, chu kỳ mặc định 1 giây nên xấp xỉ số giây mất kết nối.
3. Thời gian khôi phục bằng tự động hóa = từ lệnh đầu tiên của quy trình tự động đến `RESULT: PASS`. Nếu D1/D3 chỉ khôi phục link/unpause và không chạy quy trình tự động để phục hồi, ghi N/A kèm lý do; nếu có quy trình tự động thực tế, ghi mốc và thời gian đo riêng. Không dùng thời gian ping thông lại thay thế.

| Thử nghiệm | Giờ gây sự cố | Giờ phát hiện | Phát hiện (s) | Gói ping mất / xấp xỉ giây | Bắt đầu tự động hóa → PASS | Khôi phục tự động (s) | Ghi chú |
|---|---|---|---|---|---|---|---|
| D1 – Kha | Chưa đo | Chưa đo | Chưa đo | Chưa đo | Chưa đo / N/A nếu không áp dụng | Chưa đo / N/A | Traceroute trước/sau; verify FAIL, đường dự phòng |
| D2 – Hiển | Chưa đo | Chưa đo | Chưa đo | Chưa đo | Chưa đo | Chưa đo | R1 mất OSPF, deploy từ inventory |
| D3 – Khiêm | Chưa đo | Chưa đo | Chưa đo | Chưa đo | Chưa đo / N/A nếu không áp dụng | Chưa đo / N/A | Ping còn thông sau pause, thời điểm unpause/thông lại |

D3 bổ sung: giờ pause, giờ unpause, khoảng ping còn thông sau pause, số giây/gói mất, thời gian từ unpause đến ping thông lại (nếu ping không hề mất, ghi rõ điều đó). Cuối D so sánh D1/D3 bằng số liệu thật và giải thích cơ chế phát hiện.

## 8. Cấu trúc bàn giao và quản lý minh chứng

```text
DA3-0850/
├── compose.yaml                       # Kha
├── router/                            # Kha, dùng bộ lab
├── netauto/                           # Kha, dùng bộ lab
├── web/
│   └── index.html                     # Kha
├── scripts/
│   ├── inventory.yaml                 # Hiển
│   ├── templates/                     # Hiển (tên thư mục đề xuất)
│   ├── deploy.py                      # Hiển
│   ├── verify.py                      # Khiêm
│   ├── backup.py                      # Khiêm
│   └── backups/                       # Khiêm (rà soát secret)
├── README.md                          # Cả nhóm, Hiển tổng hợp
├── Bao_cao_DA3_0850.pdf                # Hiển tổng hợp
└── TASK_ASSIGNMENT_DA3_0850.md          # Kế hoạch nội bộ (không bắt buộc trong ZIP)
```

Vị trí `devices.py` và file hỗ trợ giữ theo cấu trúc thực tế bộ lab/đường dẫn import đã thống nhất; không bỏ sót dependency khi đóng gói. Thư mục minh chứng làm việc đề xuất `docs/evidence/kha/`, `docs/evidence/hien/`, `docs/evidence/khiem/`; mỗi người gửi hình/log và đoạn giải thích của mình để tổng hợp PDF. Không cần đưa tất cả ảnh thô vào ZIP nếu PDF đã có đủ bằng chứng và đề không yêu cầu riêng; giữ ảnh/log gốc trong repo private hoặc thư mục chia sẻ an toàn. Đề này không ghi giới hạn dung lượng file nén, nên không tự áp đặt giới hạn bắt buộc.

### 8.1. Quy trình README phải chạy lại được

- Yêu cầu môi trường, cách lấy bộ lab (nếu cần), cách thiết lập NET_PASS mà không ghi mật khẩu.
- Dựng mô hình từ trạng thái `docker compose down`; kiểm tra service, network, route và SSH.
- Chạy `backup.py` → `deploy.py` → `verify.py` → `verify.py --save` chỉ khi PASS. Backup trước mỗi lần thay đổi; README phải ghi chính xác lệnh/path thực tế chạy qua netauto sau khi tích hợp.
- Ba lệnh kiểm tra đầu-cuối với IP nhóm ở mục 5.3; cách thực hiện ca cố ý sai và hoàn nguyên; hướng dẫn D1, D2, D3 theo đúng thứ tự và cách phục hồi giữa các ca.

### 8.2. Báo cáo PDF (Kha tổng hợp, cả nhóm duyệt)

- [ ] Trang bìa: họ tên đầy đủ theo thông tin sinh viên xác nhận, MSSV cả ba, K=0850, X=8, Y=50.
- [ ] Bảng địa chỉ nhóm đã thay số; sơ đồ topology (khuyến nghị thêm để dễ trình bày).
- [ ] Phần A–D: giải thích ngắn và output bằng chứng thấy mã nhóm, khớp code nộp.
- [ ] Bảng số liệu D, phân biệt 3 đại lượng, so sánh D1/D3.
- [ ] Bảng phân công và tỷ lệ đóng góp thực tế, cả ba xác nhận.

## 9. Nghiệm thu trước nộp và chuẩn bị vấn đáp

| Hạng mục | Điểm theo đề | Người kiểm tra chéo | Điều kiện nghiệm thu |
|---|---:|---|---|
| A – Container | 2.5 | Hiển | 7 container, 7 mạng, hostname/IP, route đúng, không secret |
| B – Cấu hình | 2.5 | Khiêm | Inventory/template đúng, dry-run, deploy hai lần, phát hiện `%`, không lưu |
| C – Kiểm tra/sao lưu | 2.5 | Kha | Kiểm đủ mục, retry, exit code, save khi PASS, backup, ca sai, 3 lệnh end-to-end |
| D – Sự cố | 1.5 | Cả nhóm | D1–D3 đúng thứ tự, có đo thực tế, giải thích và hoàn nguyên |
| README, báo cáo | 1.0 | Cả nhóm | Clean run từ README, PDF đủ mục, minh chứng khớp code |
| Tổng | 10.0 | | |

- [ ] Trên laptop dùng vấn đáp, chạy từ `docker compose down`, dựng lại lab, backup, deploy, verify đến PASS, rồi thực hiện ba lệnh end-to-end.
- [ ] Diễn tập ca inventory sai hoặc một sự cố do người khác tạo; mỗi người biết cách khoanh vùng và khôi phục.
- [ ] Vấn đáp 10–15 phút/nhóm, mỗi thành viên trả lời ít nhất 2 câu hỏi cá nhân bất kỳ phần nào. Kha trình bày mô hình và D1; Hiển trình bày deploy/D2; Khiêm trình bày verify/backup/D3 trong buổi tập, nhưng cả ba phải hiểu toàn bộ A–D.
- [ ] Câu hỏi luyện tập: vì sao link /29 thay vì /30, router không default route, nat-unprotected; vì sao OSPF không trên mgmt, router ID, idempotency, lỗi `%`; vì sao retry, so router ID, save chỉ khi PASS, backup khác rollback; vì sao D1/D3 phát hiện khác nhau, D2 mất cấu hình khi recreate, control plane và data plane khác nhau.
- [ ] Kiểm tra tên ZIP, giải nén và kiểm tra thành phần, không có `__pycache__` hoặc file chứa mật khẩu; không xóa file cần thiết của bộ lab. Chỉ đóng gói bản đã kiểm chứng. Không ghi số liệu chưa đo vào báo cáo dưới dạng kết quả.

Lưu ý: Theo đề, không chạy được mô hình khi vấn đáp thì chỉ chấm theo báo cáo, tối đa 50% điểm phần kỹ thuật. Điểm cá nhân = điểm nhóm × hệ số vấn đáp (1.0 / 0.8 / 0.5 / 0). Phần có địa chỉ, project hoặc hostname sai mã nhóm bị 0 điểm. Vì vậy G04 là mốc bắt buộc, không bỏ qua.

## 10. Xác nhận cuối dự án (điền sau khi hoàn thành)

| Thành viên | Tỷ lệ dự kiến | Tỷ lệ thực tế | Xác nhận |
|---|---:|---:|---|
| Kha – 24120329 | 34% | ... | [ ] |
| Khiêm – 24120342 | 33% | ... | [ ] |
| Hiển – 24120179 | 33% | ... | [ ] |
| Tổng | 100% | 100% khi chốt | |

- [ ] G01: Thống nhất IP, schema và môi trường.
- [ ] G02: Backup ban đầu trước deploy.
- [ ] G03: Baseline A–C PASS trước sự cố.
- [ ] D1 → D2 → D3: Hoàn thành theo thứ tự và phục hồi giữa các ca.
- [ ] G04: Chạy lại từ đầu, tập vấn đáp.
- [ ] R05: Cả nhóm duyệt ZIP và xác nhận tỷ lệ đóng góp.
