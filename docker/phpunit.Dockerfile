FROM php:8.3-cli-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev libsqlite3-dev libonig-dev libxml2-dev libcurl4-openssl-dev libzip-dev \
    && docker-php-ext-install -j2 pdo_pgsql pdo_sqlite mbstring dom xml xmlwriter curl zip \
    && rm -rf /var/lib/apt/lists/*
COPY --chmod=755 phpunit-entrypoint.sh /usr/local/bin/amanlink-tests
ENTRYPOINT ["amanlink-tests"]
