FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir mcp==1.30.0 uvicorn==0.57.0 opencc-python-reimplemented==0.1.7
COPY reader.py .
USER 65532:65532
ENTRYPOINT ["python","-B","reader.py"]
