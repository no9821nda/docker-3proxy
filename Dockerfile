ARG BASE=debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979
FROM ${BASE} AS build
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential ca-certificates curl libssl-dev sqv
WORKDIR /build
COPY upstream.lock ./
COPY keys/ keys/
COPY ci/source.sh ci/verify.sh ci/
RUN mkdir archive src && sh ci/source.sh archive && \
    tar -xzf archive/3proxy-*.tar.gz --strip-components=1 -C src && \
    cd src && make -f Makefile.Linux -j2 && strip bin/3proxy

FROM ${BASE}
LABEL org.opencontainers.image.source="https://github.com/no9821nda/docker-3proxy"
RUN apt-get update && apt-get install -y --no-install-recommends libssl3t64 && \
    rm -rf /var/lib/apt/lists/*
COPY --from=build /build/src/bin/3proxy /usr/local/bin/3proxy
COPY --from=build /build/src/copying /build/src/authors /usr/share/doc/3proxy/
COPY --chmod=755 entrypoint.sh /usr/local/bin/start-proxy
USER 65532:65532
EXPOSE 27005/tcp
ENTRYPOINT ["/usr/local/bin/start-proxy"]
