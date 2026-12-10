#!/usr/bin/env bash
# One storyboard JSON (or a plain narration .txt with --title) in, two finished films out: landscape and vertical
# (9:16), narrated, captioned, with music and sound effects, a cover each, and three gates (lint, dead frames, voice).
#   make.sh story.json outdir [--name film] [--voice zh-CN-YunyangNeural] [--douyin] [--jianying]
#                         [--bgm file] [--no-vertical] [--no-music] [--no-sfx] [--music-db -20]
#   --jianying also writes an editable 剪映 draft (picture cut per scene, one voice clip and caption per line, music)
set -euo pipefail
S="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
story="$(readlink -f "$1")"; outdir="$2"; shift 2
name="film"; name_title=""; voice="zh-CN-YunyangNeural"; bgm=""; mood=""; vertical=1; douyin=""; jianying=""; carousel=""; extra=()
while [ $# -gt 0 ]; do
  case "$1" in
    --name) name="$2"; shift 2;; --title) name_title="$2"; shift 2;; --voice) voice="$2"; shift 2;; --bgm) bgm="$2"; shift 2;;
    --mood) mood="$2"; shift 2;; --no-vertical) vertical=0; shift;; --douyin) douyin="--douyin"; shift;;
    --jianying) jianying=1; shift;; --carousel) carousel=1; shift;;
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
python3 "$S/build.py" "$story" --lint --vertical   # errors stop here; warnings are printed and the film goes on
python3 "$S/build.py" "$story" "$name.src.html"
node "$S/vendor/render.mjs" "$name.src.html" --cover >/dev/null && mv "$name.src.cover.png" "$name-cover.png"   # feed thumbnail: scene 1, big title, no caption
node "$S/vendor/render.mjs" "$name.src.html" --lines > "$name.lines.tsv"
python3 "$S/tts.py" "$name.lines.tsv" "$name.clips" --voice "$voice"
node "$S/vendor/render.mjs" "$name.src.html" "$name.raw.mp4" --voice "$name.clips" --captions --cues "$name.cues.json"
python3 "$S/srt.py" "$name.cues.json" "$name.lines.tsv" "$name.srt"
python3 "$S/mix.py" "$name.raw.mp4" "$name.cues.json" "$name.mp4" ${bgm:+--bgm "$bgm"} ${extra[@]+"${extra[@]}"}
python3 "$S/shots.py" "$name.mp4" "$name.sheet.jpg" --n 9
python3 "$S/look.py" "$name.mp4" || echo "note  a still run over 2 s; give every sentence something moving, or cut on motion"   # dead-frame gate
if python3 -c "import faster_whisper, pypinyin" 2>/dev/null; then
  python3 "$S/verify.py" "$name.lines.tsv" "$name.mp4"   # transcribe the mix back; names any line whose syllables differ
else echo "note  verify skipped: pip install faster-whisper pypinyin"; fi
if [ "$vertical" = 1 ]; then
  python3 "$S/build.py" "$story" "$name.v.src.html" --vertical $douyin
  node "$S/vendor/render.mjs" "$name.v.src.html" --vertical --cover >/dev/null && mv "$name.v.src.cover.png" "$name-vertical-cover.png"
  node "$S/vendor/render.mjs" "$name.v.src.html" "$name.v.raw.mp4" --vertical --voice "$name.clips" --captions
  python3 "$S/mix.py" "$name.v.raw.mp4" "$name.cues.json" "$name-vertical.mp4" ${bgm:+--bgm "$bgm"} ${extra[@]+"${extra[@]}"}
  python3 "$S/shots.py" "$name-vertical.mp4" "$name-vertical.sheet.jpg" --n 6 --cols 6
  if [ -n "$carousel" ]; then   # one clean image per scene from the vertical deck: a 公众号 / 小红书 picture post
    node "$S/vendor/render.mjs" "$name.v.src.html" --vertical --stills --clean >/dev/null
    mkdir -p "$name-carousel"; k=0
    for f in "$name.v.src.stills"/scene-*.png; do k=$((k+1)); cp "$f" "$name-carousel/$(printf '%02d' $k).png"; done
    rm -rf "$name.v.src.stills"; echo "carousel: $k images in $name-carousel/"
  fi
fi
[ -n "$jianying" ] && { export_draft "$name.raw.mp4" "$name"; [ "$vertical" = 1 ] && export_draft "$name.v.raw.mp4" "$name-vertical"; true; }
rm -f "$name.raw.mp4" "$name.v.raw.mp4"
if [ "$vertical" = 1 ]; then echo "done: $outdir/$name.mp4 and $name-vertical.mp4"; else echo "done: $outdir/$name.mp4"; fi
