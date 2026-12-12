#!/usr/bin/env bash
# Check the tools explainer-video needs; --fix installs what it safely can.
S="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
miss=0
ok() { printf 'ok    %s\n' "$1"; }
no() { printf 'MISSING %s -> %s\n' "$1" "$2"; miss=1; }
has() { command -v "$1" >/dev/null 2>&1; }

has ffmpeg && ok ffmpeg || no ffmpeg "apt install ffmpeg"
python3 -c "import numpy" 2>/dev/null && ok numpy || no numpy "pip install numpy  (mix.py 需要)"
has node && ok "node $(node -v)" || no node "install Node 18+"
has python3 && ok python3 || no python3 "install Python 3.10+"
python3 -c "import edge_tts" 2>/dev/null && ok edge-tts || no edge-tts "pip install edge-tts"
python3 -c "import faster_whisper" 2>/dev/null && ok faster-whisper || echo "note  faster-whisper not importable here (only needed to transcribe and to verify the voice): python3 -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple faster-whisper pypinyin"
python3 -c "import pypinyin" 2>/dev/null && ok pypinyin || echo "note  pypinyin not importable (verify.py compares the voice to the script by syllable): pip install pypinyin"
if [ "$1" = "--fix" ] && ! has ffmpeg; then echo "install ffmpeg with your package manager, then re-run"; fi
if [ "$1" = "--fix" ] && ! python3 -c "import edge_tts" 2>/dev/null; then
  python3 -m pip install -q edge-tts || python3 -m pip install -q --break-system-packages edge-tts || python3 -m pip install -q --user -i https://pypi.org/simple edge-tts
fi
PW="$HOME/.cache/explainer-video/node_modules/playwright-core"
if [ -d "$PW" ] || node -e "require.resolve('playwright-core')" >/dev/null 2>&1; then ok playwright-core
elif [ "$1" = "--fix" ]; then
  mkdir -p "$HOME/.cache/explainer-video" && cd "$HOME/.cache/explainer-video" && [ -f package.json ] || echo '{"name":"explainer-video-cache","private":true}' > package.json
  npm install --no-save --no-audit --no-fund playwright-core || npm install --no-save --no-audit --no-fund --registry https://registry.npmjs.org playwright-core
  cd - >/dev/null; [ -d "$PW" ] && ok playwright-core || no playwright-core "cd ~/.cache/explainer-video && npm install playwright-core"
else echo "note  playwright-core not found (only needed to render): bash scripts/doctor.sh --fix"; fi
chrome=""
for c in "$VE_CHROME" "$HOME"/.cache/ms-playwright/chromium-*/chrome-linux*/chrome /usr/bin/google-chrome /usr/bin/google-chrome-stable /usr/bin/chromium; do
  [ -n "$c" ] && [ -x "$c" ] && { chrome="$c"; break; }
done
[ -n "$chrome" ] && ok "chromium ($chrome)" || echo "note  no Chromium found (only needed to render): npx playwright-core install chromium, or set VE_CHROME=/path/to/chrome"
fc-list :lang=zh 2>/dev/null | grep -q . && ok "CJK fonts" || echo "note  no CJK font: install fonts-noto-cjk"
[ $miss -eq 0 ] && echo "ready   改过引擎跑 node scripts/test-deck.mjs，改过版式跑 bash scripts/test-layout.sh" || echo "fix the MISSING items first"
exit $miss
