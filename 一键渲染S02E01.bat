@echo off
chcp 65001 >nul
setlocal
cd /d %~dp0
set "EP=anomaly-coordinates\data\episodes\s02_ep01_kola_borehole\render_v2"

echo === S02E01 科拉超深钻孔 一键渲染 ===
echo [0/5] 还原定版音轨（仓库里以 base64 分片存放）
if not exist "%EP%\audio\s02e01_narration_v2.2.mp3" (
  python -c "import base64,glob,hashlib,pathlib; d=pathlib.Path(r'%EP%\audio'); data=base64.b64decode(''.join(open(f).read() for f in sorted(glob.glob(str(d/'*.b64.part*'))))); (d/'s02e01_narration_v2.2.mp3').write_bytes(data); print(hashlib.sha256(data).hexdigest())"
)

echo [1/5] 检查 Python
python --version
if errorlevel 1 (
  echo 没找到 Python，请先安装 Python 3.10+ 并勾选 Add to PATH：https://www.python.org/downloads/
  pause
  exit /b 1
)

echo [2/5] 安装依赖（已装会自动跳过）
python -m pip install -r "%EP%\requirements.txt"
if errorlevel 1 goto :err
python -c "import playwright" 2>nul
if errorlevel 1 goto :err
rem 本机有 Chrome/Edge 可直接用；没有则装 Playwright 自带 Chromium（装过会跳过）
python -m playwright install chromium
if errorlevel 1 echo [提示] Chromium 安装未成功，若本机有 Chrome/Edge 可继续；否则请检查网络后重跑。

echo [3/5] 探针图（每镜3帧，先看画面对不对）
cd anomaly-coordinates && python -m engine.render --episode s02_ep01 --probe --aspect 9x16 && cd ..
if errorlevel 1 goto :err
echo 探针图：%EP%\output\build_9x16\probe\probe_sheet.png
start "" "%EP%\output\build_9x16\probe"
echo 画面没大问题按任意键继续全量渲染；有问题直接关窗口，把探针图发回调度。
pause

echo [4/5] 双轨全量渲染（60fps，178秒/轨，耗时看机器配置）
cd anomaly-coordinates && python -m engine.render --episode s02_ep01 --full --approved --aspect both && cd ..
if errorlevel 1 goto :err

echo [5/5] 质检：引擎已自动跑响度实测+Domino-Gate（报告 output\engine_qa_report.json），再跑预检复核
python "%EP%\qa\qa_check.py"
python domino_gate.py --episode s02_ep01_kola_borehole --mode STRICT --profile landscape_180s --video "%EP%\output\S02_EP01_科拉超深钻孔_16x9.mp4"
echo.
echo === 完成 ===
echo 成片：%EP%\output\S02_EP01_科拉超深钻孔_9x16_safe.mp4（主发）
echo       %EP%\output\S02_EP01_科拉超深钻孔_16x9.mp4（合集版）
echo 把 QA 结果 + qa_9frames.png 发回调度，阿眸审成片后再发布。
start "" "%EP%\output"
pause
exit /b 0

:err
echo.
echo 出错了，把上面的报错截图发回调度。常见问题见 %EP%\README.md
pause
exit /b 1
