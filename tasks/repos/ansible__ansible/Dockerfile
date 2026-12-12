# ansible/ansible SWE-bench Pro task image: Python 3.12 + pinned Ansible runtime & unit-test deps.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git build-essential libffi-dev libssl-dev \
 && rm -rf /var/lib/apt/lists/* && pip install --no-cache-dir uv==0.8.13
COPY common/init-repo.sh common/submodules /opt/lso/
COPY src/ /testbed/
WORKDIR /testbed
RUN /opt/lso/init-repo.sh
ARG BASE_DATE
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PATH=/opt/venv/bin:$PATH PYTHONPATH=/testbed/lib:/testbed/test/lib
RUN uv venv /opt/venv --python 3.12 \
 && uv pip install --python /opt/venv/bin/python --no-cache --exclude-newer "${BASE_DATE}" \
    -r requirements.txt \
    $([ -f test/lib/ansible_test/_data/requirements/units.txt ] && echo "-r test/lib/ansible_test/_data/requirements/units.txt") \
    $([ -f test/units/requirements.txt ] && echo "-r test/units/requirements.txt") \
    pytest pytest-mock pytest-xdist mock passlib pexpect \
 && git status --porcelain
COPY common/run-pytest /opt/lso/run-tests
