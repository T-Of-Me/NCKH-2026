ARG ROUNDCUBE_VER=1.4.3-fpm
ARG PHP_VER=7.4
ARG DOCKERIZE_VER=0.6.0

FROM jwilder/dockerize:${DOCKERIZE_VER} AS dockerize
FROM roundcube/roundcubemail:${ROUNDCUBE_VER} AS roundcube

# Thay thế jeboehm/php-nginx-base:7.4 (đã bị xóa khỏi Docker Hub)
# bằng cách tự dựng từ php:7.4-fpm-alpine + nginx + supervisor
FROM php:7.4-fpm-alpine

RUN apk --no-cache add nginx supervisor curl wget libzip-dev && \
    mkdir -p /run/nginx /etc/nginx/sites-enabled /var/log/supervisor /var/log/nginx && \
    addgroup -S cdrw 2>/dev/null || true && \
    docker-php-ext-install pdo_mysql zip

COPY ./nginx.conf /etc/nginx/nginx.conf
COPY ./supervisord.conf /etc/supervisord.conf

ARG ADMIN_VER=1.5.2
LABEL maintainer="jeff@ressourcenkonflikt.de"
LABEL vendor="https://github.com/jeboehm/docker-mailserver"
LABEL de.ressourcenkonflikt.docker-mailserver.autoheal="true"

ENV MYSQL_HOST=db \
    MYSQL_DATABASE=mailserver \
    MYSQL_USER=mailserver \
    MYSQL_PASSWORD=changeme \
    MTA_HOST=mta \
    MDA_HOST=mda \
    FILTER_HOST=filter \
    SUPPORT_URL=https://github.com/jeboehm/docker-mailserver \
    APP_ENV=prod \
    TRUSTED_PROXIES=172.16.0.0/12 \
    WAITSTART_TIMEOUT=1m \
    ADMIN_VER=${ADMIN_VER}

# Cài đặt Composer 1.x
RUN curl -sS https://getcomposer.org/installer | php -- --install-dir=/usr/local/bin --filename=composer --1

RUN apk --no-cache add pcre-dev ${PHPIZE_DEPS} \
  && pecl install xdebug-3.1.3 \
  && docker-php-ext-enable xdebug \
  && apk del pcre-dev ${PHPIZE_DEPS}

COPY ./debug/xdebug.ini /usr/local/etc/php/conf.d/xdebug.ini
COPY ./debug/production.ini /usr/local/etc/php/conf.d/production.ini
COPY --from=roundcube /usr/src/roundcubemail/ /var/www/html/webmail/
COPY --from=dockerize /usr/local/bin/dockerize /usr/local/bin
COPY rootfs/ /

RUN chown -R www-data:cdrw /var/www/html/webmail/config/
RUN chown -R 501:cdrw /var/www/html/webmail/installer/

WORKDIR /opt/manager
RUN wget -O /tmp/admin.tar.gz -q https://github.com/jeboehm/mailserver-admin/archive/${ADMIN_VER}.tar.gz && \
    tar -xf /tmp/admin.tar.gz -C /opt/manager --strip=1 && \
    rm /tmp/admin.tar.gz && \
    composer install --no-dev -o

RUN ln -s /opt/manager/public /var/www/html/manager && \
    chown -R www-data \
        /opt/manager/var/cache/ \
        /opt/manager/var/log/ \
        /var/www/html/webmail/temp/ \
        /var/www/html/webmail/logs/

WORKDIR /var/www/html
HEALTHCHECK CMD curl -s http://127.0.0.1/login | grep docker-mailserver
CMD ["/usr/local/bin/entrypoint.sh"]
