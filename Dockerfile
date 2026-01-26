# Base image
FROM python:3.10

# Tạo thư mục làm việc trong container
WORKDIR /app

# Copy requirements và cài thư viện
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy toàn bộ source code và database
COPY . .

# Mở cổng Flask (mặc định 5000)
EXPOSE 5000

# Chạy app
CMD ["python", "cnpm.py"]
