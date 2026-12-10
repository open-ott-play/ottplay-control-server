FROM python:3.15.3-slim-trixie@sha256:fd698d23392d9b50163cb9b688dd99d3efeffbbfcc652804bbdf881ded8bb377
RUN nice -n 10 apt-get update && nice -n 10 apt-get upgrade -y \
    && nice -n 10 apt-get install -y --no-install-recommends adb ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --require-hashes --only-binary=:all: -r /tmp/requirements.txt \
    && rm /tmp/requirements.txt
# Runtime does not install Python packages. Keep the qualified wheel but remove
# the package installer from the deployed environment.
RUN --network=none python3 -m pip uninstall -y pip
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/root
ENTRYPOINT ["adb"]
CMD ["-L", "tcp:5037", "nodaemon", "server"]
HEALTHCHECK NONE
