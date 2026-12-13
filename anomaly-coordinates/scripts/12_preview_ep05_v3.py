#!/usr/bin/env python3
"""
EP05 v3 · 阶段 A：紧凑 7 镜纯音频试听轨（不渲染视频）
=====================================================
只做三件事：
  1) 按 storyboard.json 的 v3 文案合成/复用 7 段 edge-tts 旁白（缓存与指纹逻辑复用
     scripts/11_assemble_ep05_mincemeat.py 的 _tts_one：改一个字就会重合成）。
  2) 每段只保留到「最后一个 WordBoundary 收声 + 0.08s」，把中段死停切掉，
     再把 7 段首尾相接拼成 audio/preview_voice_v3.mp3。
  3) 用同一套 WordBoundary 对齐逻辑（write_subtitles_v2）生成 subtitles_v3.srt，
     时间轴 = 这条试听轨本身（tempo=1.0），可直接播放核对读音与断句。

为什么时间轴 = 试听轨本身：
  成片里每场旁白会被 atempo 统一提速、并加 VOICE_LEAD/TAIL 铺满场次；
  试听轨不加速、不加场间留白，所以只适合校验「多音字读音」和「字幕断句是否卡在字上」。
  最终成片的字幕时间码由 11_assemble_ep05_mincemeat.py 在渲染时按真实 tempo 重算。

用法：
  python scripts/12_preview_ep05_v3.py            # 合成 + 拼轨 + 写字幕
  python scripts/12_preview_ep05_v3.py --verbose  # 额外打印每段的原始/裁切时长
"""
import asyncio
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                                       # anomaly-coordinates
EP_DIR = ROOT / "03_episodes" / "ep05_operation_mincemeat"
DATA_DIR = ROOT / "data" / "episodes" / "ep05_operation_mincemeat"
STORYBOARD = EP_DIR / "storyboard.json"
TMP_DIR = EP_DIR / "audio" / "_preview_v3"
PREVIEW_MP3 = EP_DIR / "audio" / "preview_voice_v3.mp3"
PREVIEW_PLAN = EP_DIR / "audio" / "preview_plan_v3.json"
SUBTITLE_V3 = DATA_DIR / "subtitles_v3.srt"
TAIL_PAD = 0.08          # 每段收声后只留 0.08s（中段不留呼吸缝，听感是连读）

_MOD = None


def _load_assembler():
    """复用 11_assemble_ep05_mincemeat.py 的 TTS / 字幕实现（不复制一份逻辑）。"""
    global _MOD
    if _MOD is not None:
        return _MOD
    path = HERE / "11_assemble_ep05_mincemeat.py"
    spec = importlib.util.spec_from_file_location("assemble_ep05", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["assemble_ep05"] = mod
    spec.loader.exec_module(mod)
    _MOD = mod
    return mod


def boundary_span(mod, meta: dict) -> tuple:
    """返回 (首个词的时间, 最后一个词的收声时间)，单位秒（mp3 原始时间轴）。"""
    first, last = None, 0.0
    for b in meta.get("boundaries") or []:
        t0 = mod._boundary_seconds(b.get("offset"))
        if t0 < 0:
            continue
        dur = max(0.0, mod._boundary_seconds(b.get("duration")))
        first = t0 if first is None else min(first, t0)
        last = max(last, t0 + dur)
    return (first if first is not None else 0.0), last


def trim_segment(ffmpeg: str, src: Path, dst: Path, end_sec: float) -> None:
    """把 mp3 解码成 48k/立体声 wav，并硬裁到 end_sec（尾静音切掉）。"""
    cmd = [
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src),
        "-af", f"atrim=0:{end_sec:.3f},asetpts=PTS-STARTPTS",
        "-ar", "48000", "-ac", "2", "-sample_fmt", "s16",
        str(dst),
    ]
    subprocess.run(cmd, check=True)


async def _tts_all(mod, scenes):
    """并发合成 7 镜，返回 [(scene, mp3_path)]（顺序与分镜一致）。"""
    results = await asyncio.gather(*[mod._tts_one(sc) for sc in scenes])
    return [(sc, path) for sc, (path, _dur) in zip(scenes, results)]


def main() -> int:
    mod = _load_assembler()
    ffmpeg = mod.ffmpeg_exe()
    verbose = "--verbose" in sys.argv

    sb = json.loads(STORYBOARD.read_text(encoding="utf-8"))
    scenes = sb["scenes"]
    print(f"[A] 分镜 {len(scenes)} 镜 · 目标 {sb.get('target_duration_sec')}s · 文案已锁定")

    # 1) 逐镜 TTS（缓存命中就不重合成）
    pairs = asyncio.run(_tts_all(mod, scenes))
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    # 2) 裁尾 + 拼接
    rows, cursor, list_lines = [], 0.0, []
    for sc, mp3 in pairs:
        meta = json.loads(mp3.with_suffix(".mp3.json").read_text(encoding="utf-8"))
        raw_dur = mod.probe_duration_sec(mp3)
        first_word, last_word = boundary_span(mod, meta)
        end_sec = min(raw_dur, max(first_word + 0.35, last_word + TAIL_PAD))
        dst = TMP_DIR / f"{sc['id']}.wav"
        trim_segment(ffmpeg, mp3, dst, end_sec)
        seg_dur = mod.probe_duration_sec(dst)
        shutil.copyfile(mp3.with_suffix(".mp3.json"), TMP_DIR / f"{sc['id']}.mp3.json")

        rows.append({
            "id": sc["id"],
            "file": str(dst),
            "text": sc["text"],
            "tts_text": sc.get("tts_text") or sc["text"],
            "voice": sc.get("voice") or mod.DEFAULT_VOICE,
            "raw_dur": round(seg_dur, 3),
            "tempo": 1.0,                      # 试听轨不加速
            "start": round(cursor, 3),
            "end": round(cursor + seg_dur, 3),
            "dur": round(seg_dur, 3),
            "audio_start": round(cursor, 3),
        })
        list_lines.append(f"file '{dst.as_posix()}'")
        cursor += seg_dur
        if verbose:
            print(f"    {sc['id']:<24} 原始 {raw_dur:6.2f}s → 裁切后 {seg_dur:6.2f}s"
                  f"（收声 {last_word:5.2f}s + {TAIL_PAD}s）")
        else:
            print(f"    {sc['id']:<24} {seg_dur:6.2f}s")

    total = rows[-1]["end"] if rows else 0.0
    print(f"[A] 试听轨总长 {total:.2f}s（{len(rows)} 段，段间仅 {TAIL_PAD}s 缓冲）")

    # 3) 拼轨 -> mp3
    list_file = TMP_DIR / "concat.txt"
    list_file.write_text("\n".join(list_lines) + "\n", encoding="utf-8")
    subprocess.run([
        ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(list_file),
        "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "48000", str(PREVIEW_MP3),
    ], check=True)
    got = mod.probe_duration_sec(PREVIEW_MP3)
    print(f"[A] 写出 {PREVIEW_MP3}（{got:.2f}s / {PREVIEW_MP3.stat().st_size/1024:.0f} KB）")
    if abs(got - total) > 0.35:
        print(f"[WARN] 试听轨时长 {got:.2f}s 与时间轴 {total:.2f}s 偏差过大，字幕可能不同步")

    # 4) 字幕（时间轴 = 试听轨）
    mod.SUBTITLE_PATH = SUBTITLE_V3          # 复用 write_subtitles_v2，只换输出路径
    mod.write_subtitles_v2(rows)

    PREVIEW_PLAN.write_text(json.dumps({
        "episode_id": "ep05_operation_mincemeat",
        "kind": "preview_voice_v3",
        "note": "试听轨时间轴（tempo=1.0，段间 0.08s）。成片字幕由 11_assemble 按真实 tempo 重算。",
        "tail_pad_sec": TAIL_PAD,
        "total": round(total, 3),
        "audio": str(PREVIEW_MP3),
        "subtitles": str(SUBTITLE_V3),
        "scenes": rows,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[A] 时间轴 -> {PREVIEW_PLAN}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
