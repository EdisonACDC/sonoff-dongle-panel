FROM ghcr.io/home-assistant/base:3.23-2026.11.1

RUN apk add --no-cache nginx py3-aiohttp py3-cryptography

COPY app /app
COPY run.sh /run.sh
RUN chmod a+x /run.sh

CMD [ "/run.sh" ]

ARG BUILD_VERSION=local
LABEL \
    io.hass.version="${BUILD_VERSION}" \
    org.opencontainers.image.version="${BUILD_VERSION}" \
    org.opencontainers.image.title="Zigbee Dongle Panel" \
    org.opencontainers.image.description="Your network Zigbee dongles in one place, with the SONOFF and SMLIGHT web consoles" \
    org.opencontainers.image.source="https://github.com/EdisonACDC/sonoff-dongle-panel" \
    org.opencontainers.image.licenses="LicenseRef-Proprietary"
