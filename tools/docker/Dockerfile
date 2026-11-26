# Minimal CP/M-86 host: builds emu2 (emu2-cpm86 fork) only.
FROM alpine:3.20
RUN apk add --no-cache build-base git
ARG EMU2_REPO=https://github.com/johnsonjh/emu2-cpm86
# pinned, so that every checkout builds with the same emulator (docs/research/cpm86-host-provenance.md)
ARG EMU2_COMMIT=c49b535c2a69686eb6c2006e30dbded468960198
RUN git init -q /src/emu2 && cd /src/emu2 && \
    git fetch -q --depth 1 ${EMU2_REPO} ${EMU2_COMMIT} && git checkout -q FETCH_HEAD && \
    git rev-parse HEAD > /EMU2_COMMIT && \
    make && install -m 755 emu2 /usr/local/bin/emu2
WORKDIR /work
