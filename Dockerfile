# syntax=docker/dockerfile:1

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1
RUN groupadd --system lamfria \
    && useradd --system --gid lamfria --create-home --home-dir /home/lamfria lamfria
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY src/ src/
COPY datos/redes/ datos/redes/
RUN pip install '.[figuras]' && mkdir -p /work && chown lamfria:lamfria /work
USER lamfria
WORKDIR /work
ENTRYPOINT ["lamfria"]
CMD ["--help"]
