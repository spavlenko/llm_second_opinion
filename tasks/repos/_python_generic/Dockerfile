# Generic Python task image for 2026 SWE-rebench repos without a custom recipe.
# Installs the repo editable in /opt/venv with uv (pinned to BASE_DATE when no lockfile exists)
# and uses /opt/lso/run-tests (common/run-pytest).
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git build-essential \
 && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir uv==0.8.13
COPY common/init-repo.sh common/submodules common/install-python-generic.sh /opt/lso/
COPY src/ /testbed/
WORKDIR /testbed
RUN /opt/lso/init-repo.sh
ARG BASE_DATE
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PATH=/opt/venv/bin:$PATH
RUN /opt/lso/install-python-generic.sh "${BASE_DATE}"
COPY common/run-pytest /opt/lso/run-tests
