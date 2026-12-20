#!/usr/bin/env python3
"""
Upgrade all engineering/scientific principle scenes across s02_ep03..s02_ep08
to use the broadcast-grade BlueprintFX tactical engineering cutaway renderer
(loaded via /shared/blueprint_fx.js), overlaid cleanly on the live darkened satellite map.
"""
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "data" / "episodes"

# Map of (ep_id, scene_file) -> (card_title, card_lines_js, card_color, bp_call)
UPGRADES = {
    # EP.03: Deep Sea Drilling Project
    ("s02_ep03_deep_sea_drilling", "map_v5_s03.html"): (
        "核心原理 1/2 // 居里点锁磁",
        '[{text:"岩浆冷却跌破居里点 → 磁性矿物冻住磁极",color:COLORS.gold},{text:"洋中脊成为记录地球磁场的天然磁带",color:COLORS.cyan}]',
        "COLORS.gold",
        'window.BlueprintFX.drawCurieRidge(ctx, 48, 176, 856, 334, t);',
    ),
    ("s02_ep03_deep_sea_drilling", "map_v5_s04.html"): (
        "对称磁条带 // MAGNETIC STRIPES",
        '[{text:"地磁周期倒转 → 洋壳正负极性交替",color:COLORS.gold},{text:"沿洋中脊两侧形成镜像对称斑马线",color:COLORS.cyan}]',
        "COLORS.gold",
        'window.BlueprintFX.drawCurieRidge(ctx, 48, 176, 856, 334, t + 1.8);',
    ),
    ("s02_ep03_deep_sea_drilling", "map_v5_s05.html"): (
        "核心原理 2/2 // 深海声呐信标",
        '[{text:"6,000m 深海无法抛锚 · 钻杆细如面条",color:COLORS.cyan},{text:"船底水听器实时捕获海底声呐脉冲",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawDrillShip(ctx, 48, 176, 856, 334, t, "sonar");',
    ),
    ("s02_ep03_deep_sea_drilling", "map_v5_s06.html"): (
        "动力定位闭环 // DYNAMIC POSITIONING",
        '[{text:"计算机秒级解算偏移 → 四台侧推反向顶流",color:COLORS.cyan},{text:"无锚悬空把钻探船死死钉在海面坐标",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawDrillShip(ctx, 48, 176, 856, 334, t, "thruster");',
    ),

    # EP.04: Channel Tunnel
    ("s02_ep04_channel_tunnel", "map_v5_s05.html"): (
        "导向原理 1/2 // 激光经纬仪",
        '[{text:"海底无卫星信号 · 地面控制网垂准入井",color:COLORS.cyan},{text:"激光基准光束实时锁定掘进轴线",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawTBMGuide(ctx, 48, 176, 856, 334, t, "laser");',
    ),
    ("s02_ep04_channel_tunnel", "map_v5_s06.html"): (
        "导向原理 2/2 // 千斤顶动态纠偏",
        '[{text:"盾构尾光敏靶捕获毫米级偏航",color:COLORS.cyan},{text:"分组液压千斤顶调节推力压回中线",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawTBMGuide(ctx, 48, 176, 856, 334, t, "jack");',
    ),
    ("s02_ep04_channel_tunnel", "map_v5_s07.html"): (
        "结构设计 // 两主一服三洞并联",
        '[{text:"双 Ø7.6m 铁路主洞 + 中央 Ø4.8m 服务洞",color:COLORS.cyan},{text:"检修、排水、消防与逃生通道独立隔离",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawThreeBores(ctx, 48, 176, 856, 334, t);',
    ),
    ("s02_ep04_channel_tunnel", "map_v5_s08.html"): (
        "气动原理 // 活塞风泄压管",
        '[{text:"每 375m 设逃生联络道 + 顶部泄压管",color:COLORS.cyan},{text:"300km/h 高铁气压波瞬间分流至邻洞",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawThreeBores(ctx, 48, 176, 856, 334, t + 1.5);',
    ),

    # EP.05: Seikan Tunnel
    ("s02_ep05_seikan_tunnel", "map_v5_s07.html"): (
        "探水原理 1/2 // 下方先导洞",
        '[{text:"主洞下方超前掘进先导洞",color:COLORS.cyan},{text:"向前打几十米水平探水孔提前锁定水囊",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawPilotGrouting(ctx, 48, 176, 856, 334, t, "probe");',
    ),
    ("s02_ep05_seikan_tunnel", "map_v5_s08.html"): (
        "止水原理 2/2 // 双液高压注浆",
        '[{text:"水泥 + 水玻璃双液 24 倍大气压注入裂隙",color:COLORS.gold},{text:"数秒凝胶硬化造出人造止水岩壳",color:COLORS.cyan}]',
        "COLORS.gold",
        'window.BlueprintFX.drawPilotGrouting(ctx, 48, 176, 856, 334, t, "grout");',
    ),

    # EP.06: Tokyo Bay Aqua-Line
    ("s02_ep06_tokyo_bay_aqua_line", "map_v5_s06.html"): (
        "掘进原理 1/2 // 14.14m 泥水盾构",
        '[{text:"8 台世界级泥水加压盾构双向掘进",color:COLORS.cyan},{text:"刀盘前高压注入膨润土泥浆成膜防塌方",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawTBMGuide(ctx, 48, 176, 856, 334, t, "slurry");',
    ),
    ("s02_ep06_tokyo_bay_aqua_line", "map_v5_s07.html"): (
        "泥浆闭环 2/2 // 软泥循环抽排",
        '[{text:"海底软泥经泥浆管密闭循环抽回地面",color:COLORS.cyan},{text:"在松软海床稳稳拼装 9.6 km 双洞隧道",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawTBMGuide(ctx, 48, 176, 856, 334, t + 2.0, "slurry");',
    ),
    ("s02_ep06_tokyo_bay_aqua_line", "map_v5_s09.html"): (
        "海萤人工岛 // 斜坡防撞护岸",
        '[{text:"650m 邮轮造型人工岛硬接跨海大桥与隧道",color:COLORS.gold},{text:"外圈斜坡防撞护岸缓冲失控万吨巨轮",color:COLORS.cyan}]',
        "COLORS.gold",
        'window.BlueprintFX.drawUmihotaruCutaway(ctx, 48, 176, 856, 334, t, "revetment");',
    ),
    ("s02_ep06_tokyo_bay_aqua_line", "map_v5_s10.html"): (
        "抗震设计 // 柔性防水伸缩接缝",
        '[{text:"深藏人工岛沉箱基座下方",color:COLORS.cyan},{text:"如手风琴般消化强震与软土沉降位移",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawUmihotaruCutaway(ctx, 48, 176, 856, 334, t, "seismic");',
    ),

    # EP.07: Three Gorges Dam
    ("s02_ep07_three_gorges_dam", "map_v5_s05.html"): (
        "核心原理 // 混凝土重力坝力学",
        '[{text:"393 亿方水平水压随水深线性递增",color:COLORS.cyan},{text:"靠 2,720 万方混凝土自重产生抗滑摩擦",color:COLORS.gold}]',
        "COLORS.gold",
        'window.BlueprintFX.drawGravityDam(ctx, 48, 176, 856, 334, t, "force");',
    ),
    ("s02_ep07_three_gorges_dam", "map_v5_s06.html"): (
        "基岩锁止 // 合力矢量压入花岗岩",
        '[{text:"水平水推力 × 垂直自重 → 斜向合力",color:COLORS.gold},{text:"稳稳压进整块花岗岩基岩死死锁住大坝",color:COLORS.cyan}]',
        "COLORS.gold",
        'window.BlueprintFX.drawGravityDam(ctx, 48, 176, 856, 334, t + 1.5, "force");',
    ),
    ("s02_ep07_three_gorges_dam", "map_v5_s07.html"): (
        "泄洪消能 // 鼻坎挑流腾空",
        '[{text:"深孔与表孔高速水流经鼻坎挑射腾空",color:COLORS.cyan},{text:"化作漫天水雾在空中耗散动能护河床",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawGravityDam(ctx, 48, 176, 856, 334, t, "spillway");',
    ),
    ("s02_ep07_three_gorges_dam", "map_v5_s09.html"): (
        "船舶过坝 1/3 // 双线五级船闸",
        '[{text:"113 米水位落差拆成 5 级水上楼梯",color:COLORS.gold},{text:"万吨级船队稳步翻越百米高坝",color:COLORS.cyan}]',
        "COLORS.gold",
        'window.BlueprintFX.drawFiveStageLock(ctx, 48, 176, 856, 334, t, "up");',
    ),
    ("s02_ep07_three_gorges_dam", "map_v5_s10.html"): (
        "上行原理 // 连通器充水平水",
        '[{text:"关下游人字门 → 开输水廊道充水持平",color:COLORS.cyan},{text:"逐级抬升船体 · 稳步驶入上一级闸室",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawFiveStageLock(ctx, 48, 176, 856, 334, t + 1.2, "up");',
    ),
    ("s02_ep07_three_gorges_dam", "map_v5_s11.html"): (
        "下行原理 // 逐级泄水降船",
        '[{text:"反向打开输水廊道逐级泄水降落水位",color:COLORS.cyan},{text:"全程约 3~4 小时平稳送船回归下游",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawFiveStageLock(ctx, 48, 176, 856, 334, t, "down");',
    ),
    ("s02_ep07_three_gorges_dam", "map_v5_s12.html"): (
        "船舶过坝 2/3 // 垂直升船机",
        '[{text:"3,000 吨级客货船驶入满水承船厢",color:COLORS.cyan},{text:"两侧巨型平衡重反向配重抵消重量",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawVerticalShipLift(ctx, 48, 176, 856, 334, t);',
    ),
    ("s02_ep07_three_gorges_dam", "map_v5_s13.html"): (
        "齿轮齿条攀升 // 40 分钟直达",
        '[{text:"四座塔柱电机驱动齿轮齿条同步攀升",color:COLORS.gold},{text:"仅需约 40 分钟垂直升降百米过坝",color:COLORS.cyan}]',
        "COLORS.gold",
        'window.BlueprintFX.drawVerticalShipLift(ctx, 48, 176, 856, 334, t + 2.2);',
    ),

    # EP.08: Itaipu Dam
    ("s02_ep08_itapu_dam", "map_v5_s05.html"): (
        "跨国双频 // 50Hz × 60Hz 对半劈开",
        '[{text:"10 台 700MW 发 50Hz 供巴拉圭",color:COLORS.cyan},{text:"10 台 700MW 发 60Hz 供巴西电网",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawHVDCGrid(ctx, 48, 176, 856, 334, t);',
    ),
    ("s02_ep08_itapu_dam", "map_v5_s06.html"): (
        "换流原理 1/2 // ±600kV 高压直流",
        '[{text:"巴拉圭 50Hz 余电 → 换流站整流成直流",color:COLORS.cyan},{text:"大幅降低 800 公里远距离输电损耗",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawHVDCGrid(ctx, 48, 176, 856, 334, t + 1.4);',
    ),
    ("s02_ep08_itapu_dam", "map_v5_s07.html"): (
        "换流原理 2/2 // 圣保罗逆变并网",
        '[{text:"双回直流线直抵 800km 外圣保罗",color:COLORS.gold},{text:"逆变站转回 60Hz 交流电无缝并入巴西电网",color:COLORS.cyan}]',
        "COLORS.gold",
        'window.BlueprintFX.drawHVDCGrid(ctx, 48, 176, 856, 334, t + 2.8);',
    ),
    ("s02_ep08_itapu_dam", "map_v5_s08.html"): (
        "发电心脏 // 118m 水头混流式水轮机",
        '[{text:"江水经压力钢管冲入蜗壳推动巨型转轮",color:COLORS.cyan},{text:"单台额定 700 MW · 20 台总装机 14 GW",color:COLORS.gold}]',
        "COLORS.cyan",
        'window.BlueprintFX.drawFrancisTurbine(ctx, 48, 176, 856, 334, t);',
    ),
    ("s02_ep08_itapu_dam", "map_v5_s09.html"): (
        "丰水季超发 // 单机 750 MW+",
        '[{text:"高水头工况推动转轮持续满负荷运转",color:COLORS.gold},{text:"额定 700MW 单机实测常超发至 750MW+",color:COLORS.cyan}]',
        "COLORS.gold",
        'window.BlueprintFX.drawFrancisTurbine(ctx, 48, 176, 856, 334, t + 1.8);',
    ),
}

patched = 0
for (ep_id, fname), (card_title, card_lines, card_col, bp_call) in UPGRADES.items():
    p = BASE / ep_id / fname
    html = p.read_text(encoding="utf-8")
    if "/shared/blueprint_fx.js" not in html:
        html = html.replace(
            '<script src="/shared/map_v5_kit.js"></script>',
            '<script src="/shared/map_v5_kit.js"></script>\n  <script src="/shared/blueprint_fx.js"></script>',
        )
    new_draw_body = f"""        kit.drawSatelliteTint(0.26);
        {bp_call}
        kit.drawEnclosedCard(36, 52, 460, "{card_title}", {card_lines}, {card_col}, 1);
"""
    # Replace everything inside draw(t, { ctx, kit, qs, map, PAGE_LEN }) { ... },
    html_new, n = re.subn(
        r"(draw\(t,\s*\{[^}]*\}\)\s*\{)[\s\S]*?(\n\s*\},\n\s*\}\);)",
        lambda m: m.group(1) + "\n" + new_draw_body + m.group(2),
        html,
        count=1,
    )
    if n != 1:
        raise RuntimeError(f"Failed to patch draw() in {p}")
    p.write_text(html_new, encoding="utf-8")
    patched += 1

print(f"[SUCCESS] Upgraded {patched} engineering principle scenes to BlueprintFX across EP.03-EP.08!")
