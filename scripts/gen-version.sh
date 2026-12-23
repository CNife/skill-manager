#!/usr/bin/env bash
set -euo pipefail

if [ -n "${SKILL_MANAGER_VERSION:-}" ]; then
    ver="$SKILL_MANAGER_VERSION"
elif desc="$(git describe --tags --always --dirty 2>/dev/null)"; then
    ver="${desc#v}"
else
    ver="0.0.0-dev"
fi

cat > src/version.blood <<EOF
namespace skill_manager

pub const VERSION: str = "${ver}"
EOF
