# nlohmann/json task image: the repo at one base commit in /testbed, configured and built in /build.
# Built by `bench tasks build`, which supplies src/ (the base commit's files) and common/.
# It sets GCC per task from recipe.yaml.
ARG GCC=14
FROM gcc:${GCC}
COPY common/install-cmake.sh /opt/lso/
RUN /opt/lso/install-cmake.sh
COPY common/init-repo.sh common/submodules /opt/lso/
COPY src/ /testbed/
WORKDIR /testbed
RUN /opt/lso/init-repo.sh
ARG JOBS=4
# The earliest versions set up a coverage target that requires lcov; the tests do not use it.
RUN cmake -S . -B /build -DJSON_BuildTests=ON -DLCOV_PATH=/bin/true -DGENHTML_PATH=/bin/true \
 && cmake --build /build --parallel ${JOBS}
# Versions from ~3.10 clone their test data in the ctest fixture `download_test_data`; done here,
# so tests run offline. Git 2.39 (gcc:12) fails on GitHub with protocol v2, hence v0.
RUN if cmake --build /build --target help | grep -q download_test_data; then \
      git config --global protocol.version 0 \
      && cmake --build /build --target download_test_data && rm /root/.gitconfig; \
    fi
# Last, so changing the test script does not rebuild the project.
COPY common/run-tests /opt/lso/
