#!/usr/bin/env bash
set -euo pipefail

# Homebrew has no PostgreSQL 19 bottles for Intel macOS. Postgres.app ships a universal binary.
image="$RUNNER_TEMP/Postgres-3.0-19.dmg"
mount="$RUNNER_TEMP/postgres19-volume"
data="$RUNNER_TEMP/postgres19-data"
curl --fail --location --retry 3 --silent --show-error \
    https://github.com/PostgresApp/PostgresApp/releases/download/v3.0/Postgres-3.0-19.dmg -o "$image"
echo "403ac1942c2d505d1784e1c71f2792f88c4d8f87eb4be83a0e7db1114bacf031  $image" | shasum -a 256 -c -
mkdir -p "$mount"
hdiutil attach -nobrowse -readonly -mountpoint "$mount" "$image"
bin="$mount/Postgres.app/Contents/Versions/19/bin"
"$bin/initdb" -D "$data" -U postgres --locale=C --encoding=UTF8 --auth=trust
"$bin/pg_ctl" -D "$data" -l "$RUNNER_TEMP/postgres19.log" -o "-h 127.0.0.1 -p 55432" -w start
echo "PGPORT=55432" >> "$GITHUB_ENV"
echo "$bin" >> "$GITHUB_PATH"
