#!/usr/bin/env bash
# One storyboard JSON (or a plain narration .txt with --title) in, two finished films out: landscape and vertical
# (9:16), narrated, captioned, with music and sound effects, a cover each, and three gates (lint, dead frames, voice).
#   make.sh story.json outdir [--name film] [--voice zh-CN-YunyangNeural] [--douyin] [--big-captions] [--theme night] [--jianying]
#                         [--bgm file] [--no-vertical] [--no-music] [--no-sfx] [--music-db -20]
#   --jianying also writes an editable 剪映 draft (picture cut per scene, one voice clip and caption per line, music)
#   --watermark 文字   puts the account name in the corner of --carousel images (小红书 / 公众号)
set -euo pipefail
S="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
story="$(readlink -f "$1")"; outdir="$2"; shift 2
name="film"; name_title=""; voice="zh-CN-YunyangNeural"; bgm=""; mood=""; vertical=1; douyin=""; big=""; theme=""; jianying=""; carousel=""; watermark=""; extra=()
while [ $# -gt 0 ]; do
  case "$1" in
    --name) name="$2"; shift 2;; --title) name_title="$2"; shift 2;; --voice) voice="$2"; shift 2;; --bgm) bgm="$2"; shift 2;;
    --mood) mood="$2"; shift 2;; --no-vertical) vertical=0; shift;; --douyin) douyin="--douyin"; shift;; --big-captions) big="--big-captions"; shift;; --theme) theme="--theme=$2"; shift 2;;
    --jianying) jianying=1; shift;; --carousel) carousel=1; shift;; --watermark) watermark="$2"; shift 2;;
    --no-music|--no-sfx) extra+=("$1"); shift;;
    --music-db) extra+=("$1" "$2"); shift 2;;
    *) echo "unknown option $1" >&2; exit 2;;
  esac
done
[ -n "$mood" ] && extra+=(--mood "$mood")
mkdir -p "$outdir"; cd "$outdir"
case "$story" in *.txt)   # plain narration: moshuo-video's path — paragraphs become scenes, sentences become captions
  python3 "$S/narrate.py" "$story" ${name_title:+--title "$name_title"} > "$name.story.json"; story="$PWD/$name.story.json";;
esac
# Snapshot the storyboard when its content changes (huobao-drama's history): an agent iterating keeps a way back.
python3 "$S/snapshot.py" "$story" "$name.history"
bgm_file="${bgm:-$S/../assets/bgm/qiufengci.mp3}"
export_draft() {   # $1 = raw mp4, $2 = draft name; the films are done by now, so a failed draft is a note, not a stop
  if python3 -c "import pyJianYingDraft" 2>/dev/null; then
    case " ${extra[*]-} " in *" --no-music "*) python3 "$S/jianying.py" "$1" "$name.cues.json" "$name.lines.tsv" "$name.clips" --name "$2" ${JIANYING_DRAFTS:+--drafts "$JIANYING_DRAFTS"} ;;
      *) python3 "$S/jianying.py" "$1" "$name.cues.json" "$name.lines.tsv" "$name.clips" --name "$2" --bgm "$bgm_file" ${JIANYING_DRAFTS:+--drafts "$JIANYING_DRAFTS"} ;; esac \
      || echo "note  剪映 draft not written (see above); the films are unaffected"
  else echo "note  剪映 draft skipped: pip install pyJianYingDraft"; fi
}
python3 "$S/build.py" "$story" --lint --vertical $big $theme   # errors stop here; warnings are printed and the film goes on
python3 "$S/build.py" "$story" "$name.src.html" $big $theme --pronounce "$name.pronounce.json" --voices "$name.voices.json"
node "$S/vendor/render.mjs" "$name.src.html" --stills 2>&1 >/dev/null | grep -E 'WARN|lint' || true   # layout gate: opaque boxes must not overlap (see the stills)
[ -n "${EV_VLM_API_KEY:-}" ] && python3 "$S/review.py" "$name.src.stills" || echo "note  review skipped: no EV_VLM_* — look at $name.src.stills yourself"
node "$S/vendor/render.mjs" "$name.src.html" --cover >/dev/null && mv "$name.src.cover.png" "$name-cover.png"   # feed thumbnail: scene 1, big title, no caption
node "$S/vendor/render.mjs" "$name.src.html" --lines > "$name.lines.tsv"
python3 "$S/tts.py" "$name.lines.tsv" "$name.clips" --voice "$voice" --pronounce "$name.pronounce.json" --voices "$name.voices.json"
if [ "$vertical" = 1 ]; then   # the vertical deck shares the clips, so it is built once the voice exists, then both films render at once
  python3 "$S/build.py" "$story" "$name.v.src.html" --vertical $douyin $big $theme
  node "$S/vendor/render.mjs" "$name.v.src.html" --vertical --stills 2>&1 >/dev/null | grep -E 'WARN|lint' | sed 's/^/vertical /' || true
  [ -n "${EV_VLM_API_KEY:-}" ] && python3 "$S/review.py" "$name.v.src.stills" | sed 's/^/vertical /' || true
  node "$S/vendor/render.mjs" "$name.v.src.html" --vertical --cover >/dev/null && mv "$name.v.src.cover.png" "$name-vertical-cover.png"
fi
finish_film() {   # $1 raw, $2 final, $3 sheet, rest: shots.py options — render output is already there; mix, sheet, dead-frame gate
  python3 "$S/mix.py" "$1" "$name.cues.json" "$2" ${bgm:+--bgm "$bgm"} ${extra[@]+"${extra[@]}"}
  python3 "$S/shots.py" "$2" "$3" "${@:4}"
  python3 "$S/look.py" "$2" || echo "note  a still run over 2 s in $2; give every sentence something moving, or cut on motion"
}
( node "$S/vendor/render.mjs" "$name.src.html" "$name.raw.mp4" --voice "$name.clips" --captions --cues "$name.cues.json"
  python3 "$S/srt.py" "$name.cues.json" "$name.lines.tsv" "$name.srt"
  finish_film "$name.raw.mp4" "$name.mp4" "$name.sheet.jpg" --n 9 ) &
h=$!
if [ "$vertical" = 1 ]; then
  ( node "$S/vendor/render.mjs" "$name.v.src.html" "$name.v.raw.mp4" --vertical --voice "$name.clips" --captions
    finish_film "$name.v.raw.mp4" "$name-vertical.mp4" "$name-vertical.sheet.jpg" --n 6 --cols 6 ) > "$name.v.render.log" 2>&1 &
  v=$!
fi
wait $h || { [ -n "${v:-}" ] && kill "$v" 2>/dev/null; exit 1; }
if [ -n "${v:-}" ]; then wait $v || { echo "vertical render failed; see $name.v.render.log"; exit 1; }; rm -f "$name.v.render.log"; fi
if python3 -c "import faster_whisper, pypinyin" 2>/dev/null; then
  python3 "$S/verify.py" "$name.lines.tsv" "$name.mp4" --clips "$name.clips"   # transcribe the mix back; a flagged line's clip lands in check/
else echo "note  verify skipped: pip install faster-whisper pypinyin"; fi
if [ "$vertical" = 1 ] && [ -n "$carousel" ]; then   # one clean image per scene from the vertical deck: a 公众号 / 小红书 picture post
  node "$S/vendor/render.mjs" "$name.v.src.html" --vertical --stills --clean ${watermark:+--watermark "$watermark"} >/dev/null
  mkdir -p "$name-carousel"; k=0
  for f in "$name.v.src.stills"/scene-*.png; do k=$((k+1)); cp "$f" "$name-carousel/$(printf '%02d' $k).png"; done
  rm -rf "$name.v.src.stills"; echo "carousel: $k images in $name-carousel/"
fi
python3 "$S/publish.py" "$story" "$name.publish.txt"   # title, topics, and the AI-content declaration reminder
[ -n "$jianying" ] && { export_draft "$name.raw.mp4" "$name"; [ "$vertical" = 1 ] && export_draft "$name.v.raw.mp4" "$name-vertical"; true; }
python3 "$S/manifest.py" "$story" "$name.manifest.json" --voice "$voice" --douyin="${douyin:-}" --big-captions="${big:-}" --theme="${theme#--theme=}" --carousel="${carousel:-}" --watermark="${watermark:-}" --bgm="${bgm:-}" --mood="${mood:-}" --jianying="${jianying:-}" --vertical="$vertical" --extra="${extra[*]-}"   # the decisions behind this film, for a rerun or an audit
rm -f "$name.raw.mp4" "$name.v.raw.mp4"
if [ "$vertical" = 1 ]; then echo "done: $outdir/$name.mp4 and $name-vertical.mp4"; else echo "done: $outdir/$name.mp4"; fi
