"""
file_organizer.py — 어수선한 폴더를 규칙 기반으로 자동 정리하는 도구.

표준 라이브러리만 사용하므로 별도 설치가 필요 없습니다 (Python 3.9+).

기능
----
1) 확장자별 분류 : 파일을 'Images/', 'Documents/' 같은 카테고리 폴더로 이동
2) 날짜별 분류   : 수정일 기준 'YYYY/YYYY-MM/' 구조로 정리
3) 이름 일괄 변경 : 접두어 + 연번 + 원본명 패턴으로 리네임
4) 중복 탐지      : 내용 해시(SHA-256)로 동일 파일을 찾아 격리
5) 미리보기(--dry-run) : 실제 이동 전에 무엇이 바뀌는지 먼저 출력

사용 예
-------
    # 무엇이 바뀌는지 먼저 확인 (안전)
    python file_organizer.py ./Downloads --by-ext --dry-run

    # 확장자별로 실제 정리
    python file_organizer.py ./Downloads --by-ext

    # 수정일 기준 연/월 폴더로 정리
    python file_organizer.py ./Photos --by-date

    # 'invoice_' 접두어 + 3자리 연번으로 일괄 리네임
    python file_organizer.py ./Scans --rename --prefix invoice_ --digits 3

    # 중복 파일을 _duplicates 폴더로 격리
    python file_organizer.py ./Downloads --dedupe
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path

# Windows 콘솔(cp949)에서도 한글이 깨지지 않도록 UTF-8 출력 보장
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

# 확장자 → 카테고리 매핑. 필요에 맞게 자유롭게 수정하세요.
CATEGORY_MAP: dict[str, tuple[str, ...]] = {
    "Images": ("jpg", "jpeg", "png", "gif", "bmp", "webp", "heic", "svg"),
    "Documents": ("pdf", "doc", "docx", "hwp", "txt", "rtf", "md", "odt"),
    "Spreadsheets": ("xls", "xlsx", "xlsm", "csv", "tsv"),
    "Presentations": ("ppt", "pptx", "key"),
    "Archives": ("zip", "rar", "7z", "tar", "gz"),
    "Audio": ("mp3", "wav", "flac", "m4a", "aac"),
    "Video": ("mp4", "mov", "avi", "mkv", "wmv"),
    "Code": ("py", "js", "ts", "java", "c", "cpp", "html", "css", "json"),
}


def category_for(suffix: str) -> str:
    """확장자에 해당하는 카테고리명을 반환. 매핑에 없으면 'Others'."""
    ext = suffix.lower().lstrip(".")
    for category, exts in CATEGORY_MAP.items():
        if ext in exts:
            return category
    return "Others"


def file_hash(path: Path, chunk_size: int = 1 << 16) -> str:
    """파일 내용을 SHA-256으로 해싱 (대용량도 메모리 안전하게 청크 단위)."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def iter_files(folder: Path):
    """폴더 바로 아래의 일반 파일만 순회 (하위 폴더/숨김파일 제외)."""
    for item in folder.iterdir():
        if item.is_file() and not item.name.startswith("."):
            yield item


def unique_destination(dest: Path) -> Path:
    """대상 경로가 이미 있으면 ' (1)', ' (2)' … 를 붙여 충돌을 피한다."""
    if not dest.exists():
        return dest
    stem, suffix, parent = dest.stem, dest.suffix, dest.parent
    counter = 1
    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def move(src: Path, dest_dir: Path, dry_run: bool) -> None:
    """src 파일을 dest_dir 안으로 이동. dry_run이면 출력만."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = unique_destination(dest_dir / src.name)
    rel = dest.relative_to(dest_dir.parent if dest_dir.parent.exists() else dest_dir)
    print(f"  {src.name}  →  {dest_dir.name}/{dest.name}")
    if not dry_run:
        shutil.move(str(src), str(dest))


def organize_by_extension(folder: Path, dry_run: bool) -> int:
    print(f"[확장자별 분류] {folder}")
    count = 0
    for f in iter_files(folder):
        move(f, folder / category_for(f.suffix), dry_run)
        count += 1
    return count


def organize_by_date(folder: Path, dry_run: bool) -> int:
    print(f"[날짜별 분류] {folder}")
    count = 0
    for f in iter_files(folder):
        mtime = datetime.fromtimestamp(f.stat().st_mtime)
        dest = folder / f"{mtime:%Y}" / f"{mtime:%Y-%m}"
        move(f, dest, dry_run)
        count += 1
    return count


def rename_sequential(folder: Path, prefix: str, digits: int, dry_run: bool) -> int:
    print(f"[일괄 리네임] {folder}  (접두어='{prefix}', 자릿수={digits})")
    files = sorted(iter_files(folder), key=lambda p: p.name.lower())
    for i, f in enumerate(files, start=1):
        new_name = f"{prefix}{str(i).zfill(digits)}{f.suffix.lower()}"
        dest = unique_destination(f.with_name(new_name))
        print(f"  {f.name}  →  {dest.name}")
        if not dry_run:
            f.rename(dest)
    return len(files)


def dedupe(folder: Path, dry_run: bool) -> int:
    print(f"[중복 격리] {folder}")
    seen: dict[str, Path] = {}
    dups: list[Path] = []
    for f in iter_files(folder):
        h = file_hash(f)
        if h in seen:
            dups.append(f)
            print(f"  중복 발견: {f.name}  (원본: {seen[h].name})")
        else:
            seen[h] = f
    for f in dups:
        move(f, folder / "_duplicates", dry_run)
    print(f"  → 고유 {len(seen)}개, 중복 {len(dups)}개")
    return len(dups)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="어수선한 폴더를 규칙 기반으로 자동 정리합니다.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("folder", type=Path, help="정리할 폴더 경로")
    p.add_argument("--by-ext", action="store_true", help="확장자별 폴더로 분류")
    p.add_argument("--by-date", action="store_true", help="수정일 기준 연/월 폴더로 분류")
    p.add_argument("--rename", action="store_true", help="접두어+연번으로 일괄 리네임")
    p.add_argument("--dedupe", action="store_true", help="내용이 같은 중복 파일 격리")
    p.add_argument("--prefix", default="file_", help="--rename 시 접두어 (기본 file_)")
    p.add_argument("--digits", type=int, default=3, help="--rename 시 연번 자릿수 (기본 3)")
    p.add_argument("--dry-run", action="store_true", help="실제 변경 없이 미리보기만")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    folder: Path = args.folder
    if not folder.is_dir():
        print(f"오류: 폴더를 찾을 수 없습니다 → {folder}")
        return 1

    if not any([args.by_ext, args.by_date, args.rename, args.dedupe]):
        print("작업을 하나 이상 지정하세요: --by-ext / --by-date / --rename / --dedupe")
        return 2

    if args.dry_run:
        print("=== DRY-RUN 모드: 실제로는 아무 것도 옮기지 않습니다 ===\n")

    total = 0
    if args.dedupe:
        total += dedupe(folder, args.dry_run)
    if args.by_ext:
        total += organize_by_extension(folder, args.dry_run)
    if args.by_date:
        total += organize_by_date(folder, args.dry_run)
    if args.rename:
        total += rename_sequential(folder, args.prefix, args.digits, args.dry_run)

    print(f"\n완료: 총 {total}개 항목 처리"
          + (" (미리보기였습니다)" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
