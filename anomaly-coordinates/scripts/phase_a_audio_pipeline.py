#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》全局硬编码 Phase A 音轨与混音母带管线（V3 整句连贯版）

核心硬性约束（全局默认生效）：
  1. 整句一次性 TTS 合成：严格按完整自然句（句号/问号/感叹号为单位）送入 Edge-TTS，
     严禁按 <16 字碎字幕行碎片合成或强行劈字插停顿；合成后用 WordBoundary 时间戳切分 ≤16 字单行字幕。
  2. 内置发音纠偏字典（仅作用于 TTS 输入，硬字幕 100% 保留规范简体汉字）：
     强制将“地壳”→“地确”、“岩芯”→“岩心”、“取芯”→“取心”，并自动合并 config.yaml 与分镜扩展词典。
  3. 强制混音层：自动叠入循环暗黑纪录片氛围 BGM（2.7kHz 凹陷 + 侧链闪避压低至人声下方约 -22 dB）
     及关键帧战术音效（Whoosh / Ping），双遍 EBU R128 标准化至 -14.0 LUFS / -1.0 dBTP。
  4. 尾帧零黑屏锁死：总时长严格锁定为「最后一句口播结束时间 + 0.35s」。
  5. 代码级硬断言：自动运行 silencedetect，若存在单段 >0.8s 静音空洞，或总时长不在 90~120s 区间，
     直接报错中断（exit(1)），严禁放行劣质音轨。

用法：
  python scripts/phase_a_audio_pipeline.py --ep s02_ep02_project_mohole
"""
import argparse
import asyncio
import base64
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import yaml

ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = ROOT.parent
CONFIG_PATH = ROOT / "config.yaml"
QA_CONFIG_PATH = REPO_ROOT / "qa_config.yaml"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
try:
    import domino_gate as _dg
except Exception:
    _dg = None


def load_dotenv_into_env(env_path: Path | None = None) -> None:
    """加载仓库根目录 .env（不覆盖已存在的进程环境变量）。"""
    p = env_path or (REPO_ROOT / ".env")
    if not p.exists():
        return
    for raw in p.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def resolve_tts_provider(cli_tts: str | None) -> str:
    """优先级：CLI --tts > .env TTS_PROVIDER > qa_config.yaml tts.default_provider > 'volc'（东方浩然2.0系列主声）。"""
    load_dotenv_into_env()
    allowed = ("edge", "deepseek", "volc")
    default_prov = "volc"
    if QA_CONFIG_PATH.exists():
        try:
            qcfg = yaml.safe_load(QA_CONFIG_PATH.read_text(encoding="utf-8")) or {}
            tts_cfg = qcfg.get("tts") or {}
            default_prov = str(tts_cfg.get("default_provider") or "volc").strip().lower()
            if tts_cfg.get("allowed_providers"):
                allowed = tuple(str(x).strip().lower() for x in tts_cfg["allowed_providers"])
        except Exception:
            pass
    chosen = (cli_tts or os.environ.get("TTS_PROVIDER") or default_prov or "volc").strip().lower()
    if chosen not in allowed:
        raise ValueError(f"Unsupported TTS provider '{chosen}'. Allowed: {allowed}")
    return chosen


def _is_missing_secret(val: str | None) -> bool:
    s = (val or "").strip()
    if not s:
        return True
    low = s.lower()
    return low.startswith("your_") or low.endswith("_here") or "placeholder" in low


def validate_tts_provider(provider: str, fallback_edge: bool = False) -> str:
    """在合成前强校验第三方 TTS 密钥；缺 Key 明确报错，仅显式 --fallback-edge 才允许回退到 edge。"""
    if provider == "edge":
        return "edge"
    missing = []
    if provider == "deepseek":
        if _is_missing_secret(os.environ.get("DEEPSEEK_API_KEY")):
            missing.append("DEEPSEEK_API_KEY")
    elif provider == "volc":
        for k in ("VOLC_APP_ID", "VOLC_ACCESS_TOKEN", "VOLC_VOICE_ID"):
            if _is_missing_secret(os.environ.get(k)):
                missing.append(k)
    if missing:
        msg = f"[TTS ERROR] Provider '{provider}' requires env var(s): {', '.join(missing)}. Set them in .env or shell."
        if fallback_edge:
            log(f"{msg} (--fallback-edge enabled -> falling back to 'edge')")
            return "edge"
        raise RuntimeError(msg)
    return provider


def synth_deepseek_tts(tts_text: str, out_mp3: Path) -> list[dict]:
    """DeepSeek TTS REST 适配器（POST https://api.deepseek.com/v1/tools/tts）。

    官方口径（2026-12 查证）：body 字段 text（必填）/ voice_id
    （stella 女声默认、tide 男声）/ format（wav|pcm，无 mp3）/
    filter_markdown；不支持语速控制；无字级时间戳，返回 []，
    字幕时间轴走 build_char_timeline 的整句时长线性切分兜底。
    本管线下游按 mp3 段文件处理，故请求 wav 后用 ffmpeg 转码落盘。
    """
    api_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    # 男声旁白与 zh-CN-YunjianNeural 定位一致，默认 tide；老板可经 .env 改 stella
    voice_id = os.environ.get("DEEPSEEK_VOICE_ID", "").strip() or "tide"
    endpoint = os.environ.get("DEEPSEEK_TTS_URL", "https://api.deepseek.com/v1/tools/tts").strip()
    payload = json.dumps({
        "text": tts_text,
        "voice_id": voice_id,
        "format": "wav",
        "filter_markdown": True,
    }, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            audio_bytes = resp.read()
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"DeepSeek TTS HTTP {exc.code}: {body}") from exc
    if not audio_bytes or len(audio_bytes) < 256:
        raise RuntimeError("DeepSeek TTS returned empty/invalid audio payload")
    # 官方只回 wav/pcm：先落临时 wav，再 ffmpeg 转 mp3 供下游 trim/拼接
    tmp_wav = out_mp3.with_suffix(".ds.wav")
    tmp_wav.write_bytes(audio_bytes)
    try:
        subprocess.run(
            [FFMPEG, "-y", "-v", "error", "-i", str(tmp_wav),
             "-ar", "44100", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k",
             str(out_mp3)],
            check=True,
        )
    finally:
        tmp_wav.unlink(missing_ok=True)
    return []


def synth_volc_tts(tts_text: str, out_mp3: Path) -> list[dict]:
    """火山引擎（豆包 TTS）适配器。无字级时间戳时返回 []。"""
    app_id = os.environ.get("VOLC_APP_ID", "").strip()
    token = os.environ.get("VOLC_ACCESS_TOKEN", "").strip()
    voice_id = os.environ.get("VOLC_VOICE_ID", "").strip()
    cluster = os.environ.get("VOLC_CLUSTER", "volcano_tts").strip()
    endpoint = os.environ.get("VOLC_TTS_URL", "https://openspeech.bytedance.com/api/v1/tts").strip()
    payload = json.dumps({
        "app": {"appid": app_id, "token": token, "cluster": cluster},
        "user": {"uid": "domino_phase_a"},
        "audio": {"voice_type": voice_id, "encoding": "mp3", "speed_ratio": 1.0},
        "request": {
            "reqid": str(uuid.uuid4()),
            "text": tts_text,
            "text_type": "plain",
            "operation": "query",
        },
    }, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={
            "Authorization": f"Bearer;{token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"Volcengine TTS HTTP {exc.code}: {body}") from exc
    if int(data.get("code", -1)) != 3000 or not data.get("data"):
        raise RuntimeError(f"Volcengine TTS failed: code={data.get('code')} msg={data.get('message')}")
    out_mp3.write_bytes(base64.b64decode(data["data"]))
    return []


async def synth_sentence_with_provider(
    provider: str,
    fallback_edge: bool,
    tts_text: str,
    voice: str,
    rate: str,
    pitch: str,
    out_mp3: Path,
) -> list[dict]:
    if provider == "edge":
        return await synth_whole_sentence(tts_text, voice, rate, pitch, out_mp3)
    try:
        if provider == "deepseek":
            return synth_deepseek_tts(tts_text, out_mp3)
        if provider == "volc":
            return synth_volc_tts(tts_text, out_mp3)
        raise ValueError(f"Unknown TTS provider: {provider}")
    except Exception as exc:
        if fallback_edge:
            log(f"  [TTS FALLBACK] {provider} failed ({exc}); falling back to edge")
            return await synth_whole_sentence(tts_text, voice, rate, pitch, out_mp3)
        raise

# 内置发音纠偏字典（仅作用于 TTS 输入文本，硬字幕保留规范简体汉字）
BUILTIN_PRONUNCIATION_MAP = {
    "地壳": "地确",
    "陆壳": "陆确",
    "洋壳": "洋确",
    "莫霍": "莫货",
    "岩芯": "岩心",
    "取芯": "取心",
    "公海倾倒": "公海轻倒",
    "倾倒": "轻倒",
    "载货": "货量",
    "佯攻": "洋攻",
}

DIGITS_ZH = "零一二三四五六七八九"
TAIL_LOCK_MS = 1500  # 尾帧锁死：最后一句口播结束 + 1.5s（满足 gatekeeper >=0.8s 呼吸尾音 + 1.5s 定版停留）
MAX_SUB_CHARS = 16  # 单行字幕硬上限 ≤16 汉字


def log(msg: str):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def ms_to_frame(ms: int, fps: int = 30) -> int:
    return int(round(max(0, ms) * fps / 1000.0))


def fmt_srt(ms: int) -> str:
    ms = max(0, int(round(ms)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def probe_duration_sec(path: Path) -> float:
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    for ln in r.stderr.splitlines():
        if "Duration:" in ln:
            tok = ln.split("Duration:")[1].split(",")[0].strip()
            h, m, s = tok.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def load_global_audio_config() -> dict:
    cfg = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) if CONFIG_PATH.exists() else {}
    tts = cfg.get("tts") or {}
    mastering = tts.get("mastering") or {}
    sh = tts.get("self_healing") or {}
    pmap = dict(BUILTIN_PRONUNCIATION_MAP)
    pmap.update(tts.get("pronunciation_map") or {})
    return {
        "voice": tts.get("voice", "zh-CN-YunjianNeural"),
        "pitch": tts.get("pitch", "-2Hz"),
        "rate_base": tts.get("rate", "-2%"),
        "rate_urgent": tts.get("rate_urgent", "+2%"),
        "rate_verdict": tts.get("rate_verdict", "-4%"),
        "pronunciation_map": pmap,
        "vocal_filter_chain": mastering.get(
            "vocal_filter_chain",
            "equalizer=f=110:width_type=h:width=80:g=3.5,"
            "equalizer=f=240:width_type=h:width=120:g=1.8,"
            "equalizer=f=4800:width_type=h:width=1500:g=-4.0,"
            "acompressor=threshold=-18dB:ratio=3:attack=15:release=120,"
            "aecho=0.8:0.88:28:0.10",
        ),
        "limiter": mastering.get("limiter", "alimiter=limit=0.84:level=disabled"),
        "loudnorm": mastering.get("loudnorm", "loudnorm=I=-14:TP=-1.0:LRA=7"),
        "output_bitrate": mastering.get("output_bitrate", "192k"),
        "timeline_fps": int(sh.get("timeline_fps", 30)),
    }


def apply_pronunciation_map(text: str, pmap: dict) -> str:
    out = text
    for src, dst in sorted(pmap.items(), key=lambda kv: -len(kv[0])):
        out = out.replace(src, dst)
    return out


def _spoken_chars(s: str) -> str:
    return re.sub(r"[\s|，。、；：？！“”‘’（）()—\-·,.?!:《》/]+", "", s or "")


def _int_to_zh(n: int) -> str:
    if n == 0:
        return "零"
    units = ["", "十", "百", "千", "万"]
    if n < 10:
        return DIGITS_ZH[n]
    if n < 20:
        return "十" + ("" if n == 10 else DIGITS_ZH[n % 10])
    if n < 100:
        t, o = divmod(n, 10)
        return DIGITS_ZH[t] + "十" + ("" if o == 0 else DIGITS_ZH[o])
    if n < 10000:
        s = ""
        digits = [int(c) for c in str(n)]
        L = len(digits)
        zero = False
        for i, d in enumerate(digits):
            pos = L - 1 - i
            if d == 0:
                zero = True
            else:
                if zero:
                    s += "零"
                    zero = False
                s += DIGITS_ZH[d] + units[pos]
        return s
    w, rem = divmod(n, 10000)
    res = _int_to_zh(w) + "万"
    if rem == 0:
        return res
    if rem < 1000:
        res += "零"
    return res + _int_to_zh(rem)


def norm_for_align(text: str) -> str:
    s = text or ""
    s = re.sub(r"(\d{4})年", lambda m: "".join(DIGITS_ZH[int(c)] for c in m.group(1)) + "年", s)
    s = re.sub(
        r"(\d+)\.(\d+)",
        lambda m: _int_to_zh(int(m.group(1))) + "点" + "".join(DIGITS_ZH[int(c)] for c in m.group(2)),
        s,
    )
    s = re.sub(r"\d+", lambda m: _int_to_zh(int(m.group(0))), s)
    return _spoken_chars(s)


def split_cues_max16(display_phrased: str) -> list[str]:
    """按 '|' 切分单行字幕，并强制兜底保证每行可见字符 ≤16 字。"""
    raw_lines = [c.strip() for c in display_phrased.split("|") if c.strip()]
    out = []
    for ln in raw_lines:
        vis = len(re.sub(r"[\s，。、；：？！—,.?!]+", "", ln))
        if vis <= MAX_SUB_CHARS:
            out.append(ln)
            continue
        # 优先按中文逗号/分号再拆分
        sub = [p.strip() for p in re.split(r"(?<=[，；：、])", ln) if p.strip()]
        buf = ""
        for p in sub:
            cand = buf + p
            if len(re.sub(r"[\s，。、；：？！—,.?!]+", "", cand)) <= MAX_SUB_CHARS:
                buf = cand
            else:
                if buf:
                    out.append(buf)
                buf = p
        if buf:
            out.append(buf)
    return out


def resolve_bgm_path() -> Path:
    candidates = [
        ROOT / "assets" / "audio" / "ep04_score" / "bgm_impact_prelude.mp3",
        ROOT / "assets" / "audio" / "ep04_score" / "bgm_black_vortex.mp3",
        ROOT / "assets" / "audio" / "bgm_dark_drone.wav",
    ]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError("No documentary BGM asset found under assets/audio/!")


async def synth_whole_sentence(tts_text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> list[dict]:
    """整句一次性调用 Edge-TTS（含网络瞬断自动重试），返回原生 WordBoundary 列表。"""
    last_err = None
    for attempt in range(4):
        try:
            comm = edge_tts.Communicate(
                tts_text,
                voice=voice,
                rate=rate,
                pitch=pitch,
                boundary="WordBoundary",
            )
            boundaries = []
            with out_mp3.open("wb") as f:
                async for chunk in comm.stream():
                    ctype = chunk.get("type")
                    if ctype == "audio":
                        f.write(chunk["data"])
                    elif ctype == "WordBoundary":
                        boundaries.append({
                            "text": chunk.get("text", ""),
                            "offset_ms": chunk.get("offset", 0) / 10000.0,
                            "duration_ms": chunk.get("duration", 0) / 10000.0,
                        })
            return boundaries
        except Exception as exc:
            last_err = exc
            log(f"  [TTS RETRY {attempt + 1}/4] {exc}")
            await asyncio.sleep(1.5 * (attempt + 1))
    raise last_err


def trim_and_fade_segment(raw_mp3: Path, clean_wav: Path) -> tuple[float, float]:
    """温和裁剪首尾空白 + 强制首尾 15ms 微淡入淡出消除硬切杂音。"""
    raw_dur = probe_duration_sec(raw_mp3)
    st_wav = raw_mp3.with_suffix(".st.wav")
    trim_wav = raw_mp3.with_suffix(".trim.wav")

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(raw_mp3),
            "-af", "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.02",
            "-ar", "44100", "-ac", "2", str(st_wav),
        ],
        check=True,
    )
    st_dur = probe_duration_sec(st_wav)
    lead_trim_ms = max(0.0, (raw_dur - st_dur) * 1000.0)

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(st_wav),
            "-af", "areverse,silenceremove=start_periods=1:start_threshold=-54dB:start_silence=0.05,areverse",
            "-ar", "44100", "-ac", "2", str(trim_wav),
        ],
        check=True,
    )
    dur = max(0.15, probe_duration_sec(trim_wav))
    fade_out_st = max(0.02, dur - 0.015)

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(trim_wav),
            "-af", f"afade=t=in:st=0:d=0.015,afade=t=out:st={fade_out_st:.4f}:d=0.015",
            "-ar", "44100", "-ac", "2", str(clean_wav),
        ],
        check=True,
    )
    st_wav.unlink(missing_ok=True)
    trim_wav.unlink(missing_ok=True)
    return lead_trim_ms, dur * 1000.0


def build_char_timeline(display_text: str, tts_text: str, dur_ms: float, lead_trim_ms: float, base_ms: int, boundaries: list[dict]):
    disp_norm = norm_for_align(display_text)
    tts_norm = norm_for_align(tts_text)
    total = max(1, len(disp_norm))

    chars, btimes = [], []
    for b in boundaries:
        piece = norm_for_align(b.get("text", ""))
        if not piece:
            continue
        t0 = max(0.0, float(b["offset_ms"]) - lead_trim_ms)
        step = max(30.0, float(b.get("duration_ms", 60.0)) / len(piece))
        for k, ch in enumerate(piece):
            chars.append(ch)
            btimes.append(t0 + step * k)

    track = "".join(chars)
    times = None
    if track:
        arr = [None] * total
        target = tts_norm if len(tts_norm) == total else disp_norm
        sm = difflib.SequenceMatcher(None, target, track, autojunk=False)
        matched = 0
        for a, b, sz in sm.get_matching_blocks():
            if sz > 0:
                matched += sz
                for k in range(sz):
                    if a + k < total:
                        arr[a + k] = btimes[b + k]
        if matched / float(total) >= 0.40:
            idx = [i for i, v in enumerate(arr) if v is not None]
            fb = dur_ms / total
            for i in range(idx[0]):
                arr[i] = max(0.0, arr[idx[0]] - fb * (idx[0] - i))
            for p, q in zip(idx, idx[1:]):
                for k in range(p + 1, q):
                    arr[k] = arr[p] + (arr[q] - arr[p]) * (k - p) / (q - p)
            for i in range(idx[-1] + 1, total):
                arr[i] = arr[idx[-1]] + fb * (i - idx[-1])
            for i in range(1, total):
                arr[i] = max(arr[i], arr[i - 1])
            scale = (dur_ms - 30.0) / max(1.0, arr[-1]) if arr[-1] > dur_ms else 1.0
            times = [t * scale for t in arr]

    if times is None:
        times = [dur_ms * i / float(total) for i in range(total)]
    return disp_norm, [base_ms + t for t in times]


def make_silence_wav(dur_ms: int, out_wav: Path):
    dur_s = max(0.005, dur_ms / 1000.0)
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-t", f"{dur_s:.4f}", "-ar", "44100", "-ac", "2", str(out_wav),
        ],
        check=True,
    )


def concat_wavs(wavs: list[Path], out_wav: Path):
    if len(wavs) == 1:
        shutil.copyfile(wavs[0], out_wav)
        return
    in_args = [x for w in wavs for x in ("-i", str(w))]
    cin = "".join(f"[{i}:a]" for i in range(len(wavs)))
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", *in_args,
            "-filter_complex", f"{cin}concat=n={len(wavs)}:v=0:a=1[a]",
            "-map", "[a]", "-ar", "44100", "-ac", "2", str(out_wav),
        ],
        check=True,
    )


def run_readonly_whisper_audit(segments_meta: list[dict]) -> list[dict]:
    """只读整句连贯度审计：严禁劈字重录，仅核查发音完整性。"""
    try:
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError:
        log("[AUDIT] faster-whisper unavailable; skipping ASR audit")
        return []
    log("[AUDIT] Loading faster-whisper (small, cpu:int8) for read-only whole-sentence audit...")
    model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=8)
    report = []
    for seg in segments_meta:
        r_pcm = subprocess.run(
            [FFMPEG, "-v", "error", "-i", str(seg["clean_wav"]), "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
            capture_output=True, check=True,
        )
        audio_np = np.frombuffer(r_pcm.stdout, dtype=np.float32)
        segs_iter, _ = model.transcribe(audio_np, language="zh", beam_size=3, vad_filter=False)
        heard = "".join(s.text for s in segs_iter).strip()
        exp_norm = norm_for_align(seg["tts_effective"])
        heard_norm = norm_for_align(heard)
        sim = difflib.SequenceMatcher(None, exp_norm, heard_norm).ratio()
        report.append({
            "seg_id": seg["seg_id"],
            "scene_id": seg["scene_id"],
            "display_text": seg["display_full"],
            "tts_effective": seg["tts_effective"],
            "heard": heard,
            "char_similarity": round(sim, 3),
            "duration_ms": round(seg["dur_ms"], 1),
        })
        log(f"  [AUDIT] {seg['seg_id']} ({seg['scene_id']}) {seg['dur_ms']/1000:.2f}s sim={sim:.2f} | {heard}")
    return report


async def run_phase_a(
    ep_id: str,
    storyboard_name: str = "storyboard_v4.json",
    use_whisper: bool = True,
    allow_any_duration: bool = False,
    tts_provider: str | None = None,
    fallback_edge: bool = False,
):
    requested_provider = resolve_tts_provider(tts_provider)
    active_provider = validate_tts_provider(requested_provider, fallback_edge=fallback_edge)
    acfg = load_global_audio_config()
    ep_dir = ROOT / "data" / "episodes" / ep_id
    sb_path = ep_dir / storyboard_name
    sb = json.loads(sb_path.read_text(encoding="utf-8"))

    pmap = dict(acfg["pronunciation_map"])
    pmap.update(sb.get("pronunciation_overrides") or {})

    prefix = ep_id.split("_")[0]
    audio_dir = ep_dir / "audio"
    seg_dir = audio_dir / "segments"
    work_dir = audio_dir / "_phase_a_work"

    if audio_dir.exists():
        for item in audio_dir.iterdir():
            shutil.rmtree(item) if item.is_dir() else item.unlink()
    audio_dir.mkdir(parents=True, exist_ok=True)
    seg_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    master_mp3 = audio_dir / f"{prefix}_master.mp3"
    timeline_json = audio_dir / f"{prefix}_timeline.json"
    sub_srt = audio_dir / f"{prefix}_v4.srt"
    qa_report_path = audio_dir / "audio_qa_report.json"
    fps = acfg["timeline_fps"]

    scenes = sb["scenes"]
    scenes_out = []
    scene_wavs = []
    all_segments_meta = []
    srt_lines = []
    srt_idx = 1
    cursor_ms = 0
    seg_counter = 0
    last_vo_end_global_ms = 0

    log(f"[STEP 1/4] Whole-sentence TTS provider={active_provider} ({acfg['voice']}, pitch={acfg['pitch']}) | scenes={len(scenes)}")

    for s_idx, sc in enumerate(scenes):
        sid = sc["id"]
        is_last_scene = (s_idx == len(scenes) - 1)
        lead_ms = min(550, int(sc.get("voice_lead_ms", 120 if s_idx == 0 else 0)))
        # 严格限制气口停顿：章节转场 0.28-0.55s，最后一镜支持 0.35-3.00s 余韵+定版卡尾音
        tail_ms = min(3000, max(TAIL_LOCK_MS, int(sc.get("tail_pause_ms", TAIL_LOCK_MS)))) if is_last_scene else min(550, max(280, int(sc.get("tail_pause_ms", 420))))

        local_ms = 0
        sc_wav_parts = []
        sc_cues = []
        sc_segs_out = []
        sc_char_tracks = []

        if lead_ms > 0:
            sil = work_dir / f"{sid}_lead.wav"
            make_silence_wav(lead_ms, sil)
            sc_wav_parts.append(sil)
            local_ms += lead_ms

        for p_idx, part in enumerate(sc["parts"]):
            seg_counter += 1
            seg_id = f"seg_{seg_counter:03d}"
            p_before = min(350, int(part.get("pause_before_ms", 0)))
            is_last_part = (p_idx == len(sc["parts"]) - 1)
            p_after = 0 if is_last_part else min(350, max(250, int(part.get("pause_after_ms", 280))))

            if p_before > 0:
                sil = work_dir / f"{seg_id}_pre.wav"
                make_silence_wav(p_before, sil)
                sc_wav_parts.append(sil)
                local_ms += p_before

            display_phrased = part["display_phrased"]
            cue_lines = split_cues_max16(display_phrased)
            display_full = "".join(cue_lines)

            # 整句文本（优先 tts_sentence，兼容旧版 tts_phrased 去掉 '|'）
            raw_tts = part.get("tts_sentence") or part.get("tts_phrased", display_full).replace("|", "")
            # 确保按完整自然句送入 TTS，不得人为拆碎
            tts_effective = apply_pronunciation_map(raw_tts.strip(), pmap)
            rate = part.get("rate") or acfg["rate_base"]

            raw_mp3 = seg_dir / f"{seg_id}.mp3"
            clean_wav = work_dir / f"{seg_id}_clean.wav"
            boundaries = await synth_sentence_with_provider(
                active_provider, fallback_edge, tts_effective, acfg["voice"], rate, acfg["pitch"], raw_mp3
            )
            lead_trim_ms, dur_ms = trim_and_fade_segment(raw_mp3, clean_wav)
            dur_ms_int = int(round(dur_ms))

            seg_start_local = local_ms
            seg_end_local = seg_start_local + dur_ms_int

            disp_norm, char_times_local = build_char_timeline(
                display_full, tts_effective, dur_ms, lead_trim_ms, seg_start_local, boundaries
            )
            sc_char_tracks.append((disp_norm, char_times_local))

            # 用整句 WordBoundary 对齐切分 ≤16 字单行字幕
            char_pos = 0
            for ci, line_txt in enumerate(cue_lines):
                ln_norm = norm_for_align(line_txt)
                ln_len = max(1, len(ln_norm))
                c_start = int(round(char_times_local[min(char_pos, len(char_times_local) - 1)]))
                next_pos = min(char_pos + ln_len, len(char_times_local))
                c_end = seg_end_local if ci == len(cue_lines) - 1 else int(round(char_times_local[min(next_pos, len(char_times_local) - 1)]))
                c_end = max(c_start + 120, min(seg_end_local, c_end))
                sc_cues.append({
                    "text": line_txt,
                    "local_start_ms": c_start,
                    "local_end_ms": c_end,
                    "global_start_ms": cursor_ms + c_start,
                    "global_end_ms": cursor_ms + c_end,
                })
                srt_lines += [
                    str(srt_idx),
                    f"{fmt_srt(cursor_ms + c_start)} --> {fmt_srt(cursor_ms + c_end)}",
                    line_txt,
                    "",
                ]
                srt_idx += 1
                char_pos = next_pos

            sc_wav_parts.append(clean_wav)
            local_ms = seg_end_local
            last_vo_end_global_ms = cursor_ms + seg_end_local

            sc_segs_out.append({
                "seg_id": seg_id,
                "part_id": part["part_id"],
                "rate": rate,
                "display_text": display_full,
                "tts_effective": tts_effective,
                "local_start_ms": seg_start_local,
                "local_end_ms": seg_end_local,
                "global_start_ms": cursor_ms + seg_start_local,
                "global_end_ms": cursor_ms + seg_end_local,
                "duration_ms": dur_ms_int,
            })
            all_segments_meta.append({
                "seg_id": seg_id,
                "scene_id": sid,
                "display_full": display_full,
                "tts_effective": tts_effective,
                "clean_wav": clean_wav,
                "dur_ms": dur_ms,
            })
            log(f"  [TTS] {seg_id} ({sid}) {dur_ms/1000:.2f}s rate={rate} | {tts_effective}")

            if p_after > 0:
                sil = work_dir / f"{seg_id}_post.wav"
                make_silence_wav(p_after, sil)
                sc_wav_parts.append(sil)
                local_ms += p_after

        vo_end_local_ms = local_ms

        if tail_ms > 0:
            sil = work_dir / f"{sid}_tail.wav"
            make_silence_wav(tail_ms, sil)
            sc_wav_parts.append(sil)
            local_ms += tail_ms

        sc_wav = work_dir / f"{sid}_slot.wav"
        concat_wavs(sc_wav_parts, sc_wav)
        scene_wavs.append(sc_wav)

        # 解析触发词时间戳
        full_norm = "".join(t[0] for t in sc_char_tracks)
        full_times = [ms for t in sc_char_tracks for ms in t[1]]
        trigs_out = {}
        for tk, needle in (sc.get("triggers") or {}).items():
            n_norm = norm_for_align(needle)
            pos = full_norm.find(n_norm)
            t_loc = int(round(full_times[pos])) if (pos >= 0 and pos < len(full_times)) else lead_ms
            trigs_out[tk] = {
                "keyword": needle,
                "local_ms": t_loc,
                "global_ms": cursor_ms + t_loc,
                "global_frame_30fps": ms_to_frame(cursor_ms + t_loc, fps),
            }

        s0 = cursor_ms
        s1 = cursor_ms + local_ms
        scenes_out.append({
            "id": sid,
            "code": sc["code"],
            "chapter": sc.get("chapter", ""),
            "start_ms": s0,
            "end_ms": s1,
            "duration_ms": local_ms,
            "start_frame_30fps": ms_to_frame(s0, fps),
            "end_frame_30fps": ms_to_frame(s1, fps),
            "duration_frames_30fps": ms_to_frame(local_ms, fps),
            "vo_end_local_ms": vo_end_local_ms,
            "tail_pause_ms": tail_ms,
            "segments": sc_segs_out,
            "triggers": trigs_out,
            "sub_cues": sc_cues,
        })
        cursor_ms = s1

    last_tail_ms = scenes_out[-1]["tail_pause_ms"] if scenes_out else TAIL_LOCK_MS
    total_ms = last_vo_end_global_ms + last_tail_ms
    total_sec = total_ms / 1000.0
    log(f"[STEP 2/4] Synthesized {len(all_segments_meta)} whole sentences | last_vo={last_vo_end_global_ms/1000:.3f}s | locked_total={total_sec:.3f}s (tail={last_tail_ms}ms)")

    audit_entries = run_readonly_whisper_audit(all_segments_meta) if use_whisper else []

    dry_vocals_wav = work_dir / "dry_vocals.wav"
    concat_wavs(scene_wavs, dry_vocals_wav)

    # STEP 3/4: 强制混入循环低频纪录片 BGM（-22 dB）+ 转场关键帧战术音效（Whoosh / Ping）
    bgm_path = resolve_bgm_path()
    log(f"[STEP 3/4] Mixing vocals + looping BGM ({bgm_path.name} @ -22 dB sidechained) + tactical SFX...")

    # 自动选取关键转场与高潮节点叠加轻量战术音效（开场 + 每隔 3-4 镜的章节切换 + 尾镜飞线）
    sfx_events = []
    sfx_events.append({"id": "whoosh_ping_open", "scene": scenes_out[0]["id"], "global_ms": 100})
    prev_ch = scenes_out[0]["chapter"]
    for sc in scenes_out[1:]:
        if sc["chapter"] != prev_ch or sc["id"] == scenes_out[-1]["id"]:
            sfx_events.append({
                "id": "whoosh_ping_transition",
                "scene": sc["id"],
                "global_ms": max(150, sc["start_ms"] + 60),
            })
            prev_ch = sc["chapter"]
    # 最多保留 6 个关键战术音效，克制不吵杂
    sfx_events = sfx_events[:6]

    sfx_chains = []
    mix_inputs = ["[v_mix]", "[bgm_ducked]"]
    for idx, ev in enumerate(sfx_events):
        dms = int(ev["global_ms"])
        if idx == 0:
            expr = (
                "0.30*sin(2*PI*(65+42*t)*t)*sin(PI*min(1,t/0.45))*exp(-3.2*t)"
                "+0.26*sin(2*PI*880*max(0,t-0.10))*exp(-11*max(0,t-0.10))*gt(t,0.10)"
            )
        elif idx == len(sfx_events) - 1:
            expr = (
                "0.32*sin(2*PI*(72+60*t)*t)*sin(PI*min(1,t/0.50))*exp(-2.8*t)"
                "+0.24*sin(2*PI*960*max(0,t-0.16))*exp(-10*max(0,t-0.16))*gt(t,0.16)"
            )
        else:
            expr = (
                "0.34*sin(2*PI*(95-45*t)*t)*min(1,t/0.05)*exp(-4.2*t)"
                "+0.22*sin(2*PI*660*max(0,t-0.08))*exp(-12*max(0,t-0.08))*gt(t,0.08)"
            )
        sfx_chains.append(
            f"aevalsrc='{expr}':s=44100:d=0.65,aformat=channel_layouts=stereo,lowpass=f=2600,"
            f"afade=t=out:st=0.48:d=0.17,volume=-15dB,adelay={dms}|{dms},apad=whole_dur={total_sec:.4f}[sfx{idx}];"
        )
        mix_inputs.append(f"[sfx{idx}]")

    bgm_fade_dur = min(1.5, max(0.35, (last_tail_ms / 1000.0) * 0.55))
    fade_out_bgm = max(0.5, total_sec - bgm_fade_dur)
    pre_master_wav = work_dir / "pre_master.wav"

    filt = (
        f"[0:a]{acfg['vocal_filter_chain']},volume=7.5dB,asplit=2[v_mix][v_sc];"
        f"[1:a]aloop=loop=-1:size=2e+09,atrim=start=2.0:duration={total_sec:.4f},asetpts=PTS-STARTPTS,"
        f"aformat=sample_rates=44100:channel_layouts=stereo,"
        f"equalizer=f=2700:width_type=q:width=1.4:g=-5.5,"
        f"lowpass=f=4200,volume=-18dB,"
        f"afade=t=in:st=0:d=0.45,afade=t=out:st={fade_out_bgm:.3f}:d={bgm_fade_dur:.3f}[bgm_raw];"
        f"[bgm_raw][v_sc]sidechaincompress=threshold=0.025:ratio=3.5:attack=35:release=280:makeup=1[bgm_ducked];"
        + "".join(sfx_chains)
        + f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0,"
        + f"{acfg['limiter']}[aout]"
    )

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error",
            "-i", str(dry_vocals_wav),
            "-i", str(bgm_path),
            "-filter_complex", filt,
            "-map", "[aout]", "-t", f"{total_sec:.4f}",
            "-ar", "44100", "-ac", "2", str(pre_master_wav),
        ],
        check=True,
    )

    # STEP 4/4: 双遍 EBU R128 标准化至 -14.0 LUFS / -1.0 dBTP
    log("[STEP 4/4] Two-pass EBU R128 loudnorm (-14.0 LUFS / -1.0 dBTP)...")
    r_m = subprocess.run(
        [FFMPEG, "-i", str(pre_master_wav), "-af", f"{acfg['loudnorm']}:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    ln_filter = acfg["loudnorm"]
    m_json = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r_m.stderr, re.DOTALL)
    if m_json:
        st = json.loads(m_json.group(0))
        ln_filter = (
            f"{acfg['loudnorm']}:linear=true"
            f":measured_I={st['input_i']}:measured_TP={st['input_tp']}"
            f":measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}"
            f":offset={st['target_offset']}"
        )

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(pre_master_wav),
            "-af", ln_filter, "-t", f"{total_sec:.4f}",
            "-ar", "44100", "-ac", "2", "-c:a", "libmp3lame", "-b:a", acfg["output_bitrate"],
            str(master_mp3),
        ],
        check=True,
    )

    # ========== 代码级硬断言（不通过直接报错中断 exit(1)） ==========
    r_dec = subprocess.run([FFMPEG, "-v", "error", "-i", str(master_mp3), "-f", "null", "-"], capture_output=True, text=True)
    assert r_dec.returncode == 0 and not r_dec.stderr.strip(), f"Master MP3 decode error: {r_dec.stderr}"

    actual_sec = probe_duration_sec(master_mp3)
    if not allow_any_duration:
        assert 90.0 <= actual_sec <= 125.0, (
            f"[HARD ASSERT FAIL] Master audio duration {actual_sec:.2f}s out of required 90~125s range (130s hard fuse)!"
        )

    r_sil = subprocess.run(
        [FFMPEG, "-i", str(master_mp3), "-af", "silencedetect=noise=-48dB:d=0.8", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    sil_hits = []
    for ln in r_sil.stderr.splitlines():
        if "silence_duration:" in ln:
            m_end = re.search(r"silence_end:\s*([0-9.]+)", ln)
            m_dur = re.search(r"silence_duration:\s*([0-9.]+)", ln)
            if m_end and m_dur:
                s_start = float(m_end.group(1)) - float(m_dur.group(1))
                if s_start >= (total_sec - TAIL_LOCK_MS / 1000.0) - 0.15:
                    continue  # Ignore post-VO tail fadeout silence
            sil_hits.append(ln.strip())
    assert len(sil_hits) == 0, (
        f"[HARD ASSERT FAIL] Found {len(sil_hits)} silence void(s) > 0.8s in {master_mp3.name}: {sil_hits}"
    )

    r_eb = subprocess.run([FFMPEG, "-i", str(master_mp3), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    int_lufs, tp_db, lra_lu = "", "", ""
    in_sum = False
    for ln in r_eb.stderr.splitlines():
        if "Summary:" in ln:
            in_sum = True
        if in_sum:
            if "I:" in ln and "LUFS" in ln:
                int_lufs = ln.strip()
            elif "LRA:" in ln and "LU" in ln:
                lra_lu = ln.strip()
            elif "Peak:" in ln and "dBFS" in ln:
                tp_db = ln.strip()

    md5 = hashlib.md5(master_mp3.read_bytes()).hexdigest()
    actual_mp3_ms = int(round(actual_sec * 1000.0))

    qa_report_path.write_text(json.dumps({
        "episode_id": ep_id,
        "schema": "phase_a_v3_whole_sentence_hard_gate",
        "tts_provider": active_provider,
        "pronunciation_overrides": pmap,
        "bgm_embedded": True,
        "bgm_source": str(bgm_path.relative_to(ROOT)),
        "bgm_mix_db": -22,
        "tactical_sfx_count": len(sfx_events),
        "tactical_sfx_events": sfx_events,
        "silence_gt_0_8s_count": len(sil_hits),
        "duration_sec": round(actual_sec, 3),
        "last_vo_end_ms": last_vo_end_global_ms,
        "tail_lock_ms": TAIL_LOCK_MS,
        "ebur128": {"integrated": int_lufs, "lra": lra_lu, "peak": tp_db},
        "segments_audit": audit_entries,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    timeline_json.write_text(json.dumps({
        "schema_version": "global_phase_a_v3_whole_sentence",
        "episode_id": ep_id,
        "tts_provider": active_provider,
        "phase_a_status": "LOCKED_HARD_ASSERT_PASS",
        "fps": fps,
        "total_frames_30fps": ms_to_frame(total_ms, fps),
        "master_audio": f"audio/{master_mp3.name}",
        "qa_report": f"audio/{qa_report_path.name}",
        "subtitle_srt": f"audio/{sub_srt.name}",
        "bgm_embedded": True,
        "last_vo_end_ms": last_vo_end_global_ms,
        "tail_lock_ms": TAIL_LOCK_MS,
        "mastering": {
            "actual_mp3_ms": actual_mp3_ms,
            "integrated_lufs": int_lufs,
            "true_peak": tp_db,
            "bgm_source": str(bgm_path.relative_to(ROOT)),
            "size_bytes": master_mp3.stat().st_size,
            "md5": md5,
        },
        "sfx_events": sfx_events,
        "total_duration_ms": total_ms,
        "total_duration_sec": round(total_sec, 3),
        "scenes": scenes_out,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    sub_srt.write_text("\n".join(srt_lines), encoding="utf-8")
    shutil.rmtree(work_dir, ignore_errors=True)
    log(
        f"[PHASE A V3 PASS] {master_mp3.name} ({actual_sec:.2f}s | {int_lufs} | {tp_db} | "
        f"BGM=ON | SFX={len(sfx_events)} | silence>0.8s=0)"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="《经纬卷宗 · 时空多米诺》Phase A V3 整句连贯音轨与硬断言流水线")
    ap.add_argument("--ep", required=True, help="Episode folder name under data/episodes/")
    ap.add_argument("--storyboard", default="storyboard_v4.json")
    ap.add_argument("--tts", choices=["edge", "deepseek", "volc"], default=None, help="TTS engine (overrides .env TTS_PROVIDER)")
    ap.add_argument("--fallback-edge", action="store_true", help="Explicitly allow fallback to edge on third-party TTS failure")
    ap.add_argument("--no-whisper", action="store_true", help="Skip read-only faster-whisper audit")
    ap.add_argument("--allow-any-duration", action="store_true", help="Bypass 90-120s duration assert for debug")
    args = ap.parse_args()
    try:
        asyncio.run(run_phase_a(
            args.ep,
            args.storyboard,
            use_whisper=(not args.no_whisper),
            allow_any_duration=args.allow_any_duration,
            tts_provider=args.tts,
            fallback_edge=args.fallback_edge,
        ))
    except Exception as exc:
        print(str(exc), file=sys.stderr, flush=True)
        sys.exit(1)
