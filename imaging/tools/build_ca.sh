# Sourced only in a RUN instruction with a secret mount and a private tmpfs.
set -eu
ca=/run/secrets/aimer_build_ca
if [ -n "${AIMER_BUILD_CA_SHA256:-}" ]; then
    printf '%s  %s\n' "$AIMER_BUILD_CA_SHA256" "$ca" | sha256sum --check --status || exit 1
    export SSL_CERT_FILE=/run/aimer-tls/roots.pem
    cat /etc/ssl/certs/ca-certificates.crt "$ca" > "$SSL_CERT_FILE" || exit 1
elif [ -e "$ca" ]; then
    echo "Missing CA digest for dependency build" >&2
    exit 1
fi
