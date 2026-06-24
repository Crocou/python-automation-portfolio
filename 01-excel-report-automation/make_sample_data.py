"""
make_sample_data.py — 데모용 매장별 매출 원본 파일을 생성합니다.
실제 의뢰 상황을 흉내 내기 위해 일부러 결측치/공백/형식 불일치를 섞었습니다.

    python make_sample_data.py        # ./sales_raw 에 3개 매장 파일 생성
"""

from __future__ import annotations

import random
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

random.seed(42)

STORES = ["강남점", "홍대점", "판교점"]
PRODUCTS = {
    "음료": ["아메리카노", "라떼", "콜드브루", "유자차"],
    "베이커리": ["크루아상", "스콘", "마들렌"],
    "디저트": ["치즈케이크", "티라미수", "마카롱"],
    "MD": ["텀블러", "원두500g"],
}
PRICE = {
    "아메리카노": 4500, "라떼": 5000, "콜드브루": 5500, "유자차": 5500,
    "크루아상": 4000, "스콘": 3500, "마들렌": 2500,
    "치즈케이크": 6500, "티라미수": 7000, "마카롱": 3000,
    "텀블러": 25000, "원두500g": 18000,
}


def make_store_df(store: str, start: date, days: int) -> pd.DataFrame:
    rows = []
    for d in range(days):
        day = start + timedelta(days=d)
        for _ in range(random.randint(8, 20)):
            category = random.choice(list(PRODUCTS))
            product = random.choice(PRODUCTS[category])
            rows.append({
                "날짜": day.strftime("%Y-%m-%d"),
                "매장": store,
                "상품": product,
                "카테고리": category,
                "수량": random.randint(1, 5),
                "단가": PRICE[product],
            })
    df = pd.DataFrame(rows)

    # --- 현실적인 '지저분함' 주입 ---
    # 1) 일부 단가를 결측으로
    df.loc[df.sample(frac=0.03, random_state=1).index, "단가"] = None
    # 2) 일부 수량을 문자열로 (형식 불일치)
    df["수량"] = df["수량"].astype(object)
    idx = df.sample(frac=0.02, random_state=2).index
    df.loc[idx, "수량"] = df.loc[idx, "수량"].map(lambda x: str(int(x)))
    # 3) 매장명에 공백 끼우기
    df.loc[df.sample(frac=0.05, random_state=3).index, "매장"] = f" {store} "
    return df


def main() -> None:
    out_dir = Path("sales_raw")
    out_dir.mkdir(exist_ok=True)
    start = date(2026, 4, 1)

    for i, store in enumerate(STORES):
        df = make_store_df(store, start, days=60)
        # 형식도 섞기: 일부는 csv, 일부는 xlsx
        if i % 2 == 0:
            path = out_dir / f"{store}_매출.csv"
            df.to_csv(path, index=False, encoding="utf-8-sig")
        else:
            path = out_dir / f"{store}_매출.xlsx"
            df.to_excel(path, index=False)
        print(f"생성: {path} ({len(df)}행)")

    print(f"\n완료 → {out_dir}/ 폴더에 샘플 매출 파일 생성됨")


if __name__ == "__main__":
    main()
