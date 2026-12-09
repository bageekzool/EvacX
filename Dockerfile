FROM node:24-bookworm-slim AS frontend-build

WORKDIR /build

COPY frontend/package.json frontend/package-lock.json ./

RUN npm ci

COPY frontend/ ./

RUN npm run build


FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV OMP_NUM_THREADS=1
ENV OPENBLAS_NUM_THREADS=1
ENV MKL_NUM_THREADS=1

COPY requirements.txt requirements-react.txt ./

RUN pip install --no-cache-dir -r requirements-react.txt

COPY . .

COPY --from=frontend-build /build/dist ./frontend/dist

EXPOSE 10000

CMD ["sh", "-c", "python -m uvicorn backend.public_main:app --host 0.0.0.0 --port ${PORT:-10000}"]
