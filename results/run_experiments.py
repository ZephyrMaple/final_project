"""四组对照实验：到达率、节点数、故障率、单位成功成本。仅标准库。"""

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from channel import Channel  # noqa: E402
from public_cases import agent, event, register, request, task  # noqa: E402
from simulator import scenario, simulate  # noqa: E402

MODES = ["random", "round_robin", "least_load", "custom"]
COLORS = ["#1f4e79", "#c0392b", "#2e8b57", "#d68910"]
OUT = Path(__file__).resolve().parent


def run(events, mode):
    ch = Channel()
    try:
        return simulate(ch, events, mode)
    finally:
        ch.close()


def run_traced(events, mode):
    ch = Channel()
    arrivals, finished = {}, {}

    def send(e):
        actions = ch(e)
        if e["type"] == "request":
            arrivals[e["task"]["id"]] = e["time"]
        for action in actions:
            if action[0] == "result":
                finished[action[1]] = e["time"]
        return actions

    try:
        metrics = simulate(send, events, mode)
    finally:
        ch.close()
    lat = [finished[t] - arrivals[t] for t in finished if t in arrivals]
    return metrics, (sum(lat) / len(lat) if lat else None)


def make_nodes(count):
    rng = random.Random(7)
    skills = ["s0", "s1", "s2"]
    return [agent(f"A{i}", [skills[i % 3]], rng.randint(1, 4), rng.randint(1, 12), rng.randint(1, 10))
            for i in range(count)]


def make_requests(count, seed, rate=5.0):
    rng = random.Random(seed)
    out, t = [], 0.0
    for i in range(count):
        t += rng.expovariate(rate)
        out.append((f"T{i}", rng.choice(["s0", "s1", "s2"]), int(t), rng.randint(12, 60)))
    return out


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
    ticks = sorted(set(xs))
    for x in ticks:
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
    nodes24 = make_nodes(24)
    reqs = make_requests(150, seed=11)
    data = {}

    # 实验 1：到达率（请求时间等比缩放，允许时长不变）与按时完成率
    base = [(tid, skill, arrive, dur) for tid, skill, arrive, dur in reqs]
    series1 = {m: [] for m in MODES}
    exp1 = []
    for factor in (4, 2, 1, 0.5):
        scaled_t = 0
        events = [register(a) for a in nodes24[:10]]
        for tid, skill, arrive, dur in base:
            t = int(arrive / factor)
            events.append(request(task(tid, skill, t + dur), t))
            scaled_t = max(scaled_t, t)
        rate_req = len(base) / scaled_t
        row = {"factor": factor, "arrival_rate": round(rate_req, 4)}
        for m in MODES:
            r = run(events, m)["rate"]
            row[m] = round(r, 4)
            series1[m].append((rate_req, r))
        exp1.append(row)
    for m in MODES:
        series1[m].sort()
    data["exp1_arrival_rate"] = exp1
    line_chart("图1 到达率与按时完成率", "到达率（请求/仿真秒）", "按时完成率",
               [(m, [x for x, _ in series1[m]], [y for _, y in series1[m]]) for m in MODES],
               OUT / "fig1_arrival_rate.svg")

    # 实验 2：节点数量与平均服务时延、成功率
    series2 = {m: [] for m in MODES}
    notes2 = []
    exp2 = []
    for count in (3, 6, 12, 24):
        events = [register(a) for a in nodes24[:count]]
        for tid, skill, arrive, dur in reqs:
            events.append(request(task(tid, skill, arrive + dur), arrive))
        row = {"nodes": count}
        for m in MODES:
            metrics, lat = run_traced(events, m)
            row[m] = {"latency": round(lat, 3) if lat is not None else None, "rate": round(metrics["rate"], 4)}
            series2[m].append((count, lat if lat is not None else 0))
            notes2.append(metrics["rate"])
        exp2.append(row)
    data["exp2_node_count"] = exp2
    line_chart("图2 节点数量与平均服务时延", "节点数量（个）", "平均服务时延（仿真秒）",
               [(m, [x for x, _ in series2[m]], [y for _, y in series2[m]]) for m in MODES],
               OUT / "fig2_node_latency.svg", "各点对应数据见 results/data.json 中 rate 字段")

    # 实验 3：故障比例与完成率
    series3 = {m: [] for m in MODES}
    exp3 = []
    for frac in (0.0, 0.15, 0.3, 0.45, 0.6):
        rng = random.Random(5)
        events = [register(a) for a in nodes24[:10]]
        for a in rng.sample(nodes24[:10], int(10 * frac)):
            events.append(event("offline", 0, id=a["id"]))
        for tid, skill, arrive, dur in reqs:
            events.append(request(task(tid, skill, arrive + dur), arrive))
        row = {"offline_ratio": frac}
        for m in MODES:
            r = run(events, m)["rate"]
            row[m] = round(r, 4)
            series3[m].append((frac, r))
        exp3.append(row)
    data["exp3_offline"] = exp3
    line_chart("图3 故障比例与按时完成率", "离线节点比例", "按时完成率",
               [(m, [x for x, _ in series3[m]], [y for _, y in series3[m]]) for m in MODES],
               OUT / "fig3_offline_rate.svg")

    # 实验 4：各策略单位成功任务成本
    events4 = scenario(8, 42, 200)
    vals, labels = [], []
    exp4 = {}
    for m in MODES:
        cost = run(events4, m)["cost"]
        exp4[m] = round(cost, 3) if cost is not None else None
        vals.append(cost if cost is not None else 0)
        labels.append(f"{cost:.2f}" if cost is not None else "无可用数据")
    data["exp4_cost"] = exp4
    bar_chart("图4 各策略单位成功任务成本（group 8, seed 42, size 200）", "单位成功成本（cost）",
              MODES, vals, labels, OUT / "fig4_cost.svg")

    (OUT / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(data, ensure_ascii=False))


if __name__ == "__main__":
    main()
