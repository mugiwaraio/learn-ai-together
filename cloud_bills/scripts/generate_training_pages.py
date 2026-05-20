from __future__ import annotations

from html import escape
from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
INPUT_FILE = BASE_DIR / "data" / "cloud-billing.xlsx"
OUTPUT_DIR = BASE_DIR / "outputs"
SHEET_NAME = "cloud"
AMOUNT_COL = "订单金额"
RESOURCE_ID_COL = "资源ID"


def money(value: float) -> str:
    return f"{value:,.2f}"


def safe(value: object) -> str:
    if pd.isna(value):
        return "未填写"
    return escape(str(value))


def table_html(rows: list[dict], columns: list[tuple[str, str]]) -> str:
    head = "".join(f"<th>{escape(label)}</th>" for _, label in columns)
    body = []
    for row in rows:
        cells = []
        for key, _ in columns:
            value = row.get(key, "")
            class_name = "amount" if "金额" in key or key == "value" else ""
            cells.append(f'<td class="{class_name}">{safe(value)}</td>')
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f"""
    <div class="table-wrap">
      <table>
        <thead><tr>{head}</tr></thead>
        <tbody>{''.join(body)}</tbody>
      </table>
    </div>
    """


def page(title: str, subtitle: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{escape(title)}</title>
  <style>
    :root {{
      --bg: #07111f;
      --panel: rgba(15, 34, 58, .9);
      --panel-strong: rgba(22, 50, 83, .94);
      --line: rgba(92, 175, 255, .22);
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
        radial-gradient(circle at 18% 0%, rgba(41,217,255,.17), transparent 28%),
        radial-gradient(circle at 86% 12%, rgba(93,242,168,.10), transparent 26%),
        linear-gradient(135deg, #06101d 0%, #091a2c 56%, #06101d 100%);
    }}
    .page {{
      width: min(1320px, 100vw);
      margin: 0 auto;
      padding: 28px;
    }}
    header {{
      display: flex;
      justify-content: space-between;
      align-items: end;
      gap: 24px;
      border-bottom: 1px solid var(--line);
      padding-bottom: 18px;
      margin-bottom: 18px;
    }}
    h1 {{ margin: 0; font-size: 30px; letter-spacing: 0; }}
    h2 {{ margin: 0 0 12px; font-size: 18px; }}
    h3 {{ margin: 20px 0 10px; font-size: 15px; color: #cfefff; }}
    .subtitle {{ color: var(--muted); margin-top: 8px; font-size: 14px; line-height: 1.6; }}
    .nav a {{
      color: var(--cyan);
      text-decoration: none;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 8px 10px;
      margin-left: 8px;
      display: inline-block;
      font-size: 13px;
    }}
    .grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }}
    .two {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }}
    .card {{
      background: linear-gradient(180deg, var(--panel-strong), var(--panel));
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 16px;
      box-shadow: 0 16px 48px rgba(0,0,0,.24);
    }}
    .metric-label {{ color: var(--muted); font-size: 13px; }}
    .metric-value {{ margin-top: 10px; font-size: 26px; font-weight: 700; color: var(--cyan); }}
    .callout {{
      border-left: 3px solid var(--amber);
      background: rgba(255,209,102,.08);
      padding: 12px 14px;
      color: #ffe8ad;
      line-height: 1.7;
      border-radius: 0 8px 8px 0;
    }}
    ul {{ margin: 0; padding-left: 20px; line-height: 1.75; color: #d8ecfb; }}
    p {{ line-height: 1.75; color: #d8ecfb; }}
    .table-wrap {{ overflow: auto; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
    th, td {{
      padding: 10px 8px;
      border-bottom: 1px solid rgba(138,167,191,.14);
      text-align: left;
      white-space: nowrap;
    }}
    th {{ color: var(--muted); font-weight: 500; }}
    td.amount {{ color: var(--amber); font-weight: 700; text-align: right; }}
    .prompt {{
      white-space: pre-wrap;
      background: rgba(0,0,0,.2);
      border: 1px solid rgba(138,167,191,.16);
      border-radius: 8px;
      padding: 14px;
      color: #b9d7ea;
      line-height: 1.65;
      font-size: 13px;
    }}
    @media (max-width: 1000px) {{
      .grid, .two {{ grid-template-columns: 1fr; }}
      header {{ display: block; }}
      .nav {{ margin-top: 12px; }}
      .nav a {{ margin: 0 6px 6px 0; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <header>
      <div>
        <h1>{escape(title)}</h1>
        <div class="subtitle">{escape(subtitle)}</div>
      </div>
      <nav class="nav">
        <a href="index.html">目录</a>
        <a href="01-data-understanding.html">读懂账单</a>
        <a href="02-cost-analysis.html">成本分析</a>
        <a href="03-anomaly-review.html">异常复核</a>
        <a href="04-executive-summary.html">管理摘要</a>
      </nav>
    </header>
    {body}
  </div>
</body>
</html>
"""


def group_summary(df: pd.DataFrame, group_col: str, top_n: int = 10) -> pd.DataFrame:
    return (
        df.groupby(group_col, dropna=False)
        .agg(订单数=(AMOUNT_COL, "size"), 金额=(AMOUNT_COL, "sum"), 资源数=(RESOURCE_ID_COL, "nunique"))
        .sort_values("金额", ascending=False)
        .head(top_n)
        .reset_index()
    )


def write(path: str, html: str) -> None:
    (OUTPUT_DIR / path).write_text(html, encoding="utf-8")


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

    resource_type = group_summary(df, "资源类型", 10)
    order_type = group_summary(df, "订单类型", 10)
    charge_type = group_summary(df, "计价方式", 10)
    zone = group_summary(df, "可用区", 10)
    top_resources = (
        df.groupby([RESOURCE_ID_COL, "资源类型"], dropna=False)
        .agg(订单数=(AMOUNT_COL, "size"), 金额=(AMOUNT_COL, "sum"))
        .sort_values("金额", ascending=False)
        .head(10)
        .reset_index()
    )
    anomaly_rows = df[
        (df[AMOUNT_COL] < 0)
        | (df[AMOUNT_COL] == 0)
        | (df["订单类型"].isin(["删除", "降级", "升级"]))
        | (df[AMOUNT_COL] >= df[AMOUNT_COL].quantile(0.99))
    ].copy()
    anomaly_rows["复核原因"] = anomaly_rows.apply(
        lambda row: "高金额订单"
        if row[AMOUNT_COL] >= df[AMOUNT_COL].quantile(0.99)
        else "负金额或调整类订单"
        if row[AMOUNT_COL] < 0 or row["订单类型"] in ["删除", "降级", "升级"]
        else "零金额订单",
        axis=1,
    )
    anomaly_rows = anomaly_rows.sort_values(AMOUNT_COL, ascending=False).head(20)

    columns_profile = []
    dimension_cols = ["订单类型", "订单状态", "资源ID", "资源类型", "地域", "可用区", "计价方式", "账期"]
    metric_cols = ["订单金额", "资源数量"]
    for col in df.columns:
        if col in dimension_cols:
            role = "分析维度"
        elif col in metric_cols:
            role = "统计指标"
        else:
            role = "辅助字段"
        columns_profile.append(
            {
                "字段": col,
                "角色": role,
                "唯一值数量": int(df[col].nunique(dropna=True)),
                "缺失值": int(df[col].isna().sum()),
            }
        )

    index_body = """
    <section class="grid">
      <div class="card"><h2>01 读懂账单</h2><p>字段含义、维度指标、数据质量检查。</p><p><a href="01-data-understanding.html">打开页面</a></p></div>
      <div class="card"><h2>02 成本分析</h2><p>资源类型、订单类型、计价方式、可用区等多维汇总。</p><p><a href="02-cost-analysis.html">打开页面</a></p></div>
      <div class="card"><h2>03 异常复核</h2><p>负金额、零金额、调整类订单、高金额资源复核。</p><p><a href="03-anomaly-review.html">打开页面</a></p></div>
      <div class="card"><h2>04 管理摘要</h2><p>面向管理层的云成本摘要和运营建议。</p><p><a href="04-executive-summary.html">打开页面</a></p></div>
      <div class="card"><h2>05 最终大屏</h2><p>完整 ECharts 云账单经营分析驾驶舱。</p><p><a href="cloud-billing-dashboard.html">打开页面</a></p></div>
    </section>
    """
    write("index.html", page("云账单分析展示目录", "按步骤展示字段理解、成本分析、异常复核、管理摘要和最终大屏。", index_body))

    understanding_body = f"""
    <section class="grid">
      <div class="card"><div class="metric-label">字段数量</div><div class="metric-value">{len(df.columns)}</div></div>
      <div class="card"><div class="metric-label">订单记录</div><div class="metric-value">{order_count:,}</div></div>
      <div class="card"><div class="metric-label">账期</div><div class="metric-value">2023-05</div></div>
    </section>
    <section class="card" style="margin-top:14px">
      <h2>字段理解结果</h2>
      {table_html(columns_profile, [("字段", "字段"), ("角色", "角色"), ("唯一值数量", "唯一值数量"), ("缺失值", "缺失值")])}
    </section>
    <section class="two" style="margin-top:14px">
      <div class="card"><h2>适合做维度分析的字段</h2><ul>{"".join(f"<li>{escape(col)}</li>" for col in dimension_cols)}</ul></div>
      <div class="card"><h2>适合做指标统计的字段</h2><ul>{"".join(f"<li>{escape(col)}</li>" for col in metric_cols)}</ul></div>
    </section>
    <section class="card" style="margin-top:14px">
      <h2>结论</h2>
      <div class="callout">这份账单适合做资源类型、订单类型、计价方式、地域/可用区、高费用资源和异常复核分析。建议先解释字段，再进入统计和可视化。</div>
    </section>
    """
    write("01-data-understanding.html", page("01 读懂账单", "对应提示词：字段含义、维度指标、数据质量检查。", understanding_body))

    cost_body = f"""
    <section class="grid">
      <div class="card"><div class="metric-label">总订单金额</div><div class="metric-value">{money(total_amount)}</div></div>
      <div class="card"><div class="metric-label">订单数</div><div class="metric-value">{order_count:,}</div></div>
      <div class="card"><div class="metric-label">资源数</div><div class="metric-value">{resource_count:,}</div></div>
      <div class="card"><div class="metric-label">资源类型数</div><div class="metric-value">{resource_type_count}</div></div>
      <div class="card"><div class="metric-label">最高单笔金额</div><div class="metric-value">{money(float(max_order[AMOUNT_COL]))}</div></div>
      <div class="card"><div class="metric-label">最高单笔资源</div><div class="metric-value" style="font-size:18px">{safe(max_order[RESOURCE_ID_COL])}</div></div>
    </section>
    <section class="two" style="margin-top:14px">
      <div class="card"><h2>资源类型金额 TOP 10</h2>{table_html(resource_type.to_dict("records"), [("资源类型", "资源类型"), ("订单数", "订单数"), ("资源数", "资源数"), ("金额", "金额")])}</div>
      <div class="card"><h2>订单类型汇总</h2>{table_html(order_type.to_dict("records"), [("订单类型", "订单类型"), ("订单数", "订单数"), ("资源数", "资源数"), ("金额", "金额")])}</div>
      <div class="card"><h2>计价方式汇总</h2>{table_html(charge_type.to_dict("records"), [("计价方式", "计价方式"), ("订单数", "订单数"), ("资源数", "资源数"), ("金额", "金额")])}</div>
      <div class="card"><h2>可用区金额 TOP 10</h2>{table_html(zone.to_dict("records"), [("可用区", "可用区"), ("订单数", "订单数"), ("资源数", "资源数"), ("金额", "金额")])}</div>
    </section>
    """
    write("02-cost-analysis.html", page("02 多维度成本分析", "对应提示词：总金额、资源类型、订单类型、计价方式和可用区分析。", cost_body))

    anomaly_body = f"""
    <section class="grid">
      <div class="card"><div class="metric-label">负金额订单</div><div class="metric-value">{int((df[AMOUNT_COL] < 0).sum())}</div></div>
      <div class="card"><div class="metric-label">零金额订单</div><div class="metric-value">{int((df[AMOUNT_COL] == 0).sum())}</div></div>
      <div class="card"><div class="metric-label">删除/降级/升级订单</div><div class="metric-value">{int(df["订单类型"].isin(["删除", "降级", "升级"]).sum())}</div></div>
    </section>
    <section class="card" style="margin-top:14px">
      <h2>复核清单样例 TOP 20</h2>
      {table_html(anomaly_rows[[RESOURCE_ID_COL, "资源类型", "地域", "可用区", "订单类型", AMOUNT_COL, "复核原因"]].to_dict("records"), [(RESOURCE_ID_COL, "资源 ID"), ("资源类型", "资源类型"), ("地域", "地域"), ("可用区", "可用区"), ("订单类型", "订单类型"), (AMOUNT_COL, "订单金额"), ("复核原因", "复核原因")])}
    </section>
    <section class="card" style="margin-top:14px">
      <h2>结论</h2>
      <div class="callout">异常不等于错误。AI 负责筛选复核项，运营负责判断原因，正式出账仍需财务确认。</div>
    </section>
    """
    write("03-anomaly-review.html", page("03 异常识别与复核清单", "对应提示词：负金额、高金额、调整类订单和零金额记录复核。", anomaly_body))

    top_resource_type = resource_type.iloc[0]
    top_zone = zone.iloc[0]
    executive_body = f"""
    <section class="card">
      <h2>管理层摘要</h2>
      <p>本月云账单总订单金额为 <strong>{money(total_amount)}</strong>，共 <strong>{order_count:,}</strong> 条订单记录，涉及 <strong>{resource_count:,}</strong> 个资源 ID 和 <strong>{resource_type_count}</strong> 类资源类型。</p>
      <p>成本主要集中在 <strong>{safe(top_resource_type["资源类型"])}</strong>，该资源类型金额为 <strong>{money(float(top_resource_type["金额"]))}</strong>。可用区维度中，<strong>{safe(top_zone["可用区"])}</strong> 金额最高，金额为 <strong>{money(float(top_zone["金额"]))}</strong>。</p>
      <p>订单结构以续费和按月计费为主，说明存量资源成本是本月主要成本来源。建议优先复核高费用资源、数据库类资源和调整类订单。</p>
    </section>
    <section class="two" style="margin-top:14px">
      <div class="card"><h2>风险提示</h2><ul><li>高金额资源需要核对规格、周期和计价方式。</li><li>负金额、删除、降级订单需要保留人工确认记录。</li><li>英国伦敦可用区金额较高，建议单独拆解资源结构。</li></ul></div>
      <div class="card"><h2>运营建议</h2><ul><li>每月固定输出资源类型金额 TOP 10。</li><li>将高费用资源纳入续费前复核清单。</li><li>对后付费资源增加周期趋势分析。</li></ul></div>
    </section>
    """
    write("04-executive-summary.html", page("04 管理层摘要", "对应提示词：把账单分析结果转成管理层可读结论。", executive_body))

    dashboard_guide_body = """
    <section class="card">
      <h2>最终大屏展示</h2>
      <p>最终大屏页面用于展示完整视觉化结果，包括核心 KPI、资源类型 TOP 10、订单类型占比、计价方式占比、可用区排行、高费用资源和异常提醒。</p>
      <p><a href="cloud-billing-dashboard.html">打开云账单经营分析驾驶舱</a></p>
    </section>
    <section class="card" style="margin-top:14px">
      <h2>展示顺序</h2>
      <ul>
        <li>先用 01 到 04 页面展示每段分析结果。</li>
        <li>最后打开完整大屏，展示从账单分析到可视化大屏的完整流程。</li>
      </ul>
    </section>
    """
    write("05-dashboard-guide.html", page("05 HTML 大屏说明", "对应提示词：生成最终 HTML 可视化大屏。", dashboard_guide_body))

    print("培训展示页已生成:")
    for name in [
        "index.html",
        "01-data-understanding.html",
        "02-cost-analysis.html",
        "03-anomaly-review.html",
        "04-executive-summary.html",
        "05-dashboard-guide.html",
    ]:
        print(f"- {OUTPUT_DIR / name}")


if __name__ == "__main__":
    main()
