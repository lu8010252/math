FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Shanghai

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY server.py /app/server.py
COPY web /app/web
# 见理互动实验（错题本里「动手拆一拆」要用的单文件课件）
COPY labs /app/labs
# 题库（约 1.6 MB）直接打进镜像，镜像自包含；compose 里仍会挂载本地 questions/ 覆盖它
COPY questions /app/questions

# pages/ 通过 docker-compose 挂载（页图几百 MB，不进镜像）
RUN mkdir -p /app/data

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/api/health').read()"

CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
