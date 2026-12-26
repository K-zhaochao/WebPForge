#!/usr/bin/env bash
# Assemble the three desktop downloads from GitHub Actions artifacts.
# Usage: bash tools/package_release.sh artifacts out 1.2.0
set -euo pipefail

die() { echo "[package] $*" >&2; exit 1; }
command -v zip >/dev/null || die "zip is required"
command -v unzip >/dev/null || die "unzip is required"
root="$(cd "$(dirname "$0")/.." && pwd -P)"
artifacts="${1:-artifacts}"
artifacts="${artifacts%/}"
out="${2:-out}"
version="${3:-}"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "Expected version X.Y.Z"
[[ -d "$artifacts" ]] || die "Missing artifacts: $artifacts"
[[ ! -L "$out" ]] || die "Refusing a symlink as output directory"
mkdir -p "$out"
out="$(cd "$out" && pwd -P)"
[[ -z "$(find "$out" -mindepth 1 -maxdepth 1 -print -quit)" ]] || die "Output must be empty: $out"

# Stage only in a private directory we created. Never delete a caller's output
# or generic stage-* folders in the working tree, even when a build fails.
work="$(mktemp -d "$out/.webpforge-XXXXXXXX")"
trap 'rm -rf -- "$work"' EXIT
exe="" arm="" intel=""
while IFS= read -r -d '' entry; do
    # Match only the path inside the artifacts folder, which may itself have
    # an architecture in its name. Also accept an uncompressed .app bundle.
    case "${entry#"$artifacts"/}" in
        *WebPForge.exe)
            [[ -z "$exe" ]] || die "More than one Windows executable"
            exe="$entry" ;;
        *ARM64*)
            [[ -z "$arm" ]] || die "More than one macOS ARM64 application"
            arm="$entry" ;;
        *Intel*)
            [[ -z "$intel" ]] || die "More than one macOS Intel application"
            intel="$entry" ;;
        *) die "Unable to identify architecture: $entry" ;;
    esac
done < <(find "$artifacts" \( \( -type f \( -name WebPForge.exe -o -name WebPForge.app.zip \) \) \
                     -o \( -type d -name WebPForge.app -prune \) \) -print0)
[[ -n "$exe" && -n "$arm" && -n "$intel" ]] || die "Expected Windows x64, macOS ARM64 and macOS Intel artifacts"

package() {
    local stage="$1" platform="$2"
    cp "$root/README.md" "$root/README.en.md" "$root/CHANGELOG.md" "$root/LICENSE" "$stage/"
    cp -R "$root/docs" "$stage/"
    (cd "$stage" && zip -r -q --symlinks "$work/WebPForge-$version-$platform.zip" .)
    echo "[package] $platform from $3"
}

mkdir "$work/windows"
cp "$exe" "$root/convert.bat" "$work/windows/"
package "$work/windows" Windows-x64 "$exe"

package_mac() {
    local source="$1" arch="$2" stage="$work/mac-$2" app="" entry
    mkdir "$stage"
    if [[ -d "$source" ]]; then
        app="$source"
    else
        # Info-ZIP preserves the executable mode and symlinks of the .app.
        unzip -q "$source" -d "$work/unpack-$arch"
        while IFS= read -r -d '' entry; do
            # ditto --sequesterRsrc also writes an __MACOSX metadata tree.
            [[ -f "$entry/Contents/MacOS/WebPForge" ]] || continue
            [[ -z "$app" ]] || die "Duplicate WebPForge.app in $source"
            app="$entry"
        done < <(find "$work/unpack-$arch" -maxdepth 2 -type d -name WebPForge.app -print0)
    fi
    [[ -n "$app" && -x "$app/Contents/MacOS/WebPForge" ]] || die "Missing macOS executable or permission: $source"
    cp -a "$app" "$stage/"
    package "$stage" "macOS-$arch" "$source"
}

package_mac "$arm" ARM64
package_mac "$intel" Intel
mv "$work"/*.zip "$out/"
