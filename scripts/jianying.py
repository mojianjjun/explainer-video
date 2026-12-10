#!/usr/bin/env python3
"""Export the finished film as an editable JianYing (剪映 / CapCut CN) draft, in the spirit of video-shotcraft's
JianYing export: the picture cut at every scene, every line of narration as its own clip, every caption as its own
text segment, the music on its own track. Open 剪映, trim scenes, retime a line, fix a caption, add effects, export.
  jianying.py raw.mp4 cues.json lines.tsv clips/ [--name film] [--bgm track.mp3] [--drafts "<JianyingPro Drafts>"]
raw.mp4 is the silent render (make.sh keeps it); the mixed film has the sound baked in and is no use for editing.
Needs: pip install pyJianYingDraft. The drafts folder is shown in 剪映 全局设置 → 草稿位置; the Windows default is
found automatically. The library writes draft_content.json; 剪映 5.9 through 10.x read it."""
import argparse, json, os, pathlib, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("raw"); ap.add_argument("cues"); ap.add_argument("lines"); ap.add_argument("clips")
ap.add_argument("--name", default="film"); ap.add_argument("--bgm"); ap.add_argument("--drafts")
ap.add_argument("--music-db", type=float, default=-20)
a = ap.parse_args()
try:
    import pyJianYingDraft as draft
    from pyJianYingDraft import trange, trange_seconds
except ImportError:
    sys.exit("pyJianYingDraft is missing. Run: pip install pyJianYingDraft")

drafts = a.drafts or os.path.expandvars(r"%LOCALAPPDATA%\JianyingPro\User Data\Projects\com.lveditor.draft")
if not os.path.isdir(drafts):
    sys.exit(f"drafts folder not found: {drafts}\nOpen 剪映 → 全局设置 → 草稿位置 to see it, then pass --drafts")

cues = json.load(open(a.cues, encoding="utf-8"))
lines = [l.rstrip("\n").split("\t") for l in open(a.lines, encoding="utf-8") if l.strip()]
# cues.json carries one entry where each scene starts (beat 0) and one where each sentence starts (beat >= 1)
line_cues = [c for c in cues if c["beat"] >= 1]; scene_cues = [c for c in cues if c["beat"] == 0]
if len(line_cues) != len(lines):
    sys.exit(f"{len(line_cues)} sentence cues but {len(lines)} lines; they must match one to one")
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.raw],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip())
def ends_of(cs):   # a sentence ends where the next cue of any kind starts (its caption should not cross a scene change)
    after = sorted(c["t"] for c in cues)
    return [next((t for t in after if t > c["t"]), dur) for c in cs]
ends = ends_of(line_cues)
scene_ends = [c["t"] for c in scene_cues[1:]] + [dur]   # a scene ends where the next scene starts

script = draft.DraftFolder(drafts).create_draft(a.name, 1920, 1080, allow_replace=True)
script.append_tracks([draft.TrackSpec(draft.TrackType.audio, "music"), draft.TrackSpec(draft.TrackType.audio, "voice"),
                      draft.TrackSpec(draft.TrackType.video, "picture"), draft.TrackSpec(draft.TrackType.text, "caption")])

picture = draft.VideoMaterial(os.path.abspath(a.raw))
for t0, t1 in zip([c["t"] for c in scene_cues], scene_ends):
    script.add_segment(draft.VideoSegment(picture, trange(t0 * 1e6, (t1 - t0) * 1e6),
                                          source_timerange=trange(t0 * 1e6, (t1 - t0) * 1e6)), "picture")
for (lid, text), c, t1 in zip(lines, line_cues, ends):
    clip = os.path.join(a.clips, lid + ".mp3")
    if os.path.exists(clip):
        m = draft.AudioMaterial(os.path.abspath(clip))
        script.add_segment(draft.AudioSegment(m, trange(int(c["t"] * 1e6), m.duration)), "voice")
    script.add_segment(draft.TextSegment(
        text, trange(int(c["t"] * 1e6), int((t1 - c["t"]) * 1e6)),
        font=draft.FontType.经典雅黑, style=draft.TextStyle(size=7, bold=True),
        border=draft.TextBorder(width=25), clip_settings=draft.ClipSettings(transform_y=-0.78)), "caption")
if a.bgm and os.path.exists(a.bgm):
    bgm = draft.AudioSegment(os.path.abspath(a.bgm), trange_seconds(0, duration=dur), volume=10 ** (a.music_db / 20))
    bgm.add_fade("0s", "2s")
    script.add_segment(bgm, "music")
script.save()
print(f"wrote draft {a.name!r} -> {drafts}\\{a.name}\n  {len(scene_cues)} picture clips, {len(lines)} voice clips and captions"
      + (", music" if a.bgm else "") + f", {dur:.1f} s. Open 剪映 and it is in the list.")
