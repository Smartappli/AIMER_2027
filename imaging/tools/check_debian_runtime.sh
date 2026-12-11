#!/bin/sh
# Minimum Trixie fixes verified on 2026-12-11. Run inside the final image.
set -eu

check() {
    installed=$(dpkg-query -W -f='${db:Status-Status} ${Version}' "$1")
    case "$installed" in
        installed\ *) version=${installed#installed } ;;
        *) echo "$1 is not installed" >&2; exit 1 ;;
    esac
    printf '%s %s (minimum %s)\n' "$1" "$version" "$2"
    dpkg --compare-versions "$version" ge "$2"
}

for package in libc6 libc-bin; do check "$package" '2.41-12+deb13u6'; done
for package in openssl libssl3t64 openssl-provider-legacy; do check "$package" '3.5.10-1~deb13u1'; done
check libzstd1 '1.5.7+dfsg-1+deb13u1'
