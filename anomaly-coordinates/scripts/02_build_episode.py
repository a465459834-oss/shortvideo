#!/usr/bin/env python3
"""
02_build_episode.py
《异常坐标》剧本生成与声画同步流水线：
  1) 从 topics.db 读取指定选题（--id 或 --ep）
  2) 抓取英文维基百科完整正文
  3) 调用兼容 OpenAI 格式的大模型（本地 Ollama 或云端）生成四幕破案流口播 + 5 节点 timeline.json
  4) （可选，默认开启）调用免费 edge-tts 逐节点合成沉稳纪录片配音，精确回填真实毫秒 duration，并导出 subtitles.srt
  5) 归档至 data/episodes/<ep_code>/ 并更新数据库状态为 'scripted'

用法示例:
  python scripts/02_build_episode.py --ep ep02
  python scripts/02_build_episode.py --id 2 --skip-tts
  python scripts/02_build_episode.py --ep ep01 --tts-only   # 仅对已有 timeline.json 合成配音与同步时长
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config.yaml"

SYSTEM_PROMPT = """你是《异常坐标》纪录片级短视频栏目的总编剧兼地理数据可视化导演。
你的任务是将英文维基百科档案，改编为适合 90-110 秒竖屏（9:16）的高留存“四幕破案流”地图推演数据包。

必须严格遵守以下创作与平台合规规范：
1. 【四幕结构与 5 个时空节点强绑定】：
   - 节点 1（act="01 悬念钩子"）：前 5 秒必有强反差地理/数据悬念，宏观或标志性坐标切入。
   - 节点 2（act="02 致命死角"）：揭示看似微小却埋下系统性灾难伏笔的工程、地理或制度死角。
   - 节点 3（act="03 多米诺高潮·触发"）：临界点引爆，第一波物理或经济连锁反应开始。
   - 节点 4（act="03 多米诺高潮·失控"）：局面彻底失控，关键物理/金融/地理数据剧烈飙升或断崖暴跌。
   - 节点 5（act="04 神级反转"）：出人意料的结局、反常识生还奇迹或跨越数十年的深远余波，并给出理性克制的金句收尾。
2. 【口播节奏与字数】：
   - 全片 5 个节点的 narration 总字数严格控制在 420-480 个汉字之间（每节点约 75-100 字），沉稳、冷静、高密度纪录片风格，禁止浮夸营销号语气（如“家人们谁懂啊”“太可怕了”）。
3. 【平台审核合规与脱敏】：
   - 严禁使用血腥、暴力、直白描写尸骸或惨状的敏感词；涉及人员伤亡时采用克制、客观、档案化的中性表达（如“造成逾千名居民受重创”“陷入永久沉寂”“载有伪造公文的特殊载体”）。
4. 【地理坐标与景别节奏】：
   - coords 必须是精确的 [lat, lon] 浮点数数组；若事件集中在局部区域，请设计“宏观州/国级(zoom 6-8) -> 俯冲现场(zoom 12-14) -> 关联地标/周边水系或矿区(zoom 13-15)”的镜头景别推进，避免 5 个节点经纬度完全一动不动。
   - 局部微观地理事件（湖泊/矿区/飞地/城市）推荐 basemap="satellite_dark"；跨国/跨洋大尺度航线推荐 basemap="dark"。
5. 【动态数据可视化组件】：
   - 优先提炼一条贯穿 5 个节点的真实量化指标（如水深米数、气体浓度/扩散公里数、面积平方公里、损失亿美元、人口数），chart_type 设为 "line"（连续变化）或 "bar"（阶段对比）；
   - 若事件确无合理数值曲线，可将 chart_type 设为 "none"，严禁生造虚假数据。
6. 【公有领域考据搜图词】：
   - 提供 3 个精准英文检索词（wikimedia_queries），优先对应历史老照片、报纸档案或地质/工程剖面图，便于在 Wikimedia Commons 查找无版权风险素材。

输出格式要求：
必须仅输出一个合法的 JSON 对象（不要输出任何额外说明或 Markdown 解释），结构如下：
{
  "meta": {
    "ep_code": "epXX_xxx",
    "title": "主标题（16字以内）",
    "subtitle": "副标题/档案编号说明",
    "unit": "单元名称",
    "basemap": "satellite_dark 或 dark",
    "chart_type": "line 或 bar 或 none",
    "chart_label": "图表指标名称（如：湖泊最大水深）",
    "chart_unit": "指标单位（如：m / km / 万人 / 亿美元）",
    "wikimedia_queries": [
      {"query": "英文检索词1", "usage": "建议用于第X幕画中画，说明找什么图"},
      {"query": "英文检索词2", "usage": "建议用于第X幕画中画，说明找什么图"},
      {"query": "英文检索词3", "usage": "建议用于第X幕画中画，说明找什么图"}
    ],
    "cn_check_keywords": ["中文防撞车检索词1", "中文防撞车检索词2"]
  },
  "nodes": [
    {
      "act": "01 悬念钩子",
      "date": "1980.11.20 05:30",
      "location": "美国路易斯安那州 · 佩尼厄湖",
      "coords": [29.9805, -91.9712],
      "zoom": 13,
      "tag": "物理失控 // ARCHIVE 01",
      "title": "节点短标题（12字以内）",
      "desc": "两行以内的精炼屏幕因果字幕（38字以内）",
      "metric": "核心琥珀黄指标（如：水深 3.0m · 钻头直径 35cm）",
      "chart_label": "最大水深",
      "chart_value": 3.0,
      "narration": "本节点逐句口播稿（75-100字）",
      "duration": 18000
    }
  ]
}
"""


def load_config(config_path: Path = DEFAULT_CONFIG) -> Dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_path(rel_or_abs: str) -> Path:
    p = Path(rel_or_abs)
    return p if p.is_absolute() else (PROJECT_ROOT / p)


def get_topic_from_db(conn: sqlite3.Connection, topic_id: Optional[int], ep_query: Optional[str]) -> sqlite3.Row:
    if topic_id is not None:
        row = conn.execute("SELECT * FROM topics WHERE id = ?", (topic_id,)).fetchone()
    elif ep_query:
        q = ep_query.strip().lower()
        row = conn.execute(
            "SELECT * FROM topics WHERE LOWER(ep_code) = ? OR LOWER(ep_code) LIKE ? ORDER BY id ASC LIMIT 1",
            (q, f"{q}%"),
        ).fetchone()
    else:
        row = conn.execute("SELECT * FROM topics WHERE status = 'pending' ORDER BY id ASC LIMIT 1").fetchone()

    if not row:
        raise SystemExit(f"[ERROR] 未在 topics.db 中找到匹配选题 (id={topic_id}, ep={ep_query})。请先运行 01_mine_topics.py --init-only。")
    return row


def fetch_wiki_fulltext(title_en: str, cfg: Dict[str, Any], fallback_summary: str) -> str:
    """抓取英文维基百科完整纯文本正文（截断至前 14,000 字符以适配主流上下文窗口）。"""
    wiki_cfg = cfg["wikipedia"]
    headers = {"User-Agent": wiki_cfg["user_agent"]}
    params = {
        "action": "query",
        "titles": title_en,
        "prop": "extracts",
        "explaintext": 1,
        "redirects": 1,
        "format": "json",
    }
    try:
        resp = requests.get(wiki_cfg["api_endpoint"], params=params, headers=headers, timeout=25)
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", {})
        for page in pages.values():
            extract = (page.get("extract") or "").strip()
            if extract:
                print(f"[WIKI] 成功抓取英文正文: {title_en} ({len(extract)} 字符)")
                return extract[:14000]
    except requests.RequestException as exc:
        print(f"[WARN] 维基百科正文抓取失败，将回退使用数据库摘要: {exc}")
    return fallback_summary


def extract_json_payload(raw_text: str) -> Dict[str, Any]:
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    return json.loads(cleaned)


def load_knowledge_base(cfg: Dict[str, Any]) -> str:
    """加载 V2 生产知识库（knowledge/production_playbook.md），供每次生成新剧集时注入大模型上下文。"""
    kb_rel = cfg.get("project", {}).get("knowledge_base", "knowledge/production_playbook.md")
    kb_path = resolve_path(kb_rel)
    if kb_path.exists():
        text = kb_path.read_text(encoding="utf-8").strip()
        print(f"[KB] 已自动加载生产经验知识库: {kb_path} ({len(text)} 字符)")
        return text
    print(f"[WARN] 未找到生产知识库文件: {kb_path}，将仅使用内置默认提示词。")
    return ""


def call_llm_for_episode(topic: sqlite3.Row, wiki_text: str, cfg: Dict[str, Any]) -> Dict[str, Any]:
    from openai import OpenAI

    llm_cfg = cfg["llm"]
    base_url = os.environ.get("LLM_BASE_URL") or llm_cfg["base_url"]
    api_key = os.environ.get("LLM_API_KEY") or os.environ.get("OPENAI_API_KEY") or llm_cfg["api_key"]
    model = os.environ.get("LLM_MODEL") or llm_cfg["model"]

    client = OpenAI(base_url=base_url, api_key=api_key, timeout=float(llm_cfg.get("timeout", 120)))
    kb_text = load_knowledge_base(cfg)
    system_content = SYSTEM_PROMPT
    if kb_text:
        system_content += f"\n\n=== 必须严格遵守的《异常坐标》V2 生产经验知识库 ===\n{kb_text}\n=== 知识库结束 ==="

    user_prompt = f"""请基于以下档案信息，并严格遵守 V2 生产经验知识库（禁止百科流水账开局、前 3 秒反常识强钩子、高密度悬疑节奏、平台合规脱敏），生成《异常坐标》单期完整 JSON 数据包：

- 期数编号 (ep_code): {topic['ep_code']}
- 单元归属 (unit): {topic['unit']}
- 中文标题: {topic['title_zh'] or topic['title_en']}
- 英文词条: {topic['title_en']}
- 事件年份: {topic['event_year']}
- 核心坐标: [{topic['lat']}, {topic['lon']}]
- 差异化切入视角 (angle_hook): {topic['angle_hook'] or '聚焦时空因果链与关键物理/系统指标变化'}
- 档案摘要: {topic['summary']}

--- 英文维基百科正文资料 ---
{wiki_text}
--- 资料结束 ---

请严格输出 5 个时空节点的合法 JSON，不要附带任何额外解释文字。"""

    print(f"[LLM] 正在调用模型 {model} @ {base_url} ...")
    kwargs: Dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": float(llm_cfg.get("temperature", 0.45)),
    }
    try:
        resp = client.chat.completions.create(response_format={"type": "json_object"}, **kwargs)
    except Exception:
        # 部分本地 Ollama / 开源模型不支持 response_format，自动降级重试
        resp = client.chat.completions.create(**kwargs)

    raw_content = resp.choices[0].message.content or ""
    payload = extract_json_payload(raw_content)

    # 基础结构校验与补齐
    nodes = payload.get("nodes")
    if not isinstance(nodes, list) or len(nodes) < 3:
        raise ValueError(f"LLM 返回的 nodes 不合法或节点数过少: {len(nodes) if isinstance(nodes, list) else type(nodes)}")

    meta = payload.setdefault("meta", {})
    meta.setdefault("ep_code", topic["ep_code"])
    meta.setdefault("title", topic["title_zh"] or topic["title_en"])
    meta.setdefault("unit", topic["unit"])
    meta.setdefault("basemap", "satellite_dark")
    meta.setdefault("chart_type", "line")

    for idx, n in enumerate(nodes, start=1):
        coords = n.get("coords")
        if not isinstance(coords, list) or len(coords) != 2:
            n["coords"] = [float(topic["lat"]), float(topic["lon"])]
        else:
            n["coords"] = [float(coords[0]), float(coords[1])]
        n["zoom"] = int(n.get("zoom", 11))
        n["duration"] = int(n.get("duration", 18000))
        n.setdefault("act", f"0{min(idx, 4)} 推演节点")
        n.setdefault("tag", f"{meta['unit']} // NODE 0{idx}")
        n.setdefault("narration", n.get("desc", ""))

    return payload


def estimate_zh_duration_ms(text: str, rate_str: str = "+15%") -> int:
    """无音频解析器时的兜底估算（按 1.0x 约 4.1 字/秒，结合语速系数）。"""
    chars = len(re.sub(r"\s+", "", text))
    rate_match = re.search(r"([+-]?\d+)%", rate_str or "")
    factor = 1.0 + (int(rate_match.group(1)) / 100.0) if rate_match else 1.15
    cps = 4.1 * max(factor, 0.5)
    return max(3500, int((chars / cps) * 1000))


def probe_audio_duration_ms(mp3_path: Path, fallback_text: str, rate_str: str) -> int:
    """精确读取 MP3 时长（毫秒）：优先 mutagen，其次 ffprobe，最后估算。"""
    try:
        from mutagen.mp3 import MP3

        audio = MP3(str(mp3_path))
        if audio.info and audio.info.length > 0:
            return int(round(audio.info.length * 1000))
    except Exception:
        pass

    ffprobe = shutil.which("ffprobe")
    if ffprobe:
        try:
            out = subprocess.check_output(
                [
                    ffprobe,
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(mp3_path),
                ],
                text=True,
                timeout=10,
            ).strip()
            if out:
                return int(round(float(out) * 1000))
        except Exception:
            pass

    return estimate_zh_duration_ms(fallback_text, rate_str)


async def _synthesize_edge_tts(text: str, out_path: Path, voice: str, rate: str, pitch: str) -> None:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(str(out_path))


def format_srt_time(ms: int) -> str:
    ms = max(0, int(ms))
    hours = ms // 3_600_000
    minutes = (ms % 3_600_000) // 60_000
    seconds = (ms % 60_000) // 1000
    millis = ms % 1000
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def split_caption_lines(narration: str, max_chars: int = 18) -> List[str]:
    """将口播段落按标点拆分为适合竖屏阅读的短字幕行。"""
    raw_clauses = [c.strip() for c in re.split(r"[。！？；!?;，,]+", narration) if c.strip()]
    lines: List[str] = []
    for clause in raw_clauses:
        if len(clause) <= max_chars:
            lines.append(clause)
        else:
            for i in range(0, len(clause), max_chars):
                lines.append(clause[i : i + max_chars])
    return lines or [narration.strip()]


def build_srt_from_nodes(nodes: List[Dict[str, Any]]) -> str:
    """根据每个节点的精确音频时长与总时长，生成时间轴对齐的 SRT 字幕。"""
    srt_blocks: List[str] = []
    cue_idx = 1
    cursor_ms = 0

    for node in nodes:
        narration = (node.get("narration") or node.get("desc") or "").strip()
        node_total_ms = int(node.get("duration", 15000))
        audio_ms = int(node.get("audio_duration_ms", node_total_ms))
        lines = split_caption_lines(narration)
        total_chars = sum(len(l) for l in lines) or 1

        inner_cursor = cursor_ms
        for i, line in enumerate(lines):
            if i == len(lines) - 1:
                end_ms = cursor_ms + audio_ms
            else:
                share = max(600, int(round(audio_ms * (len(line) / total_chars))))
                end_ms = min(cursor_ms + audio_ms, inner_cursor + share)
            srt_blocks.append(f"{cue_idx}\n{format_srt_time(inner_cursor)} --> {format_srt_time(end_ms)}\n{line}\n")
            cue_idx += 1
            inner_cursor = end_ms

        cursor_ms += node_total_ms

    return "\n".join(srt_blocks)


def find_ffmpeg() -> Optional[str]:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def merge_node_audios(node_files: List[Tuple[Path, int]], padding_ms: int, out_full_mp3: Path) -> None:
    """将各节点 MP3 拼合为完整音轨；优先使用系统或 imageio-ffmpeg 内置 ffmpeg 精确插入节点间静音缓冲。"""
    ffmpeg = find_ffmpeg()
    if ffmpeg and node_files:
        inputs: List[str] = []
        filter_parts: List[str] = []
        concat_inputs: List[str] = []
        pad_sec = padding_ms / 1000.0

        for idx, (fp, _) in enumerate(node_files):
            inputs.extend(["-i", str(fp)])
            filter_parts.append(f"[{idx}:a]apad=pad_dur={pad_sec:.3f}[a{idx}]")
            concat_inputs.append(f"[a{idx}]")

        filter_complex = ";".join(filter_parts) + f";{''.join(concat_inputs)}concat=n={len(node_files)}:v=0:a=1[outa]"
        cmd = [ffmpeg, "-y", *inputs, "-filter_complex", filter_complex, "-map", "[outa]", "-c:a", "libmp3lame", "-b:a", "192k", str(out_full_mp3)]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f"[TTS] 已通过 ffmpeg 合成精确对齐总音轨: {out_full_mp3}")
            return
        except subprocess.CalledProcessError as exc:
            print(f"[WARN] ffmpeg 音轨拼合失败，回退为直接拼接: {exc}")

    # 无 ffmpeg 时直接按顺序二进制拼接 MP3 帧（edge-tts 统一采样率/码率）
    with open(out_full_mp3, "wb") as fout:
        for fp, _ in node_files:
            fout.write(fp.read_bytes())
    print(f"[TTS] 已合成总音轨（无静音填充，安装 ffmpeg 后支持节点缓冲静音）: {out_full_mp3}")


def run_tts_sync(payload: Dict[str, Any], ep_dir: Path, cfg: Dict[str, Any]) -> bool:
    """执行 edge-tts 逐节点合成并精确回填 timeline.json 的 duration。"""
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        print("[WARN] 未安装 edge-tts，跳过配音同步。请运行: pip install edge-tts mutagen")
        return False

    tts_cfg = cfg.get("tts", {})
    voice = tts_cfg.get("voice", "zh-CN-YunjianNeural")
    rate = tts_cfg.get("rate", "+15%")
    pitch = tts_cfg.get("pitch", "-2Hz")
    padding_ms = int(tts_cfg.get("node_padding_ms", 450))

    audio_dir = ep_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    node_files: List[Tuple[Path, int]] = []

    print(f"[TTS] 启动 edge-tts 声画同步 (voice={voice}, rate={rate}, padding={padding_ms}ms)...")
    for idx, node in enumerate(payload["nodes"], start=1):
        narration = (node.get("narration") or node.get("desc") or "").strip()
        out_mp3 = audio_dir / f"node_{idx:02d}.mp3"
        asyncio.run(_synthesize_edge_tts(narration, out_mp3, voice, rate, pitch))
        audio_ms = probe_audio_duration_ms(out_mp3, narration, rate)
        node["audio_file"] = f"audio/{out_mp3.name}"
        node["audio_duration_ms"] = audio_ms
        node["duration"] = audio_ms + padding_ms
        node_files.append((out_mp3, audio_ms))
        print(f"  -> 节点 {idx:02d} [{node.get('title')}]: 音频 {audio_ms/1000:.2f}s => 镜头 {node['duration']/1000:.2f}s")

    merge_node_audios(node_files, padding_ms, audio_dir / "narration_full.mp3")

    srt_content = build_srt_from_nodes(payload["nodes"])
    srt_path = ep_dir / "subtitles.srt"
    srt_path.write_text(srt_content, encoding="utf-8")
    print(f"[TTS] 已生成同步字幕文件: {srt_path}")
    return True


def render_script_markdown(payload: Dict[str, Any], topic: Optional[sqlite3.Row]) -> str:
    meta = payload.get("meta", {})
    nodes = payload.get("nodes", [])
    total_ms = sum(int(n.get("duration", 0)) for n in nodes)
    total_chars = sum(len(re.sub(r"\s+", "", n.get("narration", ""))) for n in nodes)

    lines = [
        f"# 《异常坐标》{meta.get('title', '未命名剧集')}",
        "",
        f"- **期数编号**：`{meta.get('ep_code', '')}`",
        f"- **所属单元**：{meta.get('unit', '')}",
        f"- **推荐底图**：`{meta.get('basemap', 'satellite_dark')}` | **图表组件**：`{meta.get('chart_type', 'line')}`（{meta.get('chart_label', '')} / {meta.get('chart_unit', '')}）",
        f"- **总字数**：约 {total_chars} 字 | **预计成片时长**：{total_ms / 1000:.1f} 秒",
    ]
    if topic and topic["wiki_url"]:
        lines.append(f"- **维基档案来源**：{topic['wiki_url']}")

    lines.extend(["", "## 一、四幕破案流逐句口播稿（与时间轴强绑定）", ""])
    cursor_ms = 0
    for idx, n in enumerate(nodes, start=1):
        dur = int(n.get("duration", 15000))
        start_s = cursor_ms / 1000.0
        end_s = (cursor_ms + dur) / 1000.0
        cursor_ms += dur
        coords = n.get("coords", [0, 0])
        lines.extend(
            [
                f"### 节点 {idx:02d}｜{n.get('act', '')} · {n.get('title', '')}",
                f"> **时间窗**：`{start_s:05.1f}s – {end_s:05.1f}s`（{dur/1000:.2f}s） | **档案时刻**：`{n.get('date', '')}` | **坐标**：`{coords[0]:.4f}, {coords[1]:.4f}` (Zoom {n.get('zoom', 12)})",
                f"> **核心指标**：`{n.get('metric', '')}` | **图表数值**：`{n.get('chart_label', '')} = {n.get('chart_value', '')}`",
                "",
                n.get("narration", "").strip(),
                "",
            ]
        )

    lines.extend(["## 二、非标考据红线：画中画历史素材搜图词（优先 Wikimedia Commons 公有领域）", ""])
    queries = meta.get("wikimedia_queries", [])
    if queries:
        for i, q in enumerate(queries, start=1):
            if isinstance(q, dict):
                q_str = q.get("query", "")
                usage = q.get("usage", "画中画考据素材")
            else:
                q_str = str(q)
                usage = "画中画考据素材"
            encoded = urllib.parse.quote_plus(q_str)
            wm_url = f"https://commons.wikimedia.org/w/index.php?search={encoded}&title=Special:MediaSearch&type=image"
            lines.append(f"{i}. **`{q_str}`** — {usage}")
            lines.append(f"   - Wikimedia Commons 直达检索：{wm_url}")
    else:
        lines.append("- （暂无自动生成检索词，请结合英文词条标题前往 Wikimedia Commons 检索历史旧照或工程剖面图）")

    cn_kws = meta.get("cn_check_keywords") or [meta.get("title", "")]
    lines.extend(
        [
            "",
            "## 三、发布前 3 分钟人工防撞车复核清单",
            "",
            f"- [ ] 在抖音 / B站 / 小红书搜索关键词：`{'` / `'.join(cn_kws)}`（确认近 90 天无现象级热梗撞车）",
            "- [ ] 已下载 2–3 张真实历史旧照 / 报纸剪报 / 工程剖面图（准备画中画叠加）",
            "- [ ] 剪映合成后在 10 分钟内同步首发全平台，锁死最早原创时间戳",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="《异常坐标》四幕剧本生成与 TTS 声画同步")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="config.yaml 路径")
    parser.add_argument("--id", type=int, default=None, help="topics.db 中的选题 ID")
    parser.add_argument("--ep", type=str, default=None, help="期数编号或前缀（如 ep01 / ep02_lake_nyos）")
    parser.add_argument("--skip-tts", action="store_true", help="跳过 edge-tts 配音与时长同步")
    parser.add_argument("--tts-only", action="store_true", help="不调用大模型，直接对已有 timeline.json 重新合成配音并回填精确时长")
    args = parser.parse_args()

    cfg = load_config(args.config)
    db_path = resolve_path(cfg["project"]["db_path"])
    episodes_root = resolve_path(cfg["project"]["episodes_dir"])

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    topic = get_topic_from_db(conn, args.id, args.ep)

    ep_code = topic["ep_code"]
    ep_dir = episodes_root / ep_code
    ep_dir.mkdir(parents=True, exist_ok=True)
    timeline_path = ep_dir / "timeline.json"
    script_path = ep_dir / "script.md"

    print(f"[BUILD] 目标期数: {ep_code} | {topic['title_zh'] or topic['title_en']}")

    if args.tts_only:
        if not timeline_path.exists():
            raise SystemExit(f"[ERROR] --tts-only 需要已有文件: {timeline_path}")
        payload = json.loads(timeline_path.read_text(encoding="utf-8"))
        print(f"[LOAD] 已加载现有 timeline.json ({len(payload.get('nodes', []))} 个节点)")
    else:
        wiki_text = fetch_wiki_fulltext(topic["title_en"], cfg, topic["summary"] or "")
        payload = call_llm_for_episode(topic, wiki_text, cfg)

    tts_enabled = cfg.get("tts", {}).get("enabled", True) and not args.skip_tts
    if tts_enabled or args.tts_only:
        run_tts_sync(payload, ep_dir, cfg)

    timeline_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    script_md = render_script_markdown(payload, topic)
    script_path.write_text(script_md, encoding="utf-8")

    conn.execute("UPDATE topics SET status = 'scripted' WHERE id = ?", (topic["id"],))
    conn.commit()
    conn.close()

    print(f"\n[DONE] 剧集数据包已生成至: {ep_dir}")
    print(f"  - timeline.json : {timeline_path}")
    print(f"  - script.md     : {script_path}")
    print("  - 数据库状态已更新为 'scripted'")


if __name__ == "__main__":
    main()
