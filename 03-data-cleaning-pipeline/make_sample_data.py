"""
make_sample_data.py — 정제 데모용 '지저분한' 고객 명단을 생성합니다.

    python make_sample_data.py     # ./고객명단_raw.csv 생성
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

import pandas as pd

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

random.seed(7)

NAMES = ["김민준", "이서연", "박도윤", "최지우", "정하준", "강서윤", "조은우", "윤지호"]
DOMAINS = ["gmail.com", "naver.com", "daum.net", "kakao.com"]


def messy_phone() -> str:
    n = f"010{random.randint(10000000, 99999999)}"
    return random.choice([
        n,                                   # 0101234...
        f"{n[:3]}-{n[3:7]}-{n[7:]}",         # 정상
        f"{n[:3]}.{n[3:7]}.{n[7:]}",         # 점 구분
        f"+82 {n[1:3]} {n[3:7]} {n[7:]}",    # 국제표기
    ])


def messy_date() -> str:
    y, m, d = random.randint(2023, 2026), random.randint(1, 12), random.randint(1, 28)
    return random.choice([
        f"{y}-{m:02d}-{d:02d}",
        f"{y}/{m:02d}/{d:02d}",
        f"{y}.{m}.{d}",
        f"{y}년 {m}월 {d}일",
    ])


def main() -> None:
    rows = []
    for _ in range(120):
        name = random.choice(NAMES)
        email = f"{name}{random.randint(1, 99)}@{random.choice(DOMAINS)}"
        # 일부러 망가진 이메일 섞기
        if random.random() < 0.08:
            email = email.replace("@", "")
        rows.append({
            "이름": random.choice([name, f"  {name} ", name.upper()]),
            "연락처": messy_phone(),
            "이메일": random.choice([email, email.upper(), "-"]),
            "가입일": random.choice([messy_date(), "", "N/A"]),
        })

    df = pd.DataFrame(rows)
    # 완전 중복 행 10개 추가
    df = pd.concat([df, df.sample(10, random_state=1)], ignore_index=True)

    path = Path("고객명단_raw.csv")
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"생성: {path} ({len(df)}행, 중복·결측·형식불일치 포함)")


if __name__ == "__main__":
    main()
