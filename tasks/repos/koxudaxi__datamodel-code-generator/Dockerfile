# datamodel-code-generator task image: the repo at one base commit in /testbed, installed
# editable with every extra and the test group from its uv.lock, in /opt/venv (outside the
# working tree). The generated-code tests compare against black/isort/ruff output, so the
# locked versions matter.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git \
 && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir uv==0.8.13
COPY common/init-repo.sh common/submodules /opt/lso/
COPY src/ /testbed/
WORKDIR /testbed
RUN /opt/lso/init-repo.sh
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PATH=/opt/venv/bin:$PATH
RUN uv sync --frozen --all-extras --group test --no-cache && git status --porcelain
COPY common/run-pytest /opt/lso/run-tests
