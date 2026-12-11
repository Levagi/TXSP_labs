FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY requirements.txt requirements-docker.txt ./
RUN python -m pip install -r requirements.txt -r requirements-docker.txt
COPY library_app ./library_app
RUN python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. library_app/proto/recommendations.proto
ENTRYPOINT ["python", "-m", "library_app.container_entrypoint"]
CMD ["api"]
