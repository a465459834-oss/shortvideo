#!/usr/bin/env bash
# S02E01 科拉超深钻孔 一键渲染（macOS / Linux）
set -e
cd "$(dirname "$0")"
EP="anomaly-coordinates/data/episodes/s02_ep01_kola_borehole/render_v2"
PY="${PYTHON:-python3}"

echo "=== S02E01 科拉超深钻孔 一键渲染 ==="
echo "[0/5] 还原定版音轨（仓库里以 base64 分片存放）"
if [ ! -f "$EP/audio/s02e01_narration_v2.2.mp3" ]; then
  "$PY" -c "import base64,glob,hashlib,pathlib; d=pathlib.Path('$EP/audio'); data=base64.b64decode(''.join(open(f).read() for f in sorted(glob.glob(str(d/'*.b64.part*'))))); (d/'s02e01_narration_v2.2.mp3').write_bytes(data); print(hashlib.sha256(data).hexdigest())"
fi

echo "[1/5] 检查 Python"
"$PY" --version || { echo "没找到 Python3，请先安装 Python 3.10+"; exit 1; }

echo "[2/5] 安装依赖（已装会自动跳过）"
"$PY" -m pip install -r "$EP/requirements.txt"
"$PY" -m playwright install chromium || echo "[提示] Chromium 安装未成功，若本机有 Chrome 可继续；否则检查网络后重跑。"

echo "[3/5] 探针图（每镜3帧，先看画面对不对）"
(cd anomaly-coordinates && "$PY" -m engine.render --episode s02_ep01 --probe --aspect 9x16)
echo "探针图：$EP/output/build_9x16/probe/probe_sheet.png"
read -r -p "画面没大问题按回车继续全量渲染；有问题按 Ctrl+C 停下，把探针图发回调度。" _

echo "[4/5] 双轨全量渲染（60fps，178秒/轨，耗时看机器配置）"
(cd anomaly-coordinates && "$PY" -m engine.render --episode s02_ep01 --full --approved --aspect both)

echo "[5/5] 质检：引擎已自动跑响度实测+Domino-Gate（报告 output/engine_qa_report.json），再跑预检复核"
"$PY" "$EP/qa/qa_check.py" || true
"$PY" domino_gate.py --episode s02_ep01_kola_borehole --mode STRICT --profile landscape_180s \
  --video "$EP/output/S02_EP01_科拉超深钻孔_16x9.mp4" || true

echo "=== 完成 ==="
echo "成片：$EP/output/S02_EP01_科拉超深钻孔_9x16_safe.mp4（主发）"
echo "      $EP/output/S02_EP01_科拉超深钻孔_16x9.mp4（合集版）"
echo "把 QA 结果 + qa_9frames.png 发回调度，阿眸审成片后再发布。"
if command -v open >/dev/null 2>&1; then open "$EP/output" || true;
elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$EP/output" || true; fi
