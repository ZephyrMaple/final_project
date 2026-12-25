"""读取 results/data.json，直接用 Pillow 绘制四张 PNG 图。"""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

MODES = ["random", "round_robin", "least_load", "custom"]
COLORS = ["#1f4e79", "#c0392b", "#2e8b57", "#d68910"]
OUT = Path(__file__).resolve().parent
W, H = 720, 400


def font(size):
    for name in ("msyh.ttc", "simhei.ttf"):
        path = Path("C:/Windows/Fonts") / name
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


F15, F12, F11 = font(15), font(12), font(11)


def canvas(title):
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    d.text((W / 2, 22), title, fill="#222", font=F15, anchor="mm")
    return img, d


def ylabel_text(img, text, x, cy):
    box = Image.new("RGBA", (240, 24), (255, 255, 255, 0))
    ImageDraw.Draw(box).text((120, 12), text, fill="#222", font=F12, anchor="mm")
    box = box.rotate(90, expand=True)
    img.paste(box, (x, int(cy - box.height / 2)), box)


def axes(img, d, left, right, top, bottom, xlabel, ylabel, ymax, ticks):
    d.line([(left, H - bottom), (W - right, H - bottom)], fill="#333")
    d.line([(left, top), (left, H - bottom)], fill="#333")
    for i in range(5):
        y = ymax * i / 4
        py = H - bottom - y / ymax * (H - top - bottom)
        d.line([(left, py), (W - right, py)], fill="#ddd")
        d.text((left - 8, py), f"{y:.2f}", fill="#333", font=F11, anchor="rm")
    for x, px in ticks:
        d.text((px, H - bottom + 8), f"{x:g}", fill="#333", font=F11, anchor="ma")
    if xlabel:
        d.text(((left + W - right) / 2, H - 16), xlabel, fill="#222", font=F12, anchor="mm")
    ylabel_text(img, ylabel, 6, (top + H - bottom) / 2)


def line_chart(title, xlabel, ylabel, series, path, notes=None):
    left, right, top, bottom = 100, 30, 55, 75
    xs = [x for _, sx, _ in series for x in sx]
    ys = [y for _, _, sy in series for y in sy]
    xmin, xmax = min(xs), max(xs)
    ymax = max(ys) if max(ys) > 0 else 1.0
    px = lambda x: left + (x - xmin) / (xmax - xmin or 1) * (W - left - right)
    py = lambda y: H - bottom - y / ymax * (H - top - bottom)
    img, d = canvas(title)
    axes(img, d, left, right, top, bottom, xlabel, ylabel, ymax,
         [(x, px(x)) for x in sorted(set(xs))])
    for i, (name, sx, sy) in enumerate(series):
        color = COLORS[i % len(COLORS)]
        d.line([(px(x), py(y)) for x, y in zip(sx, sy)], fill=color, width=2)
        for x, y in zip(sx, sy):
            d.ellipse([px(x) - 3, py(y) - 3, px(x) + 3, py(y) + 3], fill=color)
        lx = left + i * 140
        d.rectangle([lx, H - 44, lx + 12, H - 32], fill=color)
        d.text((lx + 16, H - 38), name, fill="#222", font=F12, anchor="lm")
    if notes:
        d.text((W - right, top - 22), notes, fill="#555", font=F11, anchor="rs")
    img.save(path)


def bar_chart(title, ylabel, names, values, labels, path):
    left, right, top, bottom = 100, 30, 55, 75
    ymax = max(values) if values and max(values) > 0 else 1.0
    img, d = canvas(title)
    axes(img, d, left, right, top, bottom, "", ylabel, ymax, [])
    slot = (W - left - right) / len(names)
    for i, (name, value, label) in enumerate(zip(names, values, labels)):
        bw = slot * 0.5
        x = left + slot * i + (slot - bw) / 2
        y = H - bottom - value / ymax * (H - top - bottom)
        d.rectangle([x, y, x + bw, H - bottom], fill=COLORS[i % 4])
        d.text((x + bw / 2, y - 8), label, fill="#222", font=F12, anchor="ms")
        d.text((x + bw / 2, H - bottom + 10), name, fill="#222", font=F12, anchor="ma")
    img.save(path)


def main():
    data = json.loads((OUT / "data.json").read_text(encoding="utf-8"))

    exp1 = sorted(data["exp1_arrival_rate"], key=lambda r: r["arrival_rate"])
    line_chart("图1 到达率与按时完成率", "到达率（请求/仿真秒）", "按时完成率",
               [(m, [r["arrival_rate"] for r in exp1], [r[m] for r in exp1]) for m in MODES],
               OUT / "fig1_arrival_rate.png")

    exp2 = sorted(data["exp2_node_count"], key=lambda r: r["nodes"])
    line_chart("图2 节点数量与平均服务时延", "节点数量（个）", "平均服务时延（仿真秒）",
               [(m, [r["nodes"] for r in exp2], [r[m]["latency"] or 0 for r in exp2]) for m in MODES],
               OUT / "fig2_node_latency.png", "各点对应数据见 results/data.json 中 rate 字段")

    exp3 = sorted(data["exp3_offline"], key=lambda r: r["offline_ratio"])
    line_chart("图3 故障比例与按时完成率", "离线节点比例", "按时完成率",
               [(m, [r["offline_ratio"] for r in exp3], [r[m] for r in exp3]) for m in MODES],
               OUT / "fig3_offline_rate.png")

    exp4 = data["exp4_cost"]
    vals = [exp4[m] if exp4[m] is not None else 0 for m in MODES]
    labels = [f"{exp4[m]:.2f}" if exp4[m] is not None else "无可用数据" for m in MODES]
    bar_chart("图4 各策略单位成功任务成本（group 8, seed 42, size 200）", "单位成功成本（cost）",
              MODES, vals, labels, OUT / "fig4_cost.png")


if __name__ == "__main__":
    main()
