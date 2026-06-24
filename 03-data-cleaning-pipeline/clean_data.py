"""
clean_data.py — 지저분한 CSV/Excel을 분석 가능한 깨끗한 데이터로 바꾸는 파이프라인.

수작업으로 하던 "공백 제거 → 중복 삭제 → 날짜 통일 → 전화번호 포맷 → 빈칸 처리"를
한 번의 명령으로 처리하고, 무엇이 어떻게 바뀌었는지 리포트까지 남깁니다.

처리 단계
---------
1) 컬럼명 정리 (앞뒤 공백 제거)
2) 문자열 셀 트림 + 연속 공백 1칸으로
3) 완전 중복 행 제거
4) 날짜 컬럼 표준화 (YYYY-MM-DD) — 다양한 입력 형식 자동 인식
5) 전화번호 표준화 (010-1234-5678)
6) 이메일 소문자화 + 형식 검증 플래그
7) 빈 문자열/'-'/'N/A' → 실제 결측치(NaN)로 통일

사용 예
-------
    python clean_data.py 고객명단_raw.csv \
        --date-cols 가입일 생년월일 --phone-cols 연락처 --email-cols 이메일 \
        -o 고객명단_clean.csv
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

# Windows 콘솔(cp949)에서도 한글이 깨지지 않도록 UTF-8 출력 보장
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

NULL_TOKENS = {"", "-", "—", "n/a", "na", "null", "none", "없음", "."}
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def read_any(path: Path) -> pd.DataFrame:
    if path.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(path, dtype=str)
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def normalize_nulls(df: pd.DataFrame) -> pd.DataFrame:
    return df.apply(
        lambda col: col.map(
            lambda v: pd.NA if isinstance(v, str) and v.strip().lower() in NULL_TOKENS else v
        )
    )


def trim_whitespace(df: pd.DataFrame) -> pd.DataFrame:
    def squeeze(v):
        if isinstance(v, str):
            return re.sub(r"\s+", " ", v).strip()
        return v
    return df.apply(lambda col: col.map(squeeze))


def standardize_dates(df: pd.DataFrame, cols: list[str], report: list[str]) -> pd.DataFrame:
    for col in cols:
        if col not in df.columns:
            report.append(f"  ⚠ 날짜 컬럼 없음: {col}")
            continue
        parsed = pd.to_datetime(df[col], errors="coerce", format="mixed")
        bad = parsed.isna() & df[col].notna()
        df[col] = parsed.dt.strftime("%Y-%m-%d")
        report.append(f"  날짜 표준화 '{col}': 변환실패 {int(bad.sum())}건")
    return df


def standardize_phones(df: pd.DataFrame, cols: list[str], report: list[str]) -> pd.DataFrame:
    def fmt(v):
        if not isinstance(v, str):
            return v
        digits = re.sub(r"\D", "", v)
        if len(digits) == 11 and digits.startswith("010"):
            return f"{digits[:3]}-{digits[3:7]}-{digits[7:]}"
        if len(digits) == 10:
            return f"{digits[:3]}-{digits[3:6]}-{digits[6:]}"
        return v  # 알 수 없는 형식은 원본 유지
    for col in cols:
        if col not in df.columns:
            report.append(f"  ⚠ 전화 컬럼 없음: {col}")
            continue
        df[col] = df[col].map(fmt)
        report.append(f"  전화번호 표준화 '{col}' 완료")
    return df


def standardize_emails(df: pd.DataFrame, cols: list[str], report: list[str]) -> pd.DataFrame:
    for col in cols:
        if col not in df.columns:
            report.append(f"  ⚠ 이메일 컬럼 없음: {col}")
            continue
        df[col] = df[col].map(lambda v: v.lower() if isinstance(v, str) else v)
        invalid = df[col].map(
            lambda v: isinstance(v, str) and not EMAIL_RE.match(v)
        )
        df[f"{col}_유효"] = (~invalid).where(df[col].notna(), pd.NA)
        report.append(f"  이메일 표준화 '{col}': 형식오류 {int(invalid.sum())}건")
    return df


def clean(df: pd.DataFrame, date_cols, phone_cols, email_cols) -> tuple[pd.DataFrame, list[str]]:
    report: list[str] = []
    rows0 = len(df)

    df.columns = [c.strip() for c in df.columns]
    df = trim_whitespace(df)
    df = normalize_nulls(df)

    before_dup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    report.append(f"  중복 행 제거: {before_dup - len(df)}건")

    df = standardize_dates(df, date_cols, report)
    df = standardize_phones(df, phone_cols, report)
    df = standardize_emails(df, email_cols, report)

    missing = int(df.isna().sum().sum())
    report.insert(0, f"  입력 {rows0}행 → 출력 {len(df)}행, 결측치 총 {missing}개")
    return df, report


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="지저분한 표 데이터를 정제합니다.")
    p.add_argument("input", type=Path, help="입력 csv/xlsx")
    p.add_argument("-o", "--output", type=Path, default=None, help="출력 csv (기본: *_clean.csv)")
    p.add_argument("--date-cols", nargs="*", default=[], help="날짜로 표준화할 컬럼들")
    p.add_argument("--phone-cols", nargs="*", default=[], help="전화번호로 표준화할 컬럼들")
    p.add_argument("--email-cols", nargs="*", default=[], help="이메일로 표준화할 컬럼들")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.input.is_file():
        print(f"오류: 파일을 찾을 수 없습니다 → {args.input}")
        return 1

    out = args.output or args.input.with_name(args.input.stem + "_clean.csv")

    print(f"[1/2] 읽기: {args.input}")
    df = read_any(args.input)
    print("[2/2] 정제 중...")
    df, report = clean(df, args.date_cols, args.phone_cols, args.email_cols)

    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out, index=False, encoding="utf-8-sig")

    print("\n=== 정제 리포트 ===")
    print("\n".join(report))
    print(f"\n완료 ✓ → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
