FROM python:3.12-slim

WORKDIR /opt/convertparty

COPY README.md pyproject.toml ./
COPY convertparty ./convertparty
COPY build/tools/linux-x86_64 ./build/tools/linux-x86_64

RUN python -m pip install --no-cache-dir .

EXPOSE 3923

CMD ["python", "-m", "convertparty.main", "--host", "0.0.0.0", "--port", "3923", "--bundle-dir", "/opt/convertparty/build/tools/linux-x86_64", "--state-dir", "/var/lib/convertparty/state"]
