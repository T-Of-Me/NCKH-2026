# Nâng từ Alpine 3.16 lên 3.18 để có ClamAV mới hơn
FROM alpine:3.18
LABEL maintainer="jeff@ressourcenkonflikt.de"
LABEL vendor="https://github.com/jeboehm/docker-mailserver"
LABEL de.ressourcenkonflikt.docker-mailserver.autoheal="true"

ENV FILTER_VIRUS=true

RUN apk --no-cache add \
    clamav-daemon \
    clamav-libunrar \
    bash && \
    rm -rf /var/log/clamav && \
    mkdir -p /var/lib/clamav && \
    chown -R clamav:clamav /var/lib/clamav

COPY rootfs/ /

# Tạo startup script để update database khi container chạy
RUN echo '#!/bin/bash' > /usr/local/bin/start-clamav.sh && \
    echo 'echo "Updating ClamAV database..."' >> /usr/local/bin/start-clamav.sh && \
    echo 'freshclam -d &' >> /usr/local/bin/start-clamav.sh && \
    echo 'sleep 30' >> /usr/local/bin/start-clamav.sh && \
    echo 'echo "Starting ClamAV daemon..."' >> /usr/local/bin/start-clamav.sh && \
    echo 'exec clamd --foreground=true' >> /usr/local/bin/start-clamav.sh && \
    chmod +x /usr/local/bin/start-clamav.sh

EXPOSE 3310

USER clamav

VOLUME ["/var/lib/clamav"]

HEALTHCHECK CMD clamdcheck.sh

CMD ["/usr/local/bin/start-clamav.sh"]