ARG VERIFY=debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979
ARG BASE=alpine:3.25@sha256:4982316723c1242097cdb63f1362899011d8f95168da8a619a774453b7d9e1c1
FROM ${VERIFY} AS verify
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl sqv
WORKDIR /build
COPY upstream.lock ./
COPY keys/ keys/
COPY ci/source.sh ci/verify.sh ci/
RUN mkdir archive src && sh ci/source.sh archive && \
    tar -xzf archive/3proxy-*.tar.gz --strip-components=1 -C src

FROM ${BASE} AS runtime
RUN apk upgrade --no-cache

FROM runtime AS build
RUN apk add --no-cache build-base linux-headers openssl-dev
WORKDIR /src
COPY --from=verify /build/src/ ./
RUN make -f Makefile.Linux -j2 OPENSSL_CHECK=true WOLFSSL_CHECK=false && \
    strip bin/3proxy && readelf -d bin/3proxy | grep -F '[libssl.so.3]' && \
    readelf -d bin/3proxy | grep -F '[libcrypto.so.3]'

FROM runtime
LABEL org.opencontainers.image.source="https://github.com/no9821nda/docker-3proxy"
COPY --from=build /src/bin/3proxy /usr/local/bin/3proxy
COPY --from=build /src/copying /src/authors /usr/share/doc/3proxy/
COPY --chmod=755 entrypoint.sh /usr/local/bin/start-proxy
USER 65532:65532
EXPOSE 27005/tcp
ENTRYPOINT ["/usr/local/bin/start-proxy"]
