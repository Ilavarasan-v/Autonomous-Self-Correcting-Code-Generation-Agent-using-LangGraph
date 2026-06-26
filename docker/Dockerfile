# Sandbox image used by src/sandbox.py to run generated code + tests in
# isolation, with --network none at runtime (no internet access for the
# code being tested).
#
# Build once:
#   docker build -t coding-agent-sandbox ./docker
#
# Rebuild whenever you need additional packages available to generated code
# (add them to the pip install line below).

FROM python:3.11-slim

RUN pip install --no-cache-dir pytest

WORKDIR /app
