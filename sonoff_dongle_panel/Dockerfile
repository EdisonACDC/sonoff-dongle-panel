FROM ghcr.io/home-assistant/base:3.23-2026.11.1

RUN apk add --no-cache nginx py3-aiohttp

COPY app /app
COPY run.sh /run.sh
RUN chmod a+x /run.sh

CMD [ "/run.sh" ]

LABEL \
    org.opencontainers.image.title="Zigbee Dongle Panel" \
    org.opencontainers.image.description="Your network Zigbee dongles in one place, with the SONOFF web console" \
    org.opencontainers.image.source="https://github.com/EdisonACDC/sonoff-dongle-panel" \
    org.opencontainers.image.licenses="MIT"
