"""
excel_report_automation.py — 여러 매장의 원본 매출 파일을 하나의 정돈된
경영 리포트(Excel)로 자동 변환합니다.

"매일 매장별 엑셀을 열어서 복붙 → 합계 → 표 만들기"를 한 번에 끝내는 도구.
Excel VBA 매크로로 흔히 하던 작업을, 유지보수 쉬운 Python으로 옮긴 예시입니다.

입력
----
input_dir 안의 여러 매출 파일 (.csv 또는 .xlsx).
각 파일은 최소한 다음 컬럼을 포함한다고 가정:
    날짜, 매장, 상품, 카테고리, 수량, 단가

처리
----
1) 폴더 안 모든 파일을 읽어 하나로 병합
2) 결측치 제거 / 숫자형 변환 / 매출액(=수량*단가) 계산
3) 매장별 · 카테고리별 · 월별 요약 집계
4) 여러 시트로 구성된 서식 적용 리포트(.xlsx) 출력
   - 표지(요약 KPI)  - 매장별  - 카테고리별  - 월별  - 원본통합

사용 예
-------
    python excel_report_automation.py ./sales_raw -o 월간리포트.xlsx
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

# Windows 콘솔(cp949)에서도 한글이 깨지지 않도록 UTF-8 출력 보장
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows

REQUIRED_COLUMNS = ["날짜", "매장", "상품", "카테고리", "수량", "단가"]

# --- 서식 상수 ---------------------------------------------------------------
HEADER_FILL = PatternFill("solid", fgColor="305496")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
TITLE_FONT = Font(bold=True, size=16, color="305496")
KPI_LABEL_FONT = Font(size=11, color="595959")
KPI_VALUE_FONT = Font(bold=True, size=14)
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WON = '#,##0"원"'


def load_and_merge(input_dir: Path) -> pd.DataFrame:
    """폴더 안의 모든 csv/xlsx를 읽어 하나의 DataFrame으로 병합."""
    files = sorted(
        [p for p in input_dir.iterdir()
         if p.suffix.lower() in (".csv", ".xlsx") and not p.name.startswith("~$")]
    )
    if not files:
        raise FileNotFoundError(f"입력 파일이 없습니다: {input_dir}")

    frames = []
    for f in files:
        df = pd.read_csv(f) if f.suffix.lower() == ".csv" else pd.read_excel(f)
        missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
        if missing:
            print(f"  ⚠ 건너뜀 {f.name}: 누락 컬럼 {missing}")
            continue
        df["__source"] = f.name
        frames.append(df)
        print(f"  ✓ 읽음 {f.name}: {len(df)}행")

    if not frames:
        raise ValueError("유효한 입력 파일이 없습니다 (필수 컬럼 확인).")
    return pd.concat(frames, ignore_index=True)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """결측치 정리, 타입 변환, 매출액·월 파생 컬럼 생성."""
    before = len(df)
    df = df.dropna(subset=REQUIRED_COLUMNS).copy()

    df["날짜"] = pd.to_datetime(df["날짜"], errors="coerce")
    df["수량"] = pd.to_numeric(df["수량"], errors="coerce")
    df["단가"] = pd.to_numeric(df["단가"], errors="coerce")
    df = df.dropna(subset=["날짜", "수량", "단가"])

    df["매출액"] = (df["수량"] * df["단가"]).astype("int64")
    df["월"] = df["날짜"].dt.strftime("%Y-%m")

    print(f"  정제: {before}행 → {len(df)}행 (제거 {before - len(df)}행)")
    return df


def summarize(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """매장별/카테고리별/월별 요약 집계를 만든다."""
    by_store = (df.groupby("매장", as_index=False)
                  .agg(매출액=("매출액", "sum"), 판매수량=("수량", "sum"))
                  .sort_values("매출액", ascending=False))
    by_cat = (df.groupby("카테고리", as_index=False)
                .agg(매출액=("매출액", "sum"), 판매수량=("수량", "sum"))
                .sort_values("매출액", ascending=False))
    by_month = (df.groupby("월", as_index=False)
                  .agg(매출액=("매출액", "sum"), 판매수량=("수량", "sum"))
                  .sort_values("월"))
    return {"매장별": by_store, "카테고리별": by_cat, "월별": by_month}


# --- Excel 출력 --------------------------------------------------------------
def _style_table(ws, df: pd.DataFrame, start_row: int = 1) -> int:
    """DataFrame을 워크시트에 헤더 서식 + 테두리 + 통화서식으로 기록."""
    for r in dataframe_to_rows(df, index=False, header=True):
        ws.append(r)

    for col_idx, col_name in enumerate(df.columns, start=1):
        cell = ws.cell(row=start_row, column=col_idx)
        cell.fill, cell.font = HEADER_FILL, HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in ws.iter_rows(min_row=start_row,
                            max_row=start_row + len(df),
                            max_col=len(df.columns)):
        for cell in row:
            cell.border = BORDER
            if cell.row > start_row and isinstance(cell.value, (int, float)):
                cell.number_format = WON if "액" in str(df.columns[cell.column - 1]) else "#,##0"

    for col_idx, col_name in enumerate(df.columns, start=1):
        width = max(len(str(col_name)),
                    *(len(f"{v:,}") if isinstance(v, (int, float)) else len(str(v))
                      for v in df[col_name])) + 4
        ws.column_dimensions[get_column_letter(col_idx)].width = min(width, 40)
    return start_row + len(df)


def _add_bar_chart(ws, df: pd.DataFrame, title: str, anchor: str) -> None:
    """첫 컬럼=범주, '매출액' 컬럼=값으로 막대 차트 추가."""
    chart = BarChart()
    chart.title, chart.type, chart.style = title, "col", 10
    chart.height, chart.width = 8, 16
    value_col = list(df.columns).index("매출액") + 1
    data = Reference(ws, min_col=value_col, min_row=1, max_row=len(df) + 1)
    cats = Reference(ws, min_col=1, min_row=2, max_row=len(df) + 1)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    ws.add_chart(chart, anchor)


def write_report(df: pd.DataFrame, summaries: dict[str, pd.DataFrame],
                 out_path: Path) -> None:
    from openpyxl import Workbook

    wb = Workbook()

    # 표지 / KPI
    cover = wb.active
    cover.title = "요약"
    cover["B2"] = "월간 매출 리포트"
    cover["B2"].font = TITLE_FONT
    period = f"{df['날짜'].min():%Y-%m-%d} ~ {df['날짜'].max():%Y-%m-%d}"
    kpis = [
        ("분석 기간", period),
        ("총 매출액", int(df["매출액"].sum())),
        ("총 판매수량", int(df["수량"].sum())),
        ("거래 건수", len(df)),
        ("매장 수", df["매장"].nunique()),
        ("최고 매출 매장", summaries["매장별"].iloc[0]["매장"]),
    ]
    for i, (label, value) in enumerate(kpis, start=4):
        c_label, c_value = cover.cell(row=i, column=2), cover.cell(row=i, column=3)
        c_label.value, c_label.font = label, KPI_LABEL_FONT
        c_value.value, c_value.font = value, KPI_VALUE_FONT
        if isinstance(value, int) and "액" in label:
            c_value.number_format = WON
        elif isinstance(value, int):
            c_value.number_format = "#,##0"
    cover.column_dimensions["B"].width = 18
    cover.column_dimensions["C"].width = 26

    # 요약 시트들 (차트 포함)
    for name, sdf in summaries.items():
        ws = wb.create_sheet(name)
        _style_table(ws, sdf)
        if name in ("매장별", "카테고리별", "월별"):
            anchor_col = get_column_letter(len(sdf.columns) + 2)
            _add_bar_chart(ws, sdf, f"{name} 매출액", f"{anchor_col}2")

    # 원본 통합 데이터
    raw = wb.create_sheet("원본통합")
    export_cols = ["날짜", "매장", "상품", "카테고리", "수량", "단가", "매출액", "월"]
    raw_df = df[export_cols].copy()
    raw_df["날짜"] = raw_df["날짜"].dt.strftime("%Y-%m-%d")
    _style_table(raw, raw_df)
    raw.freeze_panes = "A2"

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out_path)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="매장별 매출 원본을 통합 Excel 리포트로 변환")
    p.add_argument("input_dir", type=Path, help="원본 csv/xlsx가 있는 폴더")
    p.add_argument("-o", "--output", type=Path, default=Path("매출리포트.xlsx"),
                   help="출력 파일명 (기본 매출리포트.xlsx)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.input_dir.is_dir():
        print(f"오류: 폴더를 찾을 수 없습니다 → {args.input_dir}")
        return 1

    print(f"[1/4] 파일 병합: {args.input_dir}")
    df = load_and_merge(args.input_dir)
    print("[2/4] 데이터 정제")
    df = clean(df)
    print("[3/4] 요약 집계")
    summaries = summarize(df)
    print(f"[4/4] 리포트 생성: {args.output}")
    write_report(df, summaries, args.output)

    total = int(df["매출액"].sum())
    print(f"\n완료 ✓  총매출 {total:,}원, {len(df)}건 → {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
