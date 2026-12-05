# a clean room to run the whole test suite against real git
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /regit
COPY . .
CMD ["python", "-W", "ignore", "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-v"]
