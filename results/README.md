# 结果

## 运行

~~~bash
python results/run_experiments.py
python results/plot_charts.py
~~~

输出：run_experiments.py 写 results/data.json，plot_charts.py 由该数据生成四张图。

| 文件 | 图 | 变量 |
|---|---|---|
| fig1_arrival_rate.svg | 到达率与按时完成率 | 请求时间等比缩放，允许时长不变 |
| fig2_node_latency.svg | 节点数量与平均服务时延 | 3/6/12/24 节点，成功率见 data.json 中 rate |
| fig3_offline_rate.svg | 故障比例与按时完成率 | 离线比例 0–0.6，10 节点 |
| fig4_cost.svg | 各策略单位成功任务成本 | group 8, seed 42, size 200 |
