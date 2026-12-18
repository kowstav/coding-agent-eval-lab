FROM gcc:13.2.0-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends g++ python3 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY starter/ /app/
