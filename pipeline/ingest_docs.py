#!/usr/bin/env python3
"""Ingest user-dropped PDF/Markdown/TXT files from inbox/ into cleaned RAG JSONL & SFT drafts.

Expected folder layout under <data_dir>/inbox/:
  pe_fundamentals/  -> cleaned/kb_pe_fundamentals_inbox.jsonl  (concise textbook notes, app summary cards)
  pe_datasheets/    -> cleaned/kb_pe_datasheets_inbox.jsonl    (large vendor PDF datasheets & handbooks)
  pe_frontier/      -> cleaned/kb_pe_frontier_inbox.jsonl      (new paper PDFs, frontier notes)
  pe_sim_code/      -> cleaned/kb_pe_sim_code_inbox.jsonl      (PLECS/LTspice/C2000/Python docs)
  nas_ops/          -> cleaned/kb_nas_ops_inbox.jsonl          (UGOS Pro personal runbooks)
  zhihu_style/      -> datasets/zhihu_style_inbox.jsonl        (own past Zhihu answers, pending review)

Optional PDF dependency: `pypdf` (install via `uv pip install pypdf` if dropping PDFs).
Includes SHA256 deduplication and secret/private-IP scanning before writing.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from pathlib import Path

RAG_FOLDERS = {
    "pe_fundamentals": "kb_pe_fundamentals",
    "pe_datasheets": "kb_pe_datasheets",
    "pe_frontier": "kb_pe_frontier",
    "pe_sim_code": "kb_pe_sim_code",
    "nas_ops": "kb_nas_ops",
}

SECRET_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(r"\b192\.168\.\d+\.\d+\b"),
    re.compile(r"\b100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+\b"),
]


def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS inbox_files (
            content_hash TEXT PRIMARY KEY,
            folder TEXT,
            filename TEXT,
            char_count INTEGER
        )
        """
    )
    conn.commit()
    return conn


def read_doc_text(fp: Path) -> str:
    ext = fp.suffix.lower()
    if ext in (".md", ".txt", ".c", ".h", ".py", ".m"):
        return fp.read_text(encoding="utf-8", errors="replace")
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError(
                f"PDF support requires pypdf (skipping {fp.name}): install with `uv pip install pypdf`"
            ) from exc
        reader = PdfReader(str(fp))
        pages = [p.extract_text() or "" for p in reader.pages]
        return "\n\n".join(pages)
    return ""


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def has_secret(text: str) -> str | None:
    for pat in SECRET_PATTERNS:
        if pat.search(text):
            return pat.pattern
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    inbox_dir = data_dir / "inbox"
    cleaned_dir = data_dir / "cleaned"
    ds_dir = data_dir / "datasets"
    cleaned_dir.mkdir(parents=True, exist_ok=True)
    ds_dir.mkdir(parents=True, exist_ok=True)

    conn = init_db(data_dir / "state" / "inbox.sqlite")
    total_added = 0
    total_dup = 0
    total_blocked = 0

    for folder, collection in RAG_FOLDERS.items():
        sub = inbox_dir / folder
        sub.mkdir(parents=True, exist_ok=True)
        out_path = cleaned_dir / f"{collection}_inbox.jsonl"
        rows: list[dict] = []
        if out_path.exists():
            rows = [json.loads(ln) for ln in out_path.read_text(encoding="utf-8").splitlines() if ln.strip()]

        for fp in sorted(sub.iterdir()):
            if not fp.is_file() or fp.name.startswith(".") or fp.name.upper() == "README.MD":
                continue
            try:
                raw = read_doc_text(fp)
            except RuntimeError as exc:
                print(f"[WARN] {exc}")
                continue
            text = clean_text(raw)
            if len(text) < 40:
                continue
            if (hit := has_secret(text)) is not None:
                print(f"[BLOCKED] secret/IP pattern ({hit}) in {folder}/{fp.name}")
                total_blocked += 1
                continue
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]
            if conn.execute("SELECT 1 FROM inbox_files WHERE content_hash=?", (digest,)).fetchone():
                total_dup += 1
                continue
            doc_id = f"inbox:{folder}:{digest[:10]}"
            rows.append(
                {
                    "id": doc_id,
                    "collection": collection,
                    "source_type": "user_inbox",
                    "topic": folder,
                    "title": fp.stem,
                    "url": f"inbox://{folder}/{fp.name}",
                    "text": text,
                }
            )
            conn.execute(
                "INSERT INTO inbox_files (content_hash, folder, filename, char_count) VALUES (?, ?, ?, ?)",
                (digest, folder, fp.name, len(text)),
            )
            total_added += 1
            print(f"[INGESTED] {folder}/{fp.name} -> {doc_id} ({len(text)} chars)")

        if rows:
            out_path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")

    # Zhihu style drafts go to a separate review queue (never auto-trained without human approval)
    zhihu_dir = inbox_dir / "zhihu_style"
    zhihu_dir.mkdir(parents=True, exist_ok=True)
    zhihu_out = ds_dir / "zhihu_style_inbox.jsonl"
    zrows: list[dict] = []
    if zhihu_out.exists():
        zrows = [json.loads(ln) for ln in zhihu_out.read_text(encoding="utf-8").splitlines() if ln.strip()]
    for fp in sorted(zhihu_dir.iterdir()):
        if not fp.is_file() or fp.name.startswith(".") or fp.name.upper() == "README.MD":
            continue
        try:
            text = clean_text(read_doc_text(fp))
        except RuntimeError as exc:
            print(f"[WARN] {exc}")
            continue
        if len(text) < 80:
            continue
        if (hit := has_secret(text)) is not None:
            print(f"[BLOCKED] secret/IP pattern ({hit}) in zhihu_style/{fp.name}")
            total_blocked += 1
            continue
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]
        if conn.execute("SELECT 1 FROM inbox_files WHERE content_hash=?", (digest,)).fetchone():
            total_dup += 1
            continue
        zrows.append(
            {
                "id": f"zhihu_draft:{digest[:10]}",
                "title": fp.stem,
                "status": "pending_human_review",
                "text": text,
            }
        )
        conn.execute(
            "INSERT INTO inbox_files (content_hash, folder, filename, char_count) VALUES (?, ?, ?, ?)",
            (digest, "zhihu_style", fp.name, len(text)),
        )
        total_added += 1
        print(f"[STYLE DRAFT] zhihu_style/{fp.name} ({len(text)} chars, pending review)")
    if zrows:
        zhihu_out.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in zrows) + "\n", encoding="utf-8")

    conn.commit()
    conn.close()
    print(f"[DONE] added={total_added} dup={total_dup} blocked={total_blocked}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
