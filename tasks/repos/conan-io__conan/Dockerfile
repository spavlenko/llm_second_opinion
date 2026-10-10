# conan task image: the repo at one base commit in /testbed, its requirements installed with
# the versions released before the base commit (uv --exclude-newer BASE_DATE). Conan runs
# from the source tree (PYTHONPATH), so the working tree stays clean.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir uv==0.8.13
COPY common/init-repo.sh common/submodules /opt/lso/
COPY src/ /testbed/
WORKDIR /testbed
RUN /opt/lso/init-repo.sh
ARG BASE_DATE
RUN uv pip install --system --exclude-newer "${BASE_DATE}" -r conans/requirements.txt \
    -r conans/requirements_server.txt -r conans/requirements_dev.txt
ENV PYTHONPATH=/testbed
# Last, so changing the test script does not rebuild the environment.
COPY common/run-pytest /opt/lso/run-tests
