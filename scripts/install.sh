#!/usr/bin/env bash
set -euo pipefail

REPO="${SKILL_MANAGER_REPO:-CNife/skill-manager}"
INSTALL_DIR="${SKILL_MANAGER_INSTALL_DIR:-$HOME/.local/bin}"
VERSION="${SKILL_MANAGER_VERSION:-latest}"

os="$(uname -s | tr '[:upper:]' '[:lower:]')"
arch="$(uname -m)"

case "$os" in
    linux)
        case "$arch" in
            x86_64|amd64) target="linux-x86_64" ;;
            aarch64|arm64) target="linux-arm64" ;;
            *) echo "Unsupported Linux architecture: $arch" >&2; exit 1 ;;
        esac
        ;;
    darwin)
        case "$arch" in
            arm64|aarch64) target="darwin-arm64" ;;
            *) echo "Unsupported macOS architecture: $arch" >&2; exit 1 ;;
        esac
        ;;
    *)
        echo "Unsupported OS: $os" >&2
        exit 1
        ;;
esac

asset="skill-manager-${target}"

if [ "$VERSION" = "latest" ]; then
    base_url="https://github.com/${REPO}/releases/latest/download"
else
    tag="$VERSION"
    case "$tag" in
        v*) ;;
        *) tag="v${tag}" ;;
    esac
    base_url="https://github.com/${REPO}/releases/download/${tag}"
fi

tmpdir="$(mktemp -d)"
trap 'rm -rf "$tmpdir"' EXIT

curl -fsSL "${base_url}/${asset}" -o "${tmpdir}/${asset}"
curl -fsSL "${base_url}/SHA256SUMS.txt" -o "${tmpdir}/SHA256SUMS.txt"

expected="$(awk -v f="$asset" '$2 == f || $2 == "*" f { print $1; exit }' "${tmpdir}/SHA256SUMS.txt")"
if [ -z "$expected" ]; then
    echo "Checksum entry for ${asset} not found in SHA256SUMS.txt" >&2
    exit 1
fi

if command -v sha256sum >/dev/null 2>&1; then
    actual="$(sha256sum "${tmpdir}/${asset}" | awk '{ print $1 }')"
elif command -v shasum >/dev/null 2>&1; then
    actual="$(shasum -a 256 "${tmpdir}/${asset}" | awk '{ print $1 }')"
else
    echo "Neither sha256sum nor shasum is installed" >&2
    exit 1
fi

if [ "$actual" != "$expected" ]; then
    echo "Checksum mismatch for ${asset}: expected ${expected}, got ${actual}" >&2
    exit 1
fi

mkdir -p "$INSTALL_DIR"
install -m 755 "${tmpdir}/${asset}" "${INSTALL_DIR}/skill-manager"
echo "Installed skill-manager to ${INSTALL_DIR}/skill-manager"
"${INSTALL_DIR}/skill-manager" --version
