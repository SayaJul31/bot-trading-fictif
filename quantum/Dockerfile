FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir websockets requests
COPY . .
ENV QA_DATA=/data
VOLUME /data
CMD ["python", "-u", "run_qa.py"]
