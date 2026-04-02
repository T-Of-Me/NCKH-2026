# =============================================================================
# Flask Backend - Hệ thống giám sát mạng Zeek + Snort3 IDS
# Chức năng chính:
#   1. Đọc và parse các file log TSV từ Zeek (http.log, conn.log, http_post_body.log)
#   2. Parse bộ luật Snort3 community rules (~4017 rules)
#   3. So khớp dữ liệu log với Snort rules để phát hiện tấn công
#   4. Cung cấp REST API cho Dashboard frontend hiển thị kết quả
# =============================================================================

from flask import Flask, render_template, jsonify, request
import os
import re
import glob
import time
import json
from collections import defaultdict
from urllib.parse import unquote

app = Flask(__name__)

# Đường dẫn thư mục chứa log Zeek (bên trong Docker container, được mount từ host qua volume)
LOG_DIR = os.environ.get("ZEEK_LOG_DIR", "/opt/zeek/logs")

# Đường dẫn file luật Snort3 (được mount từ host vào container qua volume trong docker-compose.yml)
RULES_FILE = os.environ.get("SNORT_RULES_FILE", "/opt/snort/snort3-community.rules")

# =============================================================================
# BẢNG ÁNH XẠ MỨC ĐỘ NGHIÊM TRỌNG (SEVERITY) THEO CLASSTYPE CỦA SNORT
# Mỗi rule Snort có một classtype cho biết loại tấn công
# Ánh xạ classtype → mức severity: 1 = CAO (nguy hiểm), 2 = TRUNG BÌNH, 3 = THẤP
# =============================================================================
CLASSTYPE_SEVERITY = {
    # Mức CAO (severity 1): Các cuộc tấn công trực tiếp, nguy hiểm cao
    "web-application-attack": 1,    # Tấn công ứng dụng web: SQL Injection, XSS, Remote File Include
    "attempted-admin": 1,           # Cố gắng truy cập quyền quản trị viên
    "trojan-activity": 1,           # Hoạt động của trojan hoặc mã độc
    "successful-admin": 1,          # Truy cập admin thành công (có thể bị chiếm quyền)
    "shellcode-detect": 1,          # Phát hiện shellcode trong traffic (thực thi mã từ xa)
    "denial-of-service": 1,         # Tấn công từ chối dịch vụ DoS/DDoS

    # Mức TRUNG BÌNH (severity 2): Hoạt động đáng ngờ, cần theo dõi
    "attempted-user": 2,            # Cố gắng truy cập quyền người dùng
    "unsuccessful-user": 2,         # Đăng nhập người dùng thất bại
    "attempted-recon": 2,           # Dò quét thông tin hệ thống (reconnaissance)
    "bad-unknown": 2,               # Traffic không xác định nhưng có dấu hiệu bất thường
    "suspicious-login": 2,          # Đăng nhập đáng ngờ (brute-force, credential stuffing)
    "attempted-dos": 2,             # Cố gắng tấn công DoS nhưng chưa thành công
    "suspicious-filename-detect": 2,# Phát hiện tên file đáng ngờ trong traffic
    "policy-violation": 2,          # Vi phạm chính sách bảo mật
    "network-scan": 2,              # Quét mạng (port scan, host discovery)
    "misc-attack": 2,               # Các kiểu tấn công khác không phân loại rõ
    "default-login-attempt": 2,     # Thử đăng nhập bằng mật khẩu mặc định

    # Mức THẤP (severity 3): Hoạt động bình thường hoặc ít nguy hiểm
    "misc-activity": 3,             # Hoạt động mạng thông thường
    "not-suspicious": 3,            # Traffic không đáng ngờ
    "protocol-command-decode": 3,   # Giải mã lệnh giao thức (thông tin tham khảo)
    "string-detect": 3,             # Phát hiện chuỗi ký tự đặc biệt
    "unknown": 3,                   # Không xác định được loại
}

# Nhãn hiển thị cho từng mức severity trên Dashboard
SEVERITY_LABELS = {1: "HIGH", 2: "MEDIUM", 3: "LOW"}


# =============================================================================
# LỚP SnortRuleEngine
# Chịu trách nhiệm: parse file luật Snort3, lọc rules liên quan HTTP,
# và so khớp (matching) dữ liệu từ Zeek log với các rules để tạo cảnh báo (alerts)
# =============================================================================
class SnortRuleEngine:
    """Bộ xử lý luật Snort3: parse rules từ file và so khớp với dữ liệu log Zeek HTTP."""

    def __init__(self, rules_file):
        self.rules = []         # Danh sách tất cả rules đã parse
        self.http_rules = []    # Danh sách rules liên quan đến HTTP (đã lọc)
        self._parse_rules(rules_file)

    # -------------------------------------------------------------------------
    # PARSE FILE RULES
    # Đọc file snort3-community.rules, bỏ qua dòng trống và comment (#)
    # Parse từng dòng thành một dict chứa thông tin rule
    # Sau đó lọc ra các rules liên quan HTTP để tối ưu hiệu suất matching
    # -------------------------------------------------------------------------
    def _parse_rules(self, filepath):
        """Đọc và parse toàn bộ file luật Snort3 community rules."""
        if not os.path.exists(filepath):
            print(f"[CẢNH BÁO] Không tìm thấy file luật: {filepath}")
            return

        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                # Bỏ qua dòng trống và dòng comment (bắt đầu bằng #)
                if not line or line.startswith("#"):
                    continue
                rule = self._parse_single_rule(line)
                if rule:
                    self.rules.append(rule)

        # Lọc ra chỉ các rules liên quan đến giao thức HTTP
        # Giúp giảm số lượng rules cần kiểm tra khi matching (từ ~4017 xuống ~2318)
        self.http_rules = [r for r in self.rules if self._is_http_relevant(r)]
        print(f"[THÔNG TIN] Đã nạp {len(self.rules)} rules tổng cộng, {len(self.http_rules)} rules liên quan HTTP")

    # -------------------------------------------------------------------------
    # PARSE MỘT DÒNG RULE
    # Định dạng Snort3 rule:
    #   alert tcp $EXTERNAL_NET any -> $HTTP_SERVERS $HTTP_PORTS ( msg:"..."; content:"..."; sid:123; )
    # Gồm 2 phần: header (action, protocol, IP/port) và options (trong dấu ngoặc đơn)
    # -------------------------------------------------------------------------
    def _parse_single_rule(self, line):
        """Parse một dòng Snort rule thành dict chứa các thành phần."""
        # Regex tách: action (alert/drop/reject/log), protocol (tcp/udp/ip), header (IP/port), options
        match = re.match(r'^(alert|drop|reject|log)\s+(\w+)\s+(.+?)\s*\(\s*(.+)\s*\)\s*$', line)
        if not match:
            return None

        action = match.group(1)       # Hành động: alert (cảnh báo), drop (chặn), reject (từ chối)
        proto = match.group(2)        # Giao thức: tcp, udp, ip, icmp
        header = match.group(3)       # Phần header: $EXTERNAL_NET any -> $HTTP_SERVERS $HTTP_PORTS
        options_str = match.group(4)  # Phần options: msg:"..."; content:"..."; sid:123; ...

        # Khởi tạo dict chứa thông tin rule với giá trị mặc định
        rule = {
            "action": action,
            "proto": proto,
            "header": header,
            "msg": "",                  # Mô tả cảnh báo (ví dụ: "SQL Injection attempt")
            "contents": [],             # Danh sách các chuỗi content cần tìm trong traffic
            "pcres": [],                # Danh sách biểu thức chính quy PCRE bổ sung
            "sid": 0,                   # Snort Rule ID - mã định danh duy nhất cho mỗi rule
            "rev": 1,                   # Phiên bản (revision) của rule
            "classtype": "unknown",     # Phân loại tấn công (ví dụ: web-application-attack)
            "severity": 3,              # Mức nghiêm trọng (1=CAO, 2=TB, 3=THẤP)
            "service": "",              # Dịch vụ áp dụng (ví dụ: http, ftp, smtp)
            "references": [],           # Danh sách tham chiếu CVE, Bugtraq, URL
            "http_uri": False,          # Cờ: rule có modifier http_uri (chỉ so khớp trong URI)
            "http_header": False,       # Cờ: rule có modifier http_header (chỉ so khớp trong header)
            "http_client_body": False,  # Cờ: rule có modifier http_client_body (chỉ so khớp trong POST body)
            "nocase": False,            # Cờ: không phân biệt chữ hoa/thường
            "raw_line": line,           # Lưu lại dòng rule gốc để tham khảo
        }

        # Parse phần options bên trong dấu ngoặc đơn
        # Các options được phân tách bằng dấu chấm phẩy (;)
        # Cần xử lý cẩn thận vì nội dung content có thể chứa dấu chấm phẩy
        self._parse_options(options_str, rule)

        # Gán mức severity dựa trên classtype của rule
        rule["severity"] = CLASSTYPE_SEVERITY.get(rule["classtype"], 3)

        return rule

    # -------------------------------------------------------------------------
    # PARSE PHẦN OPTIONS CỦA RULE
    # Tách chuỗi options theo dấu chấm phẩy (;) nhưng phải tôn trọng dấu ngoặc kép
    # Vì nội dung content:"..." có thể chứa dấu chấm phẩy bên trong
    # Ví dụ: msg:"test; attack"; content:"SELECT"; nocase; sid:123;
    # -------------------------------------------------------------------------
    def _parse_options(self, options_str, rule):
        """Parse chuỗi options của Snort rule, tách theo dấu ; nhưng giữ nguyên nội dung trong ngoặc kép."""
        # Tách chuỗi options theo dấu ; nhưng bỏ qua ; nằm trong dấu ngoặc kép ""
        parts = []
        current = ""
        in_quotes = False
        for ch in options_str:
            if ch == '"' and (not current or current[-1] != '\\'):
                in_quotes = not in_quotes
                current += ch
            elif ch == ';' and not in_quotes:
                parts.append(current.strip())
                current = ""
            else:
                current += ch
        if current.strip():
            parts.append(current.strip())

        # Biến tạm lưu thông tin content hiện tại cùng các modifier của nó
        # Một rule có thể có nhiều content, mỗi content có modifier riêng (nocase, http_uri, ...)
        current_content_opts = {}

        for part in parts:
            part = part.strip()
            if not part:
                continue

            # Trích xuất trường msg - mô tả cảnh báo hiển thị trên Dashboard
            if part.startswith("msg:"):
                m = re.search(r'msg:\s*"([^"]*)"', part)
                if m:
                    rule["msg"] = m.group(1)

            # Trích xuất trường content - chuỗi ký tự cần tìm trong traffic
            # Mỗi khi gặp content mới, lưu content trước đó (nếu có) vào danh sách
            elif part.startswith("content:"):
                # Lưu content trước đó cùng các modifier của nó
                if current_content_opts.get("pattern"):
                    rule["contents"].append(current_content_opts.copy())
                m = re.search(r'content:\s*"([^"]*)"', part)
                if m:
                    raw = m.group(1)
                    # Chuyển đổi ký tự hex dạng |XX XX| trong Snort thành ký tự thực
                    # Ví dụ: |2F| → "/" , |0D 0A| → "\r\n"
                    pattern = self._convert_snort_content(raw)
                    current_content_opts = {
                        "pattern": pattern,         # Chuỗi đã chuyển đổi hex, dùng để so khớp
                        "raw": raw,                 # Chuỗi gốc từ rule file
                        "nocase": False,            # Mặc định phân biệt hoa/thường
                        "http_uri": False,          # Mặc định không giới hạn vùng tìm kiếm
                        "http_header": False,
                        "http_client_body": False,
                    }
                    # Kiểm tra modifier nocase được viết inline: content:"pattern",nocase;
                    if ",nocase" in part or "nocase" in part.split(","):
                        current_content_opts["nocase"] = True

            # Modifier nocase - không phân biệt chữ hoa/thường khi so khớp content
            elif part == "nocase":
                if current_content_opts.get("pattern"):
                    current_content_opts["nocase"] = True

            # Modifier http_uri - chỉ tìm content trong phần URI của HTTP request
            elif part == "http_uri":
                if current_content_opts.get("pattern"):
                    current_content_opts["http_uri"] = True
                rule["http_uri"] = True

            # Modifier http_header - chỉ tìm content trong phần headers HTTP
            elif part == "http_header":
                if current_content_opts.get("pattern"):
                    current_content_opts["http_header"] = True
                rule["http_header"] = True

            # Modifier http_client_body - chỉ tìm content trong nội dung POST body
            elif part == "http_client_body":
                if current_content_opts.get("pattern"):
                    current_content_opts["http_client_body"] = True
                rule["http_client_body"] = True

            # Trích xuất PCRE (Perl Compatible Regular Expression) - biểu thức chính quy bổ sung
            # Dùng khi content đơn giản không đủ, cần regex phức tạp hơn để phát hiện tấn công
            elif part.startswith("pcre:"):
                m = re.search(r'pcre:\s*"(.+)"', part)
                if m:
                    rule["pcres"].append(m.group(1))

            # Trích xuất SID (Snort ID) - mã định danh duy nhất cho mỗi rule
            elif part.startswith("sid:"):
                m = re.search(r'sid:\s*(\d+)', part)
                if m:
                    rule["sid"] = int(m.group(1))

            # Trích xuất revision - phiên bản cập nhật của rule
            elif part.startswith("rev:"):
                m = re.search(r'rev:\s*(\d+)', part)
                if m:
                    rule["rev"] = int(m.group(1))

            # Trích xuất classtype - phân loại kiểu tấn công
            elif part.startswith("classtype:"):
                m = re.search(r'classtype:\s*([\w-]+)', part)
                if m:
                    rule["classtype"] = m.group(1)

            # Trích xuất service - dịch vụ mà rule áp dụng (http, ftp, smtp, ...)
            elif part.startswith("service:"):
                m = re.search(r'service:\s*([\w,]+)', part)
                if m:
                    rule["service"] = m.group(1)

            # Trích xuất reference - tham chiếu đến CVE, Bugtraq, URL bên ngoài
            elif part.startswith("reference:"):
                m = re.search(r'reference:\s*(.+)', part)
                if m:
                    rule["references"].append(m.group(1).strip())

        # Lưu content cuối cùng (vì vòng lặp chỉ lưu content trước đó khi gặp content mới)
        if current_content_opts.get("pattern"):
            rule["contents"].append(current_content_opts.copy())

    # -------------------------------------------------------------------------
    # CHUYỂN ĐỔI NỘI DUNG CONTENT CHỨA MÃ HEX CỦA SNORT
    # Snort sử dụng ký hiệu |XX XX| để biểu diễn byte hex trong content
    # Ví dụ: content:"|2F|etc|2F|passwd" → "/etc/passwd"
    #         content:"|0D 0A|" → "\r\n" (ký tự xuống dòng)
    # Cần chuyển đổi để so khớp chính xác với dữ liệu thực tế trong log
    # -------------------------------------------------------------------------
    def _convert_snort_content(self, raw):
        """Chuyển đổi nội dung content Snort từ dạng hex |XX XX| sang chuỗi ký tự thực."""
        result = ""
        i = 0
        while i < len(raw):
            if raw[i] == '|':
                # Tìm dấu | đóng để xác định phạm vi mã hex
                end = raw.find('|', i + 1)
                if end != -1:
                    hex_str = raw[i+1:end].strip()
                    # Chuyển từng cặp hex (ví dụ: "2F" → 47 → "/")
                    for hx in hex_str.split():
                        try:
                            result += chr(int(hx, 16))
                        except ValueError:
                            pass
                    i = end + 1
                else:
                    result += raw[i]
                    i += 1
            else:
                result += raw[i]
                i += 1
        return result

    # -------------------------------------------------------------------------
    # LỌC RULES LIÊN QUAN ĐẾN HTTP
    # Từ ~4017 rules tổng cộng, chỉ giữ lại rules áp dụng cho giao thức HTTP
    # Tiêu chí lọc: service:http, modifier http_uri/http_client_body, $HTTP_PORTS,
    # classtype web-application, hoặc từ khóa liên quan web trong msg
    # -------------------------------------------------------------------------
    def _is_http_relevant(self, rule):
        """Kiểm tra xem rule có liên quan đến giao thức HTTP không."""
        # Kiểm tra trường service có chứa "http"
        if rule["service"] and "http" in rule["service"]:
            return True
        # Kiểm tra rule có sử dụng modifier HTTP (http_uri, http_client_body, http_header)
        if rule["http_uri"] or rule["http_client_body"] or rule["http_header"]:
            return True
        # Kiểm tra header rule có chứa biến $HTTP_PORTS hoặc $HTTP_SERVERS
        if "$HTTP_PORTS" in rule["header"] or "$HTTP_SERVERS" in rule["header"]:
            return True
        # Kiểm tra classtype liên quan đến tấn công web
        if rule["classtype"] in ("web-application-attack", "web-application-activity"):
            return True
        # Kiểm tra msg có chứa từ khóa liên quan web/HTTP
        msg_lower = rule["msg"].lower()
        if any(kw in msg_lower for kw in ("sql", "xss", "script", "traversal", "webapp",
                                            "server-webapp", "http", "web")):
            return True
        return False

    # -------------------------------------------------------------------------
    # SO KHỚP RULES VỚI DỮ LIỆU HTTP LOG
    # Đọc từng dòng trong http.log của Zeek, trích xuất các trường quan trọng
    # (URI, host, method, user-agent), rồi lần lượt so khớp với từng rule HTTP
    # Khi match → tạo alert chứa đầy đủ thông tin: SID, msg, severity, IP nguồn, chi tiết
    # -------------------------------------------------------------------------
    def match_http_log(self, rows):
        """So khớp dữ liệu http.log của Zeek với danh sách rules HTTP để tìm tấn công."""
        alerts = []
        for row in rows:
            uri = row.get("uri", "")
            host = row.get("host", "")
            method = row.get("method", "")
            user_agent = row.get("user_agent", "")
            ip = row.get("id.orig_h", "-")
            ts = row.get("ts", "-")
            status = row.get("status_code", "-")

            # Giải mã URL (URL decode) để phát hiện tấn công dùng mã hóa để lẩn tránh
            # Ví dụ: %2F%65%74%63%2F%70%61%73%73%77%64 → /etc/passwd
            uri_decoded = unquote(uri)

            # Duyệt qua tất cả rules HTTP (~2318 rules), so khớp từng rule
            for rule in self.http_rules:
                if self._match_rule(rule, uri, uri_decoded, host, user_agent, ""):
                    alerts.append({
                        "sid": rule["sid"],                                          # Mã Snort Rule ID
                        "msg": rule["msg"],                                          # Mô tả cảnh báo
                        "classtype": rule["classtype"],                              # Phân loại tấn công
                        "severity": rule["severity"],                                # Mức nghiêm trọng (1-3)
                        "severity_label": SEVERITY_LABELS.get(rule["severity"], "LOW"),  # Nhãn: HIGH/MEDIUM/LOW
                        "ip": ip,                                                    # IP nguồn của attacker
                        "time": ts,                                                  # Thời điểm xảy ra
                        "detail": f"{method} {uri}",                                 # Chi tiết request
                        "rev": rule["rev"],                                          # Phiên bản rule
                        "references": rule["references"],                            # Tham chiếu CVE/Bugtraq
                    })
                    break  # Chỉ lấy 1 alert cho mỗi dòng log để tránh trùng lặp quá nhiều

        return alerts

    # -------------------------------------------------------------------------
    # SO KHỚP RULES VỚI DỮ LIỆU POST BODY LOG
    # Tương tự match_http_log nhưng thêm nội dung POST body vào quá trình so khớp
    # Cho phép phát hiện tấn công ẩn trong nội dung POST (ví dụ: SQL injection qua form login)
    # -------------------------------------------------------------------------
    def match_post_log(self, rows):
        """So khớp dữ liệu http_post_body.log với rules để phát hiện tấn công trong POST body."""
        alerts = []
        for row in rows:
            uri = row.get("uri", "")
            body = row.get("post_body", "")
            ip = row.get("orig_h", "-")
            ts = row.get("ts", "-")
            method = row.get("method", "-")
            host = row.get("host", "")

            # Bỏ qua request không có body (không có gì để phân tích)
            if not body:
                continue

            # Giải mã URL cho cả URI và body để phát hiện tấn công dùng encoding
            uri_decoded = unquote(uri)
            body_decoded = unquote(body)

            for rule in self.http_rules:
                if self._match_rule(rule, uri, uri_decoded, host, "", body_decoded):
                    alerts.append({
                        "sid": rule["sid"],
                        "msg": rule["msg"],
                        "classtype": rule["classtype"],
                        "severity": rule["severity"],
                        "severity_label": SEVERITY_LABELS.get(rule["severity"], "LOW"),
                        "ip": ip,
                        "time": ts,
                        "detail": f"{method} {uri} | Body: {body[:200]}",   # Hiển thị tối đa 200 ký tự body
                        "rev": rule["rev"],
                        "references": rule["references"],
                    })
                    break

        return alerts

    # -------------------------------------------------------------------------
    # LOGIC SO KHỚP MỘT RULE VỚI DỮ LIỆU HTTP
    # Đây là hàm cốt lõi của engine phát hiện tấn công
    # Quy trình:
    #   1. Kiểm tra tất cả content patterns - MỖI content đều phải match
    #   2. Kiểm tra tất cả PCRE regex - MỖI regex đều phải match
    #   3. Chỉ khi TẤT CẢ content VÀ regex đều match → rule match → tạo alert
    # Modifier quyết định vùng dữ liệu tìm kiếm:
    #   - http_uri: chỉ tìm trong URI
    #   - http_client_body: chỉ tìm trong POST body
    #   - http_header: chỉ tìm trong headers (Host, User-Agent)
    #   - không có modifier: tìm trong tất cả các trường
    # -------------------------------------------------------------------------
    def _match_rule(self, rule, uri, uri_decoded, host, user_agent, body):
        """Kiểm tra xem một rule Snort có match với dữ liệu HTTP đã cho hay không."""
        # Rule không có content và không có pcre → không thể so khớp → bỏ qua
        if not rule["contents"] and not rule["pcres"]:
            return False

        # Bước 1: Kiểm tra từng chuỗi content trong rule
        # TẤT CẢ content đều phải tìm thấy trong dữ liệu (logic AND)
        for content in rule["contents"]:
            pattern = content["pattern"]
            if not pattern:
                continue

            # Xác định vùng dữ liệu cần tìm kiếm dựa trên modifier của content
            if content.get("http_uri"):
                # Modifier http_uri: chỉ tìm trong URI (cả dạng gốc và đã decode)
                search_text = uri + " " + uri_decoded
            elif content.get("http_client_body"):
                # Modifier http_client_body: chỉ tìm trong nội dung POST body
                search_text = body
            elif content.get("http_header"):
                # Modifier http_header: chỉ tìm trong headers HTTP (Host, User-Agent)
                search_text = host + " " + user_agent
            else:
                # Không có modifier: tìm trong tất cả các trường
                search_text = f"{uri} {uri_decoded} {host} {user_agent} {body}"

            # So khớp chuỗi content với dữ liệu
            if content.get("nocase"):
                # Modifier nocase: chuyển tất cả về chữ thường rồi so sánh
                if pattern.lower() not in search_text.lower():
                    return False
            else:
                # Mặc định: phân biệt chữ hoa/thường
                if pattern not in search_text:
                    return False

        # Bước 2: Kiểm tra các biểu thức chính quy PCRE (nếu có)
        # PCRE bổ sung cho content, dùng khi cần pattern phức tạp hơn chuỗi đơn giản
        # Ví dụ: pcre:"/path=(https?|ftps?|php)/i" - tìm path=http hoặc path=ftp hoặc path=php
        for pcre_str in rule["pcres"]:
            # Tách regex pattern và flags từ chuỗi PCRE dạng /pattern/flags
            m = re.match(r'^/(.+)/([imsx]*)$', pcre_str)
            if m:
                regex_pattern = m.group(1)  # Phần pattern regex
                flags_str = m.group(2)      # Phần flags: i=ignorecase, m=multiline, s=dotall
                flags = 0
                if 'i' in flags_str:
                    flags |= re.IGNORECASE
                if 'm' in flags_str:
                    flags |= re.MULTILINE
                if 's' in flags_str:
                    flags |= re.DOTALL

                search_text = f"{uri} {uri_decoded} {body}"
                try:
                    if not re.search(regex_pattern, search_text, flags):
                        return False
                except re.error:
                    pass  # Bỏ qua regex không hợp lệ

        # Tất cả content VÀ pcre đều match → rule match → trả về True để tạo alert
        return True

    # -------------------------------------------------------------------------
    # THỐNG KÊ RULES ĐÃ NẠP
    # Trả về số liệu tổng quan: tổng rules, rules HTTP, phân bố theo classtype và severity
    # Dùng hiển thị trên Dashboard ở phần "Rule Info"
    # -------------------------------------------------------------------------
    def get_rule_stats(self):
        """Lấy thống kê về bộ luật đã nạp: tổng số, phân bố theo loại và mức nghiêm trọng."""
        by_classtype = defaultdict(int)
        by_severity = defaultdict(int)
        for r in self.http_rules:
            by_classtype[r["classtype"]] += 1
            by_severity[r["severity"]] += 1
        return {
            "total_rules": len(self.rules),
            "http_rules": len(self.http_rules),
            "by_classtype": dict(by_classtype),
            "by_severity": {SEVERITY_LABELS.get(k, "?"): v for k, v in by_severity.items()},
        }


# Kh tạo ởibộ xử lý Snort rules khi ứng dụng Flask khởi động
# Parse toàn bộ file rules một lần duy nhất, lưu vào bộ nhớ để tái sử dụng
rule_engine = SnortRuleEngine(RULES_FILE)


# =============================================================================
# HÀM ĐỌC VÀ PARSE FILE LOG ZEEK (ĐỊNH DẠNG TSV)
# File log Zeek có định dạng TSV (Tab-Separated Values) với các dòng đặc biệt:
#   #separator \x09       → ký tự phân tách là TAB
#   #fields ts uid ...    → tên các cột dữ liệu
#   #types time string ...→ kiểu dữ liệu từng cột
#   1770907612.5 C1abc ...→ dữ liệu thực tế
# Hàm này đọc file, lấy tên cột từ dòng #fields, rồi parse từng dòng data thành dict
# =============================================================================
def parse_zeek_log(filepath):
    """Đọc file log Zeek định dạng TSV và chuyển thành danh sách dict Python."""
    rows = []
    fields = []
    try:
        with open(filepath, "r") as f:
            for line in f:
                line = line.rstrip("\n")
                if line.startswith("#fields"):
                    # Dòng #fields chứa tên các cột, phân tách bằng TAB
                    # Ví dụ: #fields\tts\tuid\tid.orig_h\tid.orig_p\t...
                    fields = line.split("\t")[1:]
                elif line.startswith("#"):
                    # Bỏ qua các dòng metadata khác (#separator, #types, #open, #close, ...)
                    continue
                elif fields and line.strip():
                    # Dòng dữ liệu thực tế: split theo TAB, ghép với tên cột thành dict
                    values = line.split("\t")
                    row = {}
                    for i, field in enumerate(fields):
                        val = values[i] if i < len(values) else "-"
                        # Chuyển đổi timestamp Unix (1770907612.5) thành dạng đọc được (2026-02-12 21:30:00)
                        if field == "ts" and val != "-":
                            try:
                                val = time.strftime(
                                    "%Y-%m-%d %H:%M:%S", time.localtime(float(val))
                                )
                            except (ValueError, OSError):
                                pass
                        row[field] = val
                    rows.append(row)
    except Exception as e:
        return {"error": str(e), "fields": [], "rows": []}
    return {"fields": fields, "rows": rows}


# =============================================================================
# HÀM LIỆT KÊ CÁC FILE LOG HIỆN CÓ
# Quét thư mục log, liệt kê tất cả file .log kèm thông tin: tên, kích thước,
# thời gian cập nhật, và số dòng dữ liệu (không tính dòng comment #)
# =============================================================================
def get_log_files():
    """Lấy danh sách các file log Zeek hiện có kèm thông tin metadata."""
    files = []
    for f in sorted(glob.glob(os.path.join(LOG_DIR, "*.log"))):
        name = os.path.basename(f)
        size = os.path.getsize(f)
        mtime = os.path.getmtime(f)
        mtime_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mtime))
        # Đếm số dòng dữ liệu (bỏ qua dòng comment bắt đầu bằng # và dòng trống)
        with open(f) as fh:
            count = sum(1 for line in fh if not line.startswith("#") and line.strip())
        files.append({
            "name": name,
            "size": size,
            "modified": mtime_str,
            "entries": count,
        })
    return files


# =============================================================================
# CÁC API ENDPOINT CHO DASHBOARD FRONTEND
# =============================================================================

# Trang chủ - render giao diện Dashboard HTML
@app.route("/")
def index():
    return render_template("index.html")


# API lấy danh sách file log hiện có
@app.route("/api/logs")
def api_logs():
    return jsonify(get_log_files())


# API đọc nội dung một file log cụ thể
# Có kiểm tra bảo mật: chặn path traversal (../) để không cho đọc file ngoài thư mục log
@app.route("/api/log/<filename>")
def api_log(filename):
    # Ngăn chặn tấn công path traversal: không cho phép "..", "/" hoặc "\" trong tên file
    if ".." in filename or "/" in filename or "\\" in filename:
        return jsonify({"error": "Invalid filename"}), 400
    filepath = os.path.join(LOG_DIR, filename)
    if not os.path.exists(filepath):
        return jsonify({"error": "File not found"}), 404
    data = parse_zeek_log(filepath)
    return jsonify(data)


# =============================================================================
# API THỐNG KÊ TỔNG HỢP - ENDPOINT CHÍNH CỦA DASHBOARD
# Thực hiện toàn bộ pipeline:
#   1. Đọc http.log → thống kê HTTP requests, methods, status codes, top URIs, top IPs
#   2. Đọc conn.log → thống kê tổng kết nối, phân bố dịch vụ
#   3. Đọc http_post_body.log → thống kê POST requests
#   4. So khớp dữ liệu log với Snort rules → tạo danh sách alerts
#   5. Tổng hợp alerts theo severity và category
# =============================================================================
@app.route("/api/stats")
def api_stats():
    stats = {
        "http_requests": 0,
        "total_connections": 0,
        "post_requests": 0,
        "methods": {},
        "status_codes": {},
        "top_uris": {},
        "top_ips": {},
        "services": {},
        "alerts": [],
        "alert_count": 0,
        "alerts_by_severity": {},
        "alerts_by_category": {},
        "rule_stats": rule_engine.get_rule_stats(),
    }

    alerts = []

    # --- Bước 1: Đọc và phân tích http.log ---
    http_path = os.path.join(LOG_DIR, "http.log")
    if os.path.exists(http_path):
        http_data = parse_zeek_log(http_path)
        stats["http_requests"] = len(http_data["rows"])

        # Thống kê phân bố HTTP methods (GET, POST, PUT, DELETE, ...)
        methods = {}
        # Thống kê phân bố mã trạng thái HTTP (200, 301, 404, 500, ...)
        status_codes = {}
        # Thống kê các URI được truy cập nhiều nhất
        top_uris = {}
        # Thống kê các IP nguồn truy cập nhiều nhất
        top_ips = {}

        for row in http_data["rows"]:
            m = row.get("method", "-")
            methods[m] = methods.get(m, 0) + 1
            s = row.get("status_code", "-")
            status_codes[s] = status_codes.get(s, 0) + 1
            uri = row.get("uri", "-")
            top_uris[uri] = top_uris.get(uri, 0) + 1
            ip = row.get("id.orig_h", "-")
            top_ips[ip] = top_ips.get(ip, 0) + 1

        stats["methods"] = methods
        stats["status_codes"] = status_codes
        # Chỉ lấy top 10 URI và IP truy cập nhiều nhất
        stats["top_uris"] = dict(sorted(top_uris.items(), key=lambda x: x[1], reverse=True)[:10])
        stats["top_ips"] = dict(sorted(top_ips.items(), key=lambda x: x[1], reverse=True)[:10])

        # So khớp Snort rules với dữ liệu http.log để phát hiện tấn công
        alerts += rule_engine.match_http_log(http_data["rows"])

    # --- Bước 2: Đọc và phân tích conn.log ---
    conn_path = os.path.join(LOG_DIR, "conn.log")
    if os.path.exists(conn_path):
        conn_data = parse_zeek_log(conn_path)
        stats["total_connections"] = len(conn_data["rows"])
        # Thống kê phân bố dịch vụ mạng (http, ssl, dns, ...)
        services = {}
        for row in conn_data["rows"]:
            svc = row.get("service", "-")
            services[svc] = services.get(svc, 0) + 1
        stats["services"] = services

    # --- Bước 3: Đọc http_post_body.log và so khớp Snort rules ---
    post_path = os.path.join(LOG_DIR, "http_post_body.log")
    if os.path.exists(post_path):
        post_data = parse_zeek_log(post_path)
        stats["post_requests"] = len(post_data["rows"])
        # So khớp Snort rules với POST body để phát hiện tấn công qua form data
        alerts += rule_engine.match_post_log(post_data["rows"])

    # --- Bước 4: Tổng hợp alerts theo severity và category ---
    by_severity = defaultdict(int)
    by_category = defaultdict(int)
    for a in alerts:
        by_severity[a["severity_label"]] = by_severity.get(a["severity_label"], 0) + 1
        by_category[a["classtype"]] = by_category.get(a["classtype"], 0) + 1

    # Giới hạn tối đa 100 alerts trong response để tránh response quá lớn
    stats["alerts"] = alerts[:100]
    stats["alert_count"] = len(alerts)
    stats["alerts_by_severity"] = dict(by_severity)
    stats["alerts_by_category"] = dict(by_category)

    return jsonify(stats)


# =============================================================================
# API LẤY DANH SÁCH ALERTS VỚI BỘ LỌC
# Hỗ trợ lọc theo severity (HIGH/MEDIUM/LOW) và category (classtype)
# Giới hạn tối đa 500 alerts mỗi request
# =============================================================================
@app.route("/api/alerts")
def api_alerts():
    """Lấy danh sách cảnh báo IDS đã match, hỗ trợ lọc theo mức nghiêm trọng và loại tấn công."""
    severity = request.args.get("severity", "")     # Lọc theo mức: HIGH, MEDIUM, LOW
    category = request.args.get("category", "")     # Lọc theo classtype: web-application-attack, ...
    limit = min(int(request.args.get("limit", 200)), 500)  # Giới hạn số lượng, tối đa 500

    alerts = []

    # Đọc http.log và so khớp Snort rules
    http_path = os.path.join(LOG_DIR, "http.log")
    if os.path.exists(http_path):
        http_data = parse_zeek_log(http_path)
        alerts += rule_engine.match_http_log(http_data["rows"])

    # Đọc http_post_body.log và so khớp Snort rules
    post_path = os.path.join(LOG_DIR, "http_post_body.log")
    if os.path.exists(post_path):
        post_data = parse_zeek_log(post_path)
        alerts += rule_engine.match_post_log(post_data["rows"])

    # Áp dụng bộ lọc theo severity và category nếu được chỉ định
    if severity:
        alerts = [a for a in alerts if a["severity_label"] == severity.upper()]
    if category:
        alerts = [a for a in alerts if category.lower() in a["classtype"].lower()]

    return jsonify({"alerts": alerts[:limit], "total": len(alerts)})


# API lấy thống kê bộ luật Snort đã nạp
@app.route("/api/rule_stats")
def api_rule_stats():
    """Lấy thống kê bộ luật Snort: tổng rules, rules HTTP, phân bố theo loại và mức nghiêm trọng."""
    return jsonify(rule_engine.get_rule_stats())


# Khởi chạy Flask server trên cổng 82, lắng nghe tất cả interface (0.0.0.0)
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=82, debug=False)
