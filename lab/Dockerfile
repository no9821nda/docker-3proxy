ARG ALPINE=alpine@sha256:4982316723c1242097cdb63f1362899011d8f95168da8a619a774453b7d9e1c1
FROM debian:trixie-slim@sha256:faa19aad47c2bab02ff384beff2e98af8a452d6a089015a639b502e123d48979 AS verify
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl sqv
WORKDIR /work
COPY upstream.lock ./
COPY keys/ keys/
COPY ci/source.sh ci/verify.sh ci/
RUN mkdir archive src && sh ci/source.sh archive && tar xzf archive/*.tar.gz --strip-components=1 -C src

FROM ${ALPINE} AS build
RUN apk upgrade --no-cache && apk add --no-cache build-base linux-headers openssl-dev
WORKDIR /src
COPY --from=verify /work/src/ ./
COPY lab/start.c /start.c
ARG TLS=true
RUN make -j2 -f Makefile.Linux OPENSSL_CHECK=$TLS WOLFSSL_CHECK=false && \
    strip bin/3proxy && readelf -d bin/3proxy && \
    mkdir -p /out/usr/local/bin /out/usr/share/doc/3proxy /minimal/lib /minimal/etc && \
    cp bin/3proxy /out/usr/local/bin/ && cp copying authors /out/usr/share/doc/3proxy/ && \
    cc -Os -s -o /minimal/start /start.c && \
    cp -L /lib/ld-musl-x86_64.so.1 /minimal/lib/ && \
    ln -s ld-musl-x86_64.so.1 /minimal/lib/libc.musl-x86_64.so.1 && \
    if [ "$TLS" = true ]; then cp -L /usr/lib/libssl.so.3 /usr/lib/libcrypto.so.3 /minimal/lib/ && \
    cp -a /etc/ssl /minimal/etc/; fi

FROM ${ALPINE} AS alpine
RUN apk upgrade --no-cache
COPY --from=build /out/ /
COPY --chmod=755 entrypoint.sh /start
USER 65532:65532
EXPOSE 27005/tcp
ENTRYPOINT ["/start"]

FROM scratch AS minimal
COPY --from=build /out/ /
COPY --from=build /minimal/ /
USER 65532:65532
EXPOSE 27005/tcp
ENTRYPOINT ["/start"]
