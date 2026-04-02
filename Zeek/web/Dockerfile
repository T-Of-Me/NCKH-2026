# =============================================================================
# Dockerfile - Container Web UI (Dashboard giám sát + Snort3 Rule Engine)
# Base image: python:3.12-slim - Python nhẹ, đủ chạy Flask web server
# Chức năng: Chạy Flask backend đọc log Zeek, parse Snort3 rules,
#            so khớp phát hiện tấn công, và hiển thị Dashboard trên cổng 82
# =============================================================================

FROM python:3.12-slim

# Đặt thư mục làm việc cho ứng dụng Flask
WORKDIR /app

# Copy file requirements.txt trước và cài đặt dependencies
# Tách riêng bước này để tận dụng Docker layer cache
# (chỉ cài lại khi requirements.txt thay đổi, không cài lại khi chỉ sửa code)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy toàn bộ source code ứng dụng Flask (app.py, templates/, ...)
COPY . .

# Tạo thư mục và copy file luật Snort3 vào image
RUN mkdir -p /opt/snort
COPY snort3-community.rules /opt/snort/snort3-community.rules

# Khai báo cổng mà Flask server sẽ lắng nghe
EXPOSE 82

# Khởi chạy Flask server
CMD ["python", "app.py"]
