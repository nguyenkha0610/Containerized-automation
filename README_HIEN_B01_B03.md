# B01–B03 — Hiển — Nhóm 0850

Giải nén nội dung gói ZIP vào **thư mục gốc repository** để giữ đúng cấu trúc `scripts/`, `tests/` và `docs/`. File `scripts/inventory.yaml` được giữ nguyên theo bản đang có trên `main`; các file B02–B03 được bổ sung/sửa trong gói này.

Phần này triển khai **B — Cấu hình tự động** theo đề Đồ án 3 CSC11004 (trang 4–5).

## 1. Các file

```text
scripts/
├── inventory.yaml          # Dữ liệu riêng của nhóm 0850
├── deploy.py               # Render và đẩy cấu hình OSPF
└── templates/
    └── ospf.j2             # Template cấu hình FRRouting

tests/
└── test_deploy.py          # Unit test không cần router thật
```

`inventory.yaml` dùng đúng K=0850, X=8, Y=50. Địa chỉ riêng của từng router chỉ nằm trong inventory (và các địa chỉ cố định trong `compose.yaml` do phần A quản lý), không ghi cứng trong Python hoặc Jinja2.

## 2. Cách hoạt động

1. `deploy.py` đọc `scripts/inventory.yaml`.
2. Jinja2 lấy loopback, LAN và các link của từng router để sinh cấu hình.
3. `ospf router-id` lấy từ địa chỉ loopback; `network ... area 0.0.0.0` được sinh cho loopback, LAN và từng link. Mạng mgmt không được đưa vào OSPF.
4. `--dry-run` chỉ render và in cấu hình, không mở SSH và không thay đổi router.
5. Deploy thật kết nối SSH đến cả ba router, gửi `configure terminal`, các lệnh cấu hình, rồi `end`. Nếu router trả về dòng bắt đầu bằng `%`, script in `[FAIL]` cùng dòng lỗi và trả exit code 1.
6. Khi cả ba router đều nhận cấu hình, script trả exit code 0 và **không lưu** running-config. Việc lưu chỉ thực hiện qua `verify.py --save` sau khi kiểm tra toàn mạng đạt `RESULT: PASS`.

### Vì sao dùng Netmiko `generic`

Trong `router/Dockerfile`, tài khoản `netadmin` có login shell `/usr/bin/vtysh`, tức SSH đăng nhập thẳng vào FRR CLI chứ không phải Linux shell. Vì vậy `deploy.py` dùng Netmiko `device_type="generic"` và tự gửi `configure terminal` / `end` qua `send_command_timing`. Không dùng driver `linux`, vì driver này xử lý privilege theo cơ chế Linux shell (`sudo -s`), không phù hợp với login shell `vtysh` của lab.

## 3. Kiểm tra trước khi deploy

Chạy từ thư mục gốc repository khi container đang hoạt động:

```bash
docker compose exec netauto python deploy.py --dry-run
```

Kết quả cần có ba block `r1`, `r2`, `r3`, đúng hostname và router ID; mỗi block phải có `interface lo`, `router ospf`, các network link/LAN/loopback. Không có network mgmt trong phần OSPF.

Có thể chạy unit test trên máy có Python, PyYAML và Jinja2:

```bash
python -m unittest discover -s tests -v
```

Các unit test dùng mock SSH, không kết nối router thật và không thay thế bằng chứng lab.

## 4. Deploy thật

`NET_PASS` phải được đưa vào môi trường trước khi chạy `docker compose up`; không ghi password vào file `.env`, inventory, script, README, log hoặc Git. Ví dụ PowerShell (nhập mật khẩu ẩn, chỉ giữ tạm trong phiên):

```powershell
$secure = Read-Host "Nhap NET_PASS" -AsSecureString
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
try {
    $env:NET_PASS = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
    docker compose up -d --build
}
finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    Remove-Item Env:NET_PASS -ErrorAction SilentlyContinue
}
```

Sau khi Khiêm đã tích hợp `backup.py`, chạy backup trước mỗi lần thay đổi cấu hình. Sau đó:

```bash
docker compose exec netauto python deploy.py
echo $?

docker compose exec netauto python deploy.py
echo $?
```

Trên PowerShell, kiểm tra `$LASTEXITCODE` ngay sau từng lệnh. Hai lần deploy liên tiếp phải đều trả 0 khi SSH và router hoạt động đúng. Script không tự rollback nếu một router nhận cấu hình còn router khác thất bại; khi có `[FAIL]`, không chạy `verify.py --save`, cần xem lỗi, phối hợp nhóm và kiểm tra lại trạng thái.

## 5. Bằng chứng cần lưu cho báo cáo

- **B01:** nội dung inventory hoặc output cho thấy đủ hostname, mgmt, loopback, LAN và link của ba router.
- **B02:** output `--dry-run` của cả ba router; đối chiếu router ID và các network được sinh.
- **B03:** output deploy lần 1, deploy lần 2; running-config cả ba router; ca test lỗi `%` có `[FAIL]` và exit code khác 0.

Không dùng unit test/mock hoặc dry-run thay cho output deploy thật. Chưa có bằng chứng thật thì ghi là chưa kiểm thử trên lab.

## 6. Phụ thuộc và giới hạn tích hợp

- Repo cần có `router/`, `netauto/` và `compose.yaml` từ phần A; container `netauto` phải cài các package trong `netauto/requirements.txt`.
- `backup.py` và `verify.py` thuộc phần C của Khiêm. Không tự lưu cấu hình trong `deploy.py`.
- `devices.py` được đề cho phép dùng lại từ bộ `netauto-lab`; bản này dùng trực tiếp Netmiko vì `netauto/requirements.txt` đã khai báo Netmiko. Nếu nhóm thống nhất một helper SSH chung từ bộ lab thì cần review và kiểm thử lại adapter trước khi đổi.
- Unit test xác nhận logic render, gọi lệnh và xử lý phản hồi giả lập; chỉ lab Docker + FRR mới xác nhận được SSH, parser vtysh, OSPF hội tụ và deploy lặp lại.
