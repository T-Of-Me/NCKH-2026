# =============================================================================
# Dockerfile - Container Zeek (Bắt gói tin và phân tích giao thức mạng)
# Base image: zeek/zeek:latest - Zeek Network Security Monitor chính thức
# Chức năng: Chạy Zeek ở chế độ live capture trên interface eth0,
#            phân tích traffic HTTP và ghi log định dạng TSV
# =============================================================================

FROM zeek/zeek:latest

# Cài đặt các công cụ mạng bổ sung để hỗ trợ debug và kiểm tra
RUN apt-get update && apt-get install -y \
    tcpdump \
    net-tools \
    iproute2 \
    && rm -rf /var/lib/apt/lists/*

# Tạo thư mục lưu trữ log output và script tùy chỉnh
RUN mkdir -p /opt/zeek/logs /opt/zeek/scripts

# Copy script giám sát tùy chỉnh (monitor.zeek) vào container
# Script này định nghĩa cách phân tích HTTP traffic và capture POST body
COPY scripts/ /opt/zeek/scripts/

# Đặt thư mục làm việc là thư mục log
# Zeek sẽ ghi các file log (http.log, conn.log, ...) vào thư mục này
WORKDIR /opt/zeek/logs

# Lệnh mặc định: chạy Zeek ở chế độ live capture trên interface eth0
# Lệnh này có thể bị ghi đè bởi trường "command" trong docker-compose.yml
CMD ["zeek", "-i", "eth0", "/opt/zeek/scripts/monitor.zeek"]
