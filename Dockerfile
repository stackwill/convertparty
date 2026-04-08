FROM python:3.12-slim

WORKDIR /opt/convertparty

ENV PATH="/opt/convertparty/build/tools/linux-x86_64/bin:${PATH}"

COPY README.md pyproject.toml ./
COPY convertparty ./convertparty
COPY build/generated/convertparty/_build_meta.py ./convertparty/_build_meta.py
COPY build/pylib ./build/pylib
COPY build/tools/linux-x86_64 ./build/tools/linux-x86_64

RUN python -m pip install --no-cache-dir .

EXPOSE 3923

CMD ["python", "-m", "convertparty.main", "--host", "0.0.0.0", "--port", "3923", "--bundle-dir", "/opt/convertparty/build/tools/linux-x86_64", "--state-dir", "/var/lib/convertparty/state"]
