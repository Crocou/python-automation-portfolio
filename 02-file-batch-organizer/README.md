# 02. 파일 일괄 정리 도구

어수선한 폴더(다운로드 폴더, 스캔본 모음 등)를 **규칙 기반으로 자동 정리**합니다.
**표준 라이브러리만** 쓰므로 설치 없이 바로 동작합니다 (Python 3.9+).

---

## Before / After

**Before** — 뒤죽박죽 다운로드 폴더

```
Downloads/
├─ a.txt
├─ a_copy.txt      ← a.txt와 내용 동일 (중복)
├─ report.csv
├─ img.png
├─ notes.md
└─ file.xyz
```

**After** — `--dedupe --by-ext` 실행 후

```
Downloads/
├─ Documents/
│  ├─ a.txt
│  └─ notes.md
├─ Images/
│  └─ img.png
├─ Spreadsheets/
│  └─ report.csv
├─ Others/
│  └─ file.xyz
└─ _duplicates/
   └─ a_copy.txt    ← 중복은 삭제 대신 격리 (안전)
```

---

## 기능

| 옵션 | 동작 |
|------|------|
| `--by-ext` | 확장자별 폴더(Images, Documents, …)로 분류 |
| `--by-date` | 수정일 기준 `YYYY/YYYY-MM/` 폴더로 분류 |
| `--rename` | `접두어 + 연번` 으로 일괄 리네임 |
| `--dedupe` | 내용(SHA-256)이 같은 중복을 `_duplicates/`로 격리 |
| `--dry-run` | **실제 변경 없이** 무엇이 바뀔지 미리보기 |

---

## 사용 예

```bash
# 1) 먼저 미리보기로 안전하게 확인 (권장)
python file_organizer.py ./Downloads --by-ext --dry-run

# 2) 확장자별 실제 정리
python file_organizer.py ./Downloads --by-ext

# 3) 사진을 촬영 연/월 폴더로
python file_organizer.py ./Photos --by-date

# 4) 스캔본을 invoice_001.pdf, invoice_002.pdf … 로 리네임
python file_organizer.py ./Scans --rename --prefix invoice_ --digits 3

# 5) 중복 격리
python file_organizer.py ./Downloads --dedupe
```

> 여러 옵션을 함께 줄 수 있습니다: `--dedupe --by-ext`

---

## 안전 설계

- **비파괴** — 삭제하지 않고 이동/격리만 (중복도 `_duplicates/`에 보관)
- **충돌 방지** — 같은 이름 존재 시 ` (1)`, ` (2)` 자동 부여
- **미리보기** — `--dry-run`으로 결과를 먼저 확인 후 실행
- 분류 규칙(`CATEGORY_MAP`)은 코드 상단에서 쉽게 수정 가능
