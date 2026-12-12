#!/bin/sh
# Stage only the public runtime files; do not copy signing identities or developer files.
set -eu
[ "$#" -le 1 ] || { echo "Usage: $0 [project-folder]" >&2; exit 2; }
source_dir=${1:-tv/dads}
target="$(mktemp -d "${TMPDIR:-/tmp}/modtube-dads.XXXXXXXX")"
ok=no
trap '[ "$ok" = yes ] || rmdir "$target" 2>/dev/null || true' EXIT
for entry in config.xml index.html icon.png styles.css app.js modtube-video.js; do
  [ -f "$source_dir/$entry" ] && [ ! -L "$source_dir/$entry" ] ||
    { echo "Missing file or symlink: $entry" >&2; exit 1; }
done
for entry in config.xml index.html icon.png styles.css app.js modtube-video.js; do
  cp "$source_dir/$entry" "$target/$entry"
done
ok=yes
printf '%s\n' "$target"
