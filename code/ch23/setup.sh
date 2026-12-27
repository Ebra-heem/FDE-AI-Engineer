#!/usr/bin/env bash
# Create the Laravel project in ./orders-api and add this chapter's files.
set -euo pipefail
cd "$(dirname "$0")"
composer create-project laravel/laravel:^13.0 orders-api --no-interaction
cd orders-api
php artisan install:api --no-interaction
rm -f tests/Feature/ExampleTest.php tests/Unit/ExampleTest.php
cp -r ../laravel/. .
sed -i -e 's/^DB_CONNECTION=.*/DB_CONNECTION=mysql/' -e '/^# DB_/d' \
  -e 's/^APP_DEBUG=.*/APP_DEBUG=false/' .env
cat >> .env <<'ENV'
DB_HOST=127.0.0.1
DB_PORT=3307
DB_DATABASE=shop
DB_USERNAME=shop
DB_PASSWORD=shop-dev-only
ENV
php artisan migrate:fresh --seed --force
php artisan test
