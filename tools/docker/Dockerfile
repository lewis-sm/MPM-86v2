# Minimal CP/M-86 host: builds emu2 (emu2-cpm86 fork) only.
FROM alpine:3.20
RUN apk add --no-cache build-base git
ARG EMU2_REPO=https://github.com/johnsonjh/emu2-cpm86
RUN git clone --depth 1 ${EMU2_REPO} /src/emu2 && \
    cd /src/emu2 && git rev-parse HEAD > /EMU2_COMMIT && \
    make && install -m 755 emu2 /usr/local/bin/emu2
WORKDIR /work
