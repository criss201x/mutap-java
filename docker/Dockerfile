# syntax=docker/dockerfile:1
#
# MuTAP-on-ChatTester toolchain image: Temurin JDK 8 (mandatory — subjects target
# source 1.6/1.8 and JDK 25 rejects them) + pinned Maven + Python + English locale.
# The image contains ONLY the toolchain and our own code; third-party source and
# subjects are bind-mounted read-only at runtime, never baked in (see FASE_0 §3.2).
#
# TODO(reproducibility): pin the base by digest before publishing, e.g.
#   FROM eclipse-temurin:8-jdk-jammy@sha256:<digest>
FROM eclipse-temurin:8-jdk-jammy

ARG MAVEN_VERSION=3.9.9
# Optional integrity pin: set MAVEN_SHA512 to the value from
# https://archive.apache.org/dist/maven/maven-3/${MAVEN_VERSION}/binaries/*.sha512
# and uncomment the verification line below to harden the build.
ARG MAVEN_SHA512=

ENV DEBIAN_FRONTEND=noninteractive

# Locale + python + minimal tools. English locale is load-bearing: the harness's
# Maven/Surefire error parsers match English literals ("BUILD SUCCESS", "error:").
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
         locales ca-certificates curl git python3 python3-pip \
    && sed -i 's/# en_US.UTF-8 UTF-8/en_US.UTF-8 UTF-8/' /etc/locale.gen \
    && locale-gen en_US.UTF-8 \
    && rm -rf /var/lib/apt/lists/*

ENV LANG=en_US.UTF-8 \
    LC_ALL=en_US.UTF-8 \
    JAVA_TOOL_OPTIONS="-Duser.language=en -Duser.country=US"

# Maven via pinned Apache tarball (avoids apt pulling a second JDK).
RUN curl -fsSL "https://archive.apache.org/dist/maven/maven-3/${MAVEN_VERSION}/binaries/apache-maven-${MAVEN_VERSION}-bin.tar.gz" -o /tmp/mvn.tgz \
    && { [ -z "$MAVEN_SHA512" ] || echo "${MAVEN_SHA512}  /tmp/mvn.tgz" | sha512sum -c -; } \
    && tar -xzf /tmp/mvn.tgz -C /opt \
    && ln -s "/opt/apache-maven-${MAVEN_VERSION}/bin/mvn" /usr/local/bin/mvn \
    && rm /tmp/mvn.tgz \
    && mvn -version

# Python deps for the orchestrator / reused harness.
COPY requirements.txt /opt/mutap/requirements.txt
RUN pip3 install --no-cache-dir -r /opt/mutap/requirements.txt

# Our own code (licensed by us — fine to bake). Third-party is NOT copied here.
COPY mutap_java/ /opt/mutap/mutap_java/
COPY docker/entrypoint.sh docker/bootstrap.sh docker/strip_evosuite.py /opt/mutap/docker/
RUN chmod +x /opt/mutap/docker/*.sh /opt/mutap/docker/*.py

# Our own Java tools (mutap_java/java_tools/, NOT ChatTester's Java_Analyzer --
# see FASE_2_MUTANTES.md D2.1 / FASE_3_REPARACION.md D3.1), built as one
# self-contained fat jar (javatools.jar) at image-build time (network access to
# Maven Central available here; the resulting jar needs neither Maven nor the
# m2-cache volume at runtime). Several tool classes share this one jar.
RUN mvn -f /opt/mutap/mutap_java/java_tools/pom.xml -q package \
    && test -f /opt/mutap/mutap_java/java_tools/target/javatools.jar

WORKDIR /opt/mutap
ENTRYPOINT ["/opt/mutap/docker/entrypoint.sh"]
CMD ["help"]
