from __future__ import annotations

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


def grouped_summary(df: pd.DataFrame, group_col: str, top_n: int = 10) -> list[dict]:
    result = (
        df.groupby(group_col, dropna=False)
        .agg(
            订单数=(AMOUNT_COL, "size"),
            金额=(AMOUNT_COL, "sum"),
            资源数=(RESOURCE_ID_COL, "nunique"),
        )
        .sort_values("金额", ascending=False)
        .head(top_n)
        .reset_index()
    )
    return result.to_dict(orient="records")


def main() -> None:
    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"找不到文件: {INPUT_FILE}")

    df = pd.read_excel(INPUT_FILE, sheet_name=SHEET_NAME)
    df[AMOUNT_COL] = pd.to_numeric(df[AMOUNT_COL], errors="coerce").fillna(0)

    total_amount = float(df[AMOUNT_COL].sum())
    order_count = int(len(df))
    resource_count = int(df[RESOURCE_ID_COL].nunique())
    resource_type_count = int(df["资源类型"].nunique())
    max_order = df.loc[df[AMOUNT_COL].idxmax()]

    resource_type_top = grouped_summary(df, "资源类型")
    order_type_summary = grouped_summary(df, "订单类型")
    charge_type_summary = grouped_summary(df, "计价方式")
    zone_top = grouped_summary(df, "可用区")
    top_resources = (
        df.groupby([RESOURCE_ID_COL, "资源类型"], dropna=False)
        .agg(订单数=(AMOUNT_COL, "size"), 金额=(AMOUNT_COL, "sum"))
        .sort_values("金额", ascending=False)
        .head(10)
        .reset_index()
    )

    print("云账单分析完成")
    print("=" * 48)
    print(f"总订单金额: {money(total_amount)}")
    print(f"订单数: {order_count}")
    print(f"资源数: {resource_count}")
    print(f"资源类型数: {resource_type_count}")
    print(f"最高单笔金额: {money(float(max_order[AMOUNT_COL]))}")
    print(f"最高单笔资源: {max_order[RESOURCE_ID_COL]} / {max_order['资源类型']}")

    print("\n资源类型金额 TOP 10")
    print("-" * 48)
    for row in resource_type_top:
        print(f"{row['资源类型']}: {money(float(row['金额']))} / 订单数 {int(row['订单数'])}")

    print("\n订单类型汇总")
    print("-" * 48)
    for row in order_type_summary:
        print(f"{row['订单类型']}: {money(float(row['金额']))} / 订单数 {int(row['订单数'])}")

    print("\n计价方式汇总")
    print("-" * 48)
    for row in charge_type_summary:
        print(f"{row['计价方式']}: {money(float(row['金额']))} / 订单数 {int(row['订单数'])}")

    print("\n可用区金额 TOP 10")
    print("-" * 48)
    for row in zone_top:
        print(f"{row['可用区']}: {money(float(row['金额']))} / 资源数 {int(row['资源数'])}")

    print("\n高费用资源 TOP 10")
    print("-" * 48)
    for _, row in top_resources.iterrows():
        print(f"{row[RESOURCE_ID_COL]} / {row['资源类型']}: {money(float(row['金额']))}")

    print("\n异常复核")
    print("-" * 48)
    print(f"负金额订单数: {int((df[AMOUNT_COL] < 0).sum())}")
    print(f"零金额订单数: {int((df[AMOUNT_COL] == 0).sum())}")
    print(f"删除订单数: {int((df['订单类型'] == '删除').sum())}")
    print(f"降级订单数: {int((df['订单类型'] == '降级').sum())}")
    print(f"升级订单数: {int((df['订单类型'] == '升级').sum())}")


if __name__ == "__main__":
    main()
