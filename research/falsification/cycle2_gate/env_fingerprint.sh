#!/bin/bash
# Cycle 2 environment fingerprint (disclosed substitute for the container image digest, PI ruling 01:23Z).
# Usage: env_fingerprint.sh [EXPECTED_SHA256]   prints the sha256; with an argument, exits 1 on mismatch.
G=${FGATE_GOBIN:-/root/go/pkg/mod/golang.org/toolchain@v0.0.1-go1.27.4.linux-amd64/bin}
h=$({ head -4 /etc/os-release; uname -r; python3 --version; $G/go version; sha256sum $G/go /usr/bin/python3.* 2>/dev/null; echo "$CLAUDE_CODE_CONTAINER_ID"; } | sha256sum | cut -d' ' -f1)
echo "$h"
[ -z "$1" ] || [ "$1" = "$h" ]
