# Python 업무 자동화 포트폴리오

> 엑셀 반복작업, 데이터 정제, 파일 정리를 **유지보수 가능한 Python 코드**로 자동화합니다.
> "돌아가기만 하는 코드"가 아니라, 인수인계와 수정이 쉬운 코드를 지향합니다.

IT SaaS 기업에서 2년간 Python 자동화(VBA→Python 마이그레이션, OCR 배치 처리,
용어 관리 도구)를 직접 설계·운영한 경험을 바탕으로 만든 실전 샘플 모음입니다.

---

## 샘플 목록

| # | 프로젝트 | 무엇을 해결하나 | 핵심 기술 |
|---|----------|----------------|-----------|
| 01 | [엑셀 리포트 자동화](01-excel-report-automation/) | 매장별 매출 원본 여러 개 → 차트 포함 통합 리포트 1개 | pandas, openpyxl |
| 02 | [파일 일괄 정리](02-file-batch-organizer/) | 어수선한 폴더를 확장자·날짜별 자동 분류, 중복 제거 | 표준 라이브러리만 |
| 03 | [데이터 정제 파이프라인](03-data-cleaning-pipeline/) | 공백·중복·형식불일치투성이 CSV → 분석 가능한 깨끗한 데이터 | pandas |

각 폴더의 `README.md`에 **Before / After** 예시와 실행 방법이 있습니다.

---

## 빠른 실행

```bash
# 1) 의존성 설치 (01, 03)
pip install pandas openpyxl

# 2) 샘플 데이터 생성 → 실행 (예: 엑셀 리포트)
cd 01-excel-report-automation
python make_sample_data.py
python excel_report_automation.py ./sales_raw -o 월간리포트.xlsx
```

02번 파일 정리 도구는 설치 없이 바로 동작합니다:

```bash
cd 02-file-batch-organizer
python file_organizer.py <폴더경로> --by-ext --dry-run   # 미리보기
```

---

## 코드에서 신경 쓴 것

- **안전장치 우선** — `--dry-run` 미리보기, 파일명 충돌 시 자동 넘버링, 원본 비파괴
- **읽히는 코드** — 타입 힌트, 함수 단위 분리, 한글 docstring과 주석
- **현실적인 입력 가정** — 결측치·공백·형식 불일치가 섞인 "지저분한" 실데이터를 전제
- **CLI 친화** — `argparse` 기반, 옵션 조합으로 재사용 가능

---

## 의뢰 문의

엑셀/데이터/파일 관련 반복 업무가 있으시면, 현재 작업 방식만 알려주셔도
자동화 가능 여부와 견적을 안내드립니다.
