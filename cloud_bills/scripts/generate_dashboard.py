from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = BASE_DIR / "data" / "cloud-billing.xlsx"
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_FILE = OUTPUT_DIR / "cloud-billing-dashboard.html"
SHEET_NAME = "cloud"
AMOUNT_COL = "订单金额"
RESOURCE_ID_COL = "资源ID"


def records_for_bar(df: pd.DataFrame, group_col: str, top_n: int = 10) -> list[dict]:
    grouped = (
        df.groupby(group_col, dropna=False)[AMOUNT_COL]
        .sum()
        .sort_values(ascending=False)
        .head(top_n)
        .reset_index()
    )
    grouped[group_col] = grouped[group_col].fillna("未填写").astype(str)
    grouped[AMOUNT_COL] = grouped[AMOUNT_COL].round(2)
    return grouped.rename(columns={group_col: "name", AMOUNT_COL: "value"}).to_dict("records")


def records_for_pie(df: pd.DataFrame, group_col: str) -> list[dict]:
    grouped = (
        df.groupby(group_col, dropna=False)[AMOUNT_COL]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )
    grouped[group_col] = grouped[group_col].fillna("未填写").astype(str)
    grouped[AMOUNT_COL] = grouped[AMOUNT_COL].round(2)
    return grouped.rename(columns={group_col: "name", AMOUNT_COL: "value"}).to_dict("records")


def money(value: float) -> str:
    return f"{value:,.2f}"


def main() -> None:
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"找不到文件: {INPUT_FILE}")

    OUTPUT_DIR.mkdir(exist_ok=True)

    df = pd.read_excel(INPUT_FILE, sheet_name=SHEET_NAME)
    df[AMOUNT_COL] = pd.to_numeric(df[AMOUNT_COL], errors="coerce").fillna(0)

    total_amount = float(df[AMOUNT_COL].sum())
    order_count = int(len(df))
    resource_count = int(df[RESOURCE_ID_COL].nunique())
    resource_type_count = int(df["资源类型"].nunique())
    max_order = df.loc[df[AMOUNT_COL].idxmax()]

    top_resources_df = (
        df.groupby([RESOURCE_ID_COL, "资源类型"], dropna=False)
        .agg(订单数=(AMOUNT_COL, "size"), 金额=(AMOUNT_COL, "sum"))
        .sort_values("金额", ascending=False)
        .head(10)
        .reset_index()
    )

    negative_count = int((df[AMOUNT_COL] < 0).sum())
    adjustment_count = int(df["订单类型"].isin(["删除", "降级", "升级"]).sum())
    high_value_threshold = float(df[AMOUNT_COL].quantile(0.99))
    high_value_count = int((df[AMOUNT_COL] >= high_value_threshold).sum())

    dashboard_data = {
        "kpis": {
            "totalAmount": money(total_amount),
            "orderCount": f"{order_count:,}",
            "resourceCount": f"{resource_count:,}",
            "resourceTypeCount": f"{resource_type_count:,}",
            "maxAmount": money(float(max_order[AMOUNT_COL])),
            "maxResource": str(max_order[RESOURCE_ID_COL]),
        },
        "resourceTypeTop10": records_for_bar(df, "资源类型"),
        "orderTypePie": records_for_pie(df, "订单类型"),
        "chargeTypePie": records_for_pie(df, "计价方式"),
        "zoneTop10": records_for_bar(df, "可用区"),
        "topResources": [
            {
                "resourceId": str(row[RESOURCE_ID_COL]),
                "resourceType": str(row["资源类型"]),
                "orderCount": int(row["订单数"]),
                "amount": money(float(row["金额"])),
            }
            for _, row in top_resources_df.iterrows()
        ],
        "alerts": [
            f"负金额订单 {negative_count} 条，建议核对删除、降级或退款逻辑。",
            f"调整类订单 {adjustment_count} 条，包括删除、降级、升级。",
            f"高金额订单阈值为 {money(high_value_threshold)}，共有 {high_value_count} 条需要重点复核。",
            f"最高单笔资源为 {max_order[RESOURCE_ID_COL]}，金额 {money(float(max_order[AMOUNT_COL]))}。",
        ],
    }

    data_json = json.dumps(dashboard_data, ensure_ascii=False)

    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>云账单经营分析驾驶舱</title>
  <script src="https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"></script>
  <style>
    :root {{
      --bg: #07111f;
      --panel: rgba(15, 34, 58, 0.86);
      --panel-strong: rgba(22, 50, 83, 0.92);
      --line: rgba(92, 175, 255, 0.22);
      --text: #e7f4ff;
      --muted: #8aa7bf;
      --cyan: #29d9ff;
      --green: #5df2a8;
      --amber: #ffd166;
      --red: #ff6b7a;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      min-height: 100vh;
      color: var(--text);
      font-family: "Helvetica Neue", "PingFang SC", "Microsoft YaHei", sans-serif;
      background:
        radial-gradient(circle at 20% 0%, rgba(41, 217, 255, 0.18), transparent 28%),
        radial-gradient(circle at 82% 18%, rgba(93, 242, 168, 0.12), transparent 26%),
        linear-gradient(135deg, #06101d 0%, #091a2c 55%, #06101d 100%);
      overflow-x: hidden;
    }}
    .page {{
      width: min(1600px, 100vw);
      margin: 0 auto;
      padding: 22px;
    }}
    header {{
      display: flex;
      align-items: end;
      justify-content: space-between;
      gap: 20px;
      margin-bottom: 18px;
      border-bottom: 1px solid var(--line);
      padding-bottom: 16px;
    }}
    h1 {{
      margin: 0;
      font-size: 30px;
      letter-spacing: 0;
    }}
    .subtitle {{
      color: var(--muted);
      margin-top: 8px;
      font-size: 14px;
    }}
    .date {{
      color: var(--cyan);
      font-size: 14px;
      white-space: nowrap;
    }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(5, 1fr);
      gap: 14px;
      margin-bottom: 14px;
    }}
    .card {{
      background: linear-gradient(180deg, var(--panel-strong), var(--panel));
      border: 1px solid var(--line);
      border-radius: 8px;
      box-shadow: 0 16px 50px rgba(0, 0, 0, 0.24);
    }}
    .kpi {{
      padding: 16px;
      min-height: 110px;
      position: relative;
      overflow: hidden;
    }}
    .kpi::after {{
      content: "";
      position: absolute;
      right: -30px;
      top: -30px;
      width: 90px;
      height: 90px;
      border: 1px solid rgba(41, 217, 255, 0.26);
      transform: rotate(35deg);
    }}
    .kpi-label {{
      color: var(--muted);
      font-size: 13px;
    }}
    .kpi-value {{
      margin-top: 13px;
      font-size: 26px;
      font-weight: 700;
      color: var(--cyan);
      line-height: 1.15;
      word-break: break-word;
    }}
    .grid {{
      display: grid;
      grid-template-columns: 1.2fr 1.2fr 0.9fr;
      gap: 14px;
    }}
    .panel {{
      padding: 14px;
      min-height: 320px;
    }}
    .panel h2 {{
      margin: 0 0 10px;
      font-size: 16px;
      color: #cfefff;
    }}
    .chart {{
      width: 100%;
      height: 285px;
    }}
    .wide {{
      grid-column: span 2;
    }}
    .table-wrap {{
      overflow: auto;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    th, td {{
      padding: 10px 8px;
      border-bottom: 1px solid rgba(138, 167, 191, 0.14);
      text-align: left;
      white-space: nowrap;
    }}
    th {{
      color: var(--muted);
      font-weight: 500;
    }}
    td.amount {{
      color: var(--amber);
      font-weight: 700;
      text-align: right;
    }}
    .alerts {{
      display: grid;
      gap: 10px;
    }}
    .alert {{
      padding: 12px;
      border-radius: 8px;
      background: rgba(255, 209, 102, 0.09);
      border: 1px solid rgba(255, 209, 102, 0.18);
      color: #ffe6a6;
      line-height: 1.55;
      font-size: 13px;
    }}
    .suggestions {{
      margin-top: 14px;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.7;
    }}
    @media (max-width: 1100px) {{
      .kpis {{ grid-template-columns: repeat(2, 1fr); }}
      .grid {{ grid-template-columns: 1fr; }}
      .wide {{ grid-column: span 1; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <header>
      <div>
        <h1>云账单经营分析驾驶舱</h1>
        <div class="subtitle">基于脱敏账单 cloud-billing.xlsx 自动生成，用于培训演示和运营复核</div>
      </div>
      <div class="date">账期：2023-05</div>
    </header>

    <section class="kpis">
      <div class="card kpi"><div class="kpi-label">总订单金额</div><div class="kpi-value" id="kpi-total"></div></div>
      <div class="card kpi"><div class="kpi-label">订单数</div><div class="kpi-value" id="kpi-orders"></div></div>
      <div class="card kpi"><div class="kpi-label">资源数</div><div class="kpi-value" id="kpi-resources"></div></div>
      <div class="card kpi"><div class="kpi-label">资源类型数</div><div class="kpi-value" id="kpi-types"></div></div>
      <div class="card kpi"><div class="kpi-label">最高单笔金额</div><div class="kpi-value" id="kpi-max"></div></div>
    </section>

    <section class="grid">
      <div class="card panel wide">
        <h2>资源类型金额 TOP 10</h2>
        <div id="resourceChart" class="chart"></div>
      </div>
      <div class="card panel">
        <h2>异常提醒</h2>
        <div class="alerts" id="alerts"></div>
        <div class="suggestions">
          建议：优先复核云数据库、高速通道、托管云机柜等高金额资源；对删除、降级、负金额订单保留人工确认记录。
        </div>
      </div>

      <div class="card panel">
        <h2>订单类型金额占比</h2>
        <div id="orderTypeChart" class="chart"></div>
      </div>
      <div class="card panel">
        <h2>计价方式金额占比</h2>
        <div id="chargeTypeChart" class="chart"></div>
      </div>
      <div class="card panel">
        <h2>可用区金额排行</h2>
        <div id="zoneChart" class="chart"></div>
      </div>

      <div class="card panel wide">
        <h2>高费用资源 TOP 10</h2>
        <div class="table-wrap">
          <table>
            <thead>
              <tr><th>资源 ID</th><th>资源类型</th><th>订单数</th><th style="text-align:right">金额</th></tr>
            </thead>
            <tbody id="resourceTable"></tbody>
          </table>
        </div>
      </div>
      <div class="card panel">
        <h2>运营复核重点</h2>
        <div class="suggestions">
          1. 高金额资源先核对规格、周期和计价方式。<br>
          2. 负金额订单确认是否来自删除、降级或退款。<br>
          3. 按月资源适合做续费和闲置资源复盘。<br>
          4. 后付费资源适合按日或按小时补充趋势分析。
        </div>
      </div>
    </section>
  </div>

  <script>
    const data = {data_json};

    document.getElementById("kpi-total").textContent = data.kpis.totalAmount;
    document.getElementById("kpi-orders").textContent = data.kpis.orderCount;
    document.getElementById("kpi-resources").textContent = data.kpis.resourceCount;
    document.getElementById("kpi-types").textContent = data.kpis.resourceTypeCount;
    document.getElementById("kpi-max").textContent = data.kpis.maxAmount;

    const chartText = "#cfefff";
    const muted = "#8aa7bf";
    const colors = ["#29d9ff", "#5df2a8", "#ffd166", "#ff6b7a", "#7c8cff", "#3bd6c6", "#f8961e", "#b8f7ff"];

    function makeBar(id, rows, horizontal = false) {{
      const chart = echarts.init(document.getElementById(id));
      chart.setOption({{
        color: ["#29d9ff"],
        tooltip: {{ trigger: "axis" }},
        grid: {{ left: horizontal ? 110 : 48, right: 24, top: 20, bottom: 42 }},
        xAxis: horizontal
          ? {{ type: "value", axisLabel: {{ color: muted }}, splitLine: {{ lineStyle: {{ color: "rgba(138,167,191,.12)" }} }} }}
          : {{ type: "category", data: rows.map(r => r.name), axisLabel: {{ color: muted, rotate: 28 }}, axisLine: {{ lineStyle: {{ color: "rgba(138,167,191,.22)" }} }} }},
        yAxis: horizontal
          ? {{ type: "category", data: rows.map(r => r.name).reverse(), axisLabel: {{ color: muted }}, axisLine: {{ lineStyle: {{ color: "rgba(138,167,191,.22)" }} }} }}
          : {{ type: "value", axisLabel: {{ color: muted }}, splitLine: {{ lineStyle: {{ color: "rgba(138,167,191,.12)" }} }} }},
        series: [{{
          type: "bar",
          data: horizontal ? rows.map(r => r.value).reverse() : rows.map(r => r.value),
          barWidth: 16,
          itemStyle: {{ borderRadius: [4, 4, 0, 0] }}
        }}]
      }});
      return chart;
    }}

    function makePie(id, rows) {{
      const chart = echarts.init(document.getElementById(id));
      chart.setOption({{
        color: colors,
        tooltip: {{ trigger: "item" }},
        legend: {{ bottom: 0, textStyle: {{ color: muted }} }},
        series: [{{
          type: "pie",
          radius: ["48%", "72%"],
          center: ["50%", "43%"],
          data: rows,
          label: {{ color: chartText, formatter: "{{b}}\\n{{d}}%" }},
          labelLine: {{ lineStyle: {{ color: "rgba(207,239,255,.45)" }} }}
        }}]
      }});
      return chart;
    }}

    const charts = [
      makeBar("resourceChart", data.resourceTypeTop10),
      makePie("orderTypeChart", data.orderTypePie),
      makePie("chargeTypeChart", data.chargeTypePie),
      makeBar("zoneChart", data.zoneTop10, true)
    ];

    document.getElementById("alerts").innerHTML = data.alerts
      .map(item => `<div class="alert">${{item}}</div>`)
      .join("");

    document.getElementById("resourceTable").innerHTML = data.topResources
      .map(row => `<tr><td>${{row.resourceId}}</td><td>${{row.resourceType}}</td><td>${{row.orderCount}}</td><td class="amount">${{row.amount}}</td></tr>`)
      .join("");

    window.addEventListener("resize", () => charts.forEach(chart => chart.resize()));
  </script>
</body>
</html>
"""

    OUTPUT_FILE.write_text(html, encoding="utf-8")
    print(f"HTML 大屏已生成: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
