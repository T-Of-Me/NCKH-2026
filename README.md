# Hệ thống IDS — Giám sát tấn công Roundcube Webmail 1.4.3

**Tác giả:** Phan Thanh Tùng  
**Loại:** Nghiên cứu khoa học (NCKH)

---

## Giới thiệu
![alt text](image.png)
Hệ thống phát hiện xâm nhập (IDS) được xây dựng để giám sát, thu thập, phân tích và phát hiện các tấn công mạng nhắm vào Roundcube Webmail 1.4.3. Toàn bộ triển khai trên Docker với 3 lớp phát hiện kết hợp.

---

## Kiến trúc

```
[Roundcube 1.4.3] → [Zeek (thu thập packet)] → [Snort3 + Rule matching] → [Dashboard :82]
```

| Thành phần | Công nghệ | Cổng |
|---|---|---|
| Roundcube Mail Server | PHP 7.4 + Nginx + MySQL + Postfix + Dovecot | 81, 25, 587, 143, 993 |
| Zeek IDS | Zeek + custom scripts | — |
| Zeek Web Dashboard | Flask + Chart.js + Snort3 | 82 |
| Log Analyzer (`an-logs/`) | Python CLI | — |
| Exploit Scripts | Python | — |

---

## Khởi chạy

```bash
# Khởi động Roundcube mail server
cd RoundCube_1.4.3
docker compose up -d

# Khởi động Zeek IDS + Dashboard
cd Zeek
docker compose up -d
```

- Webmail: `http://localhost:81/webmail`
- IDS Dashboard: `http://localhost:82`

---

## Cấu trúc thư mục

```
NCKH/
├── RoundCube_1.4.3/   # Mail server mục tiêu (Docker)
├── Zeek/              # Zeek IDS + Web dashboard + Snort3 rules
├── exploit/           # Script khai thác phục vụ thực nghiệm
├── BaoCao_HeThong_IDS.md  # Báo cáo chi tiết hệ thống
└── generate_report.py # Script sinh báo cáo tự động
```

---

## Lưu ý

Hệ thống được xây dựng phục vụ mục đích **nghiên cứu và thực nghiệm** trong môi trường kiểm soát. Không sử dụng cho mục đích tấn công thực tế.
