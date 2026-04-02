##! Script giám sát lưu lượng mạng HTTP đến server RoundCube
##! Zeek chạy ở chế độ live capture trên interface eth0, chia sẻ network namespace với container RoundCube
##! Script này thực hiện: phân tích giao thức HTTP, ghi log kết nối, và capture nội dung POST body

# Nạp các module phân tích giao thức tích hợp sẵn của Zeek
# Mỗi module chịu trách nhiệm tái cấu trúc (reassemble) và phân tích một giao thức cụ thể
@load base/protocols/http       # Phân tích HTTP: trích xuất method, URI, headers, status code, user-agent
@load base/protocols/conn       # Theo dõi kết nối TCP/UDP: IP nguồn/đích, port, thời lượng, số bytes
@load base/protocols/dns        # Phân tích truy vấn DNS: tên miền được truy vấn, loại bản ghi, IP trả về
@load base/protocols/smtp       # Phân tích giao thức gửi mail SMTP: người gửi, người nhận, tiêu đề
@load base/protocols/ssl        # Phân tích bắt tay SSL/TLS: phiên bản, cipher suite, thông tin chứng chỉ
@load base/frameworks/logging   # Framework ghi log của Zeek: quản lý tạo file log, định dạng TSV, xoay vòng log
@load base/files/extract        # Trích xuất file được truyền qua mạng: nhận diện và lưu file từ HTTP/SMTP/FTP

# Bật chế độ ghi lại tất cả mật khẩu trong HTTP headers (ví dụ: Basic Authentication)
# Mặc định Zeek ẩn mật khẩu, bật lên để phục vụ phân tích bảo mật
redef HTTP::default_capture_password = T;

# =============================================================================
# MODULE TÙY CHỈNH: HTTPPostBody
# Mục đích: Capture và ghi log nội dung body của các request POST/PUT/PATCH
# Lý do: Zeek mặc định CHỈ ghi metadata HTTP (method, URI, headers, status code)
#         mà KHÔNG ghi nội dung body. Module này bổ sung khả năng đó.
# Output: File log http_post_body.log chứa nội dung POST body kèm thông tin kết nối
# =============================================================================
module HTTPPostBody;
 
export {
    # Đăng ký một Log ID mới trong hệ thống logging của Zeek
    # Cho phép tạo file log riêng biệt (http_post_body.log) thay vì ghi chung vào http.log
    redef enum Log::ID += { LOG };

    # Định nghĩa cấu trúc dữ liệu cho mỗi dòng trong file log
    # Mỗi trường có annotation &log để Zeek biết cần ghi vào file log
    type Info: record {
        ts:           time   &log;                  # Thời điểm xảy ra request (Unix timestamp)
        uid:          string &log;                  # ID duy nhất của kết nối, dùng để liên kết với conn.log và http.log
        orig_h:       addr   &log;                  # Địa chỉ IP của máy gửi request (client/attacker)
        orig_p:       port   &log;                  # Cổng nguồn của máy gửi request
        resp_h:       addr   &log;                  # Địa chỉ IP của server nhận request (RoundCube)
        resp_p:       port   &log;                  # Cổng đích của server (thường là 80)
        method:       string &log;                  # Phương thức HTTP: POST, PUT, hoặc PATCH
        uri:          string &log;                  # Đường dẫn URI mà client request đến
        host:         string &log &default="-";     # Giá trị header Host (tên miền hoặc IP)
        content_type: string &log &default="-";     # Kiểu nội dung body: application/x-www-form-urlencoded, multipart/form-data, v.v.
        post_body:    string &log &default="";      # Nội dung thực tế của POST body (giới hạn 4KB)
    };
}

# Bảng lưu trữ tạm thời dữ liệu POST body theo connection UID
# Khi một request POST bắt đầu, tạo entry mới trong bảng này
# Khi request kết thúc, ghi log và xóa entry khỏi bảng
global post_data: table[string] of Info;

# Sự kiện khởi tạo Zeek - chạy một lần duy nhất khi Zeek bắt đầu
# Tạo log stream mới với tên file output là "http_post_body"
# Zeek sẽ tự động tạo file http_post_body.log với các cột tương ứng các trường trong Info
event zeek_init()
    {
    Log::create_stream(HTTPPostBody::LOG,
        [$columns=Info, $path="http_post_body"]);
    }

# Sự kiện xảy ra khi Zeek nhận được một HTTP header
# Dùng để trích xuất giá trị Content-Type và Host từ headers của request
# Chỉ xử lý headers từ phía client (is_orig == true) và chỉ khi đang theo dõi request POST
event http_header(c: connection, is_orig: bool, name: string, value: string)
    {
    if ( is_orig && c$uid in post_data )
        {
        if ( name == "CONTENT-TYPE" )
            post_data[c$uid]$content_type = value;
        if ( name == "HOST" )
            post_data[c$uid]$host = value;
        }
    }

# Sự kiện xảy ra khi Zeek phát hiện một HTTP request mới
# Nếu method là POST, PUT hoặc PATCH → tạo record Info mới và lưu   vào bảng post_data
# để chuẩn bị capture nội dung body ở các event tiếp theo
# Đồng thời in thông tin request ra stdout để theo dõi realtime qua docker logs
event http_request(c: connection, method: string, original_URI: string,
                   unescaped_URI: string, version: string)
    {
    if ( method == "POST" || method == "PUT" || method == "PATCH" )
        {
        local info: Info;
        info$ts = network_time();
        info$uid = c$uid;
        info$orig_h = c$id$orig_h;
        info$orig_p = c$id$orig_p;
        info$resp_h = c$id$resp_h;
        info$resp_p = c$id$resp_p;
        info$method = method;
        info$uri = original_URI;
        post_data[c$uid] = info;
        }

    # In thông tin request ra console để có thể theo dõi trực tiếp bằng lệnh "docker logs zeek-monitor"
    print fmt("[HTTP Request] %s %s %s from %s:%d -> %s:%d",
              method, original_URI, version,
              c$id$orig_h, c$id$orig_p,
              c$id$resp_h, c$id$resp_p);
    }

# Sự kiện xảy ra khi Zeek nhận được một phần dữ liệu body của HTTP request
# Đây là event quan trọng nhất để đọc nội dung POST body
# Body có thể được gửi theo nhiều chunk, event này được gọi nhiều lần cho một request
# Nối các chunk lại với nhau, giới hạn tổng kích thước tối đa 4KB (4096 bytes) để tránh tràn bộ nhớ
event http_entity_data(c: connection, is_orig: bool, length: count, data: string)
    {
    if ( is_orig && c$uid in post_data )
        {
        if ( |post_data[c$uid]$post_body| < 4096 )
            post_data[c$uid]$post_body += data;
        }
    }

# Sự kiện xảy ra khi toàn bộ HTTP entity (body) đã được nhận xong
# Lúc này nội dung POST body đã hoàn chỉnh → ghi vào file log http_post_body.log
# Sau khi ghi log, xóa entry khỏi bảng post_data để giải phóng bộ nhớ
event http_end_entity(c: connection, is_orig: bool)
    {
    if ( is_orig && c$uid in post_data )
        {
        local info = post_data[c$uid];

        # Ghi toàn bộ thông tin request + POST body vào file http_post_body.log
        Log::write(HTTPPostBody::LOG, info);

        # In ra console để theo dõi realtime
        print fmt("[POST Body] %s %s from %s -> Body: %s",
                  info$method, info$uri, info$orig_h, info$post_body);

        # Xóa khỏi bảng tạm sau khi đã ghi log xong
        delete post_data[c$uid];
        }
    }

# Sự kiện xảy ra khi server trả về HTTP response
# Ghi lại mã trạng thái (status code) và lý do (reason) để theo dõi kết quả xử lý request
event http_reply(c: connection, version: string, code: count, reason: string)
    {
    print fmt("[HTTP Response] %s %d %s from %s:%d -> %s:%d",
              version, code, reason,
              c$id$resp_h, c$id$resp_p,
              c$id$orig_h, c$id$orig_p);
    }

# Sự kiện xảy ra khi có kết nối TCP mới được thiết lập
# Chỉ ghi log các kết nối liên quan đến port 80 (HTTP) để giảm nhiễu
# Thông tin gồm: IP nguồn, IP đích, port, và giao thức vận chuyển (TCP/UDP)
event new_connection(c: connection)
    {
    if ( c$id$resp_p == 80/tcp || c$id$orig_p == 80/tcp )
        print fmt("[New Connection] %s:%d -> %s:%d (%s)",
                  c$id$orig_h, c$id$orig_p,
                  c$id$resp_h, c$id$resp_p,
                  get_port_transport_proto(c$id$resp_p));
    }

# Sự kiện xảy ra khi Zeek xóa trạng thái một kết nối khỏi bộ nhớ (kết nối đã đóng hoặc hết thời gian chờ)
# Ghi lại thống kê kết nối: thời lượng (duration), tổng bytes gửi (orig_bytes), tổng bytes nhận (resp_bytes)
# Giúp phát hiện các kết nối bất thường: kéo dài quá lâu, truyền dữ liệu lớn bất thường
event connection_state_remove(c: connection)
    {
    if ( c$id$resp_p == 80/tcp || c$id$orig_p == 80/tcp )
        print fmt("[Connection Closed] %s:%d -> %s:%d duration=%.2fs orig_bytes=%d resp_bytes=%d",
                  c$id$orig_h, c$id$orig_p,
                  c$id$resp_h, c$id$resp_p,
                  interval_to_double(c$duration),
                  c$orig$size, c$resp$size);
    }
