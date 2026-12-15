FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY sutra_lens/*.py sutra_lens/SKILL.md ./sutra_lens/
RUN pip install --no-cache-dir . mcp==1.30.0 uvicorn==0.57.0
USER 65532:65532
ENTRYPOINT ["python", "-B", "-m", "sutra_lens.remote"]
