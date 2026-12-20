FROM python:3.12-slim AS builder

ENV PYTHONPATH="/install/lib/python3.12/site-packages"

WORKDIR /app

COPY requirements.txt ./

RUN python -m pip install --prefix=/install -r requirements.txt

COPY library_app ./library_app

RUN python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. library_app/proto/recommendations.proto

FROM python:3.12-slim AS runtime

WORKDIR /app

COPY --from=builder /install /usr/local

COPY --from=builder /app/library_app ./library_app

ENTRYPOINT ["python", "-m", "library_app.container_entrypoint"]

CMD ["api"]