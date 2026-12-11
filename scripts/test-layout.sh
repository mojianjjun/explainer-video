#!/usr/bin/env bash
# Prove the layout gate catches what it exists for and stays quiet on good decks. Needs a browser (VE_CHROME).
#   bash scripts/test-layout.sh
# The fixtures under assets/examples/broken/ are real failures the gate once missed; a change to layoutOverlaps()
# in render.mjs must keep catching them.
set -euo pipefail
S="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
count() {   # $1 json, rest: build flags (--vertical goes to the renderer too) -> number of layout warnings
  local json="$1"; shift
  python3 "$S/build.py" "$json" "$T/x.src.html" "$@" >/dev/null 2>&1
  local v=""; case " $* " in *" --vertical "*) v="--vertical";; esac
  node "$S/vendor/render.mjs" "$T/x.src.html" $v --stills 2>&1 | grep -c 'WARN  layout' || true
}
must_warn()  { n=$(count "$@"); [ "$n" -ge 1 ] && echo "ok    catches $(basename "$1") ($n)" || { echo "FAIL  gate silent on $1"; exit 1; }; }
must_quiet() { n=$(count "$@"); [ "$n" = 0 ] && echo "ok    quiet on $(basename "$1")" || { echo "FAIL  gate warns on $1 ($n)"; exit 1; }; }
must_warn "$S/../assets/examples/broken/panel-into-caption.json" --vertical --douyin
must_warn "$S/../assets/examples/broken/panel-into-caption.json" --vertical --douyin --big-captions
must_warn "$S/../assets/examples/broken/box-over-title.json"
must_quiet "$S/../assets/examples/hello.json" --vertical --douyin
must_quiet "$S/../assets/examples/hello.json" --vertical --douyin --big-captions
must_quiet "$S/../assets/examples/hello.json" --big-captions
must_quiet "$S/../assets/examples/hello.json"
must_quiet "$S/../assets/examples/yiwu-jiang-yiwu.json" --vertical --douyin --big-captions
must_quiet "$S/../assets/examples/yiwu-jiang-yiwu.json" --vertical --douyin
must_quiet "$S/../assets/examples/yiwu-jiang-yiwu.json" --big-captions
must_quiet "$S/../assets/examples/yiwu-jiang-yiwu.json"
echo "layout gate: all good"
