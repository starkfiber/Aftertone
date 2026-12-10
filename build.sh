#!/bin/bash
set -euo pipefail

if [[ $# != 2 || ! -x "$1" || ! -f "$2" ]]; then
    printf '%s\n' 'Usage: Scripts/build.sh /absolute/path/to/rf2c /absolute/path/to/0.36/native/compiler/compiler.rf2' >&2
    exit 2
fi
if [[ "$(uname -s)-$(uname -m)" != Darwin-arm64 ]]; then
    printf '%s\n' 'Aftertone requires Apple Silicon macOS.' >&2
    exit 2
fi
root="$(cd "$(dirname "$0")/.." && pwd)"
expected=3d2e7d65cc545c116b9c75aaabb10b0906f5b3cb7cdf9a3c29fa5c3ab51665d7
read -r actual _ < <(shasum -a 256 "$2")
if [[ "$actual" != "$expected" ]]; then
    printf '%s\n' 'RiverFlow compiler source does not match the qualified 0.36 source.' >&2
    exit 2
fi

mkdir -p "$root/build"
output="$root/build/Aftertone.app"
if [[ -e "$output" || -L "$output" ]]; then
    printf '%s\n' "The app already exists at $output. Move it aside before rebuilding." >&2
    exit 2
fi
stage="$(mktemp -d "$root/build/.stage.XXXXXXXX")"
trap 'rm -rf "$stage"' EXIT
/usr/bin/patch -s -o "$stage/compiler.rf2" "$2" "$root/Toolchain/native-interop.patch"
"$1" "$stage/compiler.rf2" "$stage/rf2c"
codesign --force --sign - "$stage/rf2c"
"$stage/rf2c" "$root/Tests/native-abi.flow" "$stage/native-abi"
codesign --force --sign - "$stage/native-abi"
"$stage/native-abi"
printf '\n'

app="$stage/Aftertone.app"
mkdir -p "$app/Contents/MacOS"
cat "$root/Flow/aftertone.flow" "$root/Flow/recording-controls.flow" "$root/Flow/session.flow" "$root/Flow/studio.flow" "$root/Flow/local-api.flow" "$root/Flow/edit.flow" > "$stage/aftertone.flow"
"$stage/rf2c" "$stage/aftertone.flow" "$app/Contents/MacOS/Aftertone"
cp "$root/Info.plist" "$app/Contents/Info.plist"
plutil -lint "$app/Contents/Info.plist"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
mv -n "$app" "$output"
test ! -e "$app"
printf '\n%s\n' "$output"
