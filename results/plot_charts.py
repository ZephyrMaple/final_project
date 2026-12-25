"""根据 results/data.json 生成四张性能图（SVG）。仅标准库。"""

import json
from pathlib import Path

MODES = ["random", "round_robin", "least_load", "custom"]
COLORS = ["#1f4e79", "#c0392b", "#2e8b57", "#d68910"]
OUT = Path(__file__).resolve().parent


def line_chart(title, xlabel, ylabel, series, path, notes=None):
    w, h, left, right, top, bottom = 640, 360, 80, 30, 50, 70
    xs = [x for _, sx, _ in series for x in sx]
    ys = [y for _, _, sy in series for y in sy]
    xmin, xmax = min(xs), max(xs)
    ymax = max(ys) if max(ys) > 0 else 1.0
    px = lambda x: left + (x - xmin) / (xmax - xmin or 1) * (w - left - right)
    py = lambda y: h - bottom - y / ymax * (h - top - bottom)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             f'<rect width="{w}" height="{h}" fill="white"/>',
             f'<text x="{w/2}" y="24" text-anchor="middle" font-size="15">{title}</text>',
             f'<line x1="{left}" y1="{h-bottom}" x2="{w-right}" y2="{h-bottom}" stroke="#333"/>',
             f'<line x1="{left}" y1="{top}" x2="{left}" y2="{h-bottom}" stroke="#333"/>']
    for i in range(5):
        y = ymax * i / 4
        parts.append(f'<line x1="{left}" y1="{py(y):.1f}" x2="{w-right}" y2="{py(y):.1f}" stroke="#ddd"/>')
        parts.append(f'<text x="{left-8}" y="{py(y)+4:.1f}" text-anchor="end" font-size="11">{y:.2f}</text>')
    for x in sorted(set(xs)):
        parts.append(f'<text x="{px(x):.1f}" y="{h-bottom+16}" text-anchor="middle" font-size="11">{x:g}</text>')
    parts.append(f'<text x="{(left+w-right)/2:.0f}" y="{h-16}" text-anchor="middle" font-size="12">{xlabel}</text>')
    parts.append(f'<text x="16" y="{(top+h-bottom)/2:.0f}" text-anchor="middle" font-size="12" '
                 f'transform="rotate(-90 16 {(top+h-bottom)/2:.0f})">{ylabel}</text>')
    for i, (name, sx, sy) in enumerate(series):
        color = COLORS[i % len(COLORS)]
        pts = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in zip(sx, sy))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2"/>')
        for x, y in zip(sx, sy):
            parts.append(f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="3" fill="{color}"/>')
        lx = left + i * 140
        parts.append(f'<rect x="{lx}" y="{h-44}" width="12" height="12" fill="{color}"/>')
        parts.append(f'<text x="{lx+16}" y="{h-34}" font-size="12">{name}</text>')
    if notes:
        parts.append(f'<text x="{w-right}" y="{top-14}" text-anchor="end" font-size="11" fill="#555">{notes}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def bar_chart(title, ylabel, names, values, labels, path):
    w, h, left, right, top, bottom = 640, 360, 80, 30, 50, 70
    ymax = max(values) if values and max(values) > 0 else 1.0
    base = h - bottom
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             f'<rect width="{w}" height="{h}" fill="white"/>',
             f'<text x="{w/2}" y="24" text-anchor="middle" font-size="15">{title}</text>',
             f'<line x1="{left}" y1="{base}" x2="{w-right}" y2="{base}" stroke="#333"/>',
             f'<line x1="{left}" y1="{top}" x2="{left}" y2="{base}" stroke="#333"/>']
    for i in range(5):
        y = ymax * i / 4
        py = base - y / ymax * (h - top - bottom)
        parts.append(f'<line x1="{left}" y1="{py:.1f}" x2="{w-right}" y2="{py:.1f}" stroke="#ddd"/>')
        parts.append(f'<text x="{left-8}" y="{py+4:.1f}" text-anchor="end" font-size="11">{y:.2f}</text>')
    slot = (w - left - right) / len(names)
    for i, (name, value, label) in enumerate(zip(names, values, labels)):
        bw = slot * 0.5
        x = left + slot * i + (slot - bw) / 2
        bh = value / ymax * (h - top - bottom)
        parts.append(f'<rect x="{x:.1f}" y="{base-bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{COLORS[i % 4]}"/>')
        parts.append(f'<text x="{x+bw/2:.1f}" y="{base-bh-6:.1f}" text-anchor="middle" font-size="12">{label}</text>')
        parts.append(f'<text x="{x+bw/2:.1f}" y="{base+18}" text-anchor="middle" font-size="12">{name}</text>')
    parts.append(f'<text x="16" y="{(top+base)/2:.0f}" text-anchor="middle" font-size="12" '
                 f'transform="rotate(-90 16 {(top+base)/2:.0f})">{ylabel}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def main():
    data = json.loads((OUT / "data.json").read_text(encoding="utf-8"))

    exp1 = sorted(data["exp1_arrival_rate"], key=lambda r: r["arrival_rate"])
    line_chart("图1 到达率与按时完成率", "到达率（请求/仿真秒）", "按时完成率",
               [(m, [r["arrival_rate"] for r in exp1], [r[m] for r in exp1]) for m in MODES],
               OUT / "fig1_arrival_rate.svg")

    exp2 = sorted(data["exp2_node_count"], key=lambda r: r["nodes"])
    line_chart("图2 节点数量与平均服务时延", "节点数量（个）", "平均服务时延（仿真秒）",
               [(m, [r["nodes"] for r in exp2], [r[m]["latency"] or 0 for r in exp2]) for m in MODES],
               OUT / "fig2_node_latency.svg", "各点对应数据见 results/data.json 中 rate 字段")

    exp3 = sorted(data["exp3_offline"], key=lambda r: r["offline_ratio"])
    line_chart("图3 故障比例与按时完成率", "离线节点比例", "按时完成率",
               [(m, [r["offline_ratio"] for r in exp3], [r[m] for r in exp3]) for m in MODES],
               OUT / "fig3_offline_rate.svg")

    exp4 = data["exp4_cost"]
    vals = [exp4[m] if exp4[m] is not None else 0 for m in MODES]
    labels = [f"{exp4[m]:.2f}" if exp4[m] is not None else "无可用数据" for m in MODES]
    bar_chart("图4 各策略单位成功任务成本（group 8, seed 42, size 200）", "单位成功成本（cost）",
              MODES, vals, labels, OUT / "fig4_cost.svg")


if __name__ == "__main__":
    main()
