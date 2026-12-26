#!/usr/bin/env python3
"""Lightweight, zero-dependency arXiv power electronics collector with SQLite deduplication.

Respects arXiv API usage guidelines (polite User-Agent, >=3.5s delay between requests).
Outputs raw records to raw/ and cleaned RAG-ready chunks to cleaned/.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ARXIV_API = "https://export.arxiv.org/api/query"
NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}

QUERIES: list[tuple[str, str, int]] = [
    (
        "pe_frontier_resonant",
        '(all:"LLC resonant" OR all:"CLLC" OR all:"dual active bridge") AND (all:converter OR all:"power electronics")',
        12,
    ),
    (
        "pe_frontier_wbg",
        '(all:"SiC MOSFET" OR all:"GaN HEMT" OR all:"totem-pole PFC") AND (all:switching OR all:converter)',
        12,
    ),
    (
        "pe_frontier_dc_sst",
        '(all:"solid state transformer" OR all:"48V" OR all:"800V DC") AND (all:"data center" OR all:"power electronics" OR all:converter)',
        10,
    ),
    (
        "pe_frontier_control_ai",
        '(all:"model predictive control" OR all:"physics-informed neural network" OR all:"digital twin") AND (all:"power converter" OR all:inverter OR all:"power electronics")',
        10,
    ),
    (
        "pe_sim_code",
        '(all:"PLECS" OR all:"Simulink" OR all:"LTspice" OR all:"C2000" OR all:"STM32" OR all:"HIL") AND (all:"power converter" OR all:"DC-DC" OR all:inverter)',
        10,
    ),
    (
        "pe_power_quality",
        '(all:"dynamic voltage restorer" OR all:"voltage sag" OR all:"active power filter" OR all:"STATCOM" OR all:"IEEE 519" OR all:"SEMI F47" OR all:"static bypass" OR all:"harmonic mitigation") AND (all:power OR all:grid OR all:converter OR all:semiconductor)',
        12,
    ),
]


def clean_ws(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()


def norm_arxiv_id(raw_id: str) -> str:
    # e.g. http://arxiv.org/abs/2512.01234v2 -> 2512.01234
    tail = raw_id.rstrip("/").split("/")[-1]
    return re.sub(r"v\d+$", "", tail)


def title_hash(title: str) -> str:
    norm = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "", title.lower())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:24]


def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS papers (
            arxiv_id TEXT PRIMARY KEY,
            title_hash TEXT UNIQUE,
            topic TEXT,
            title TEXT,
            published TEXT,
            updated TEXT,
            authors TEXT,
            categories TEXT,
            url TEXT,
            summary TEXT,
            collected_at TEXT
        )
        """
    )
    conn.commit()
    return conn


def fetch_feed(query: str, max_results: int) -> bytes:
    params = urllib.parse.urlencode(
        {
            "search_query": query,
            "start": 0,
            "max_results": max_results,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }
    )
    url = f"{ARXIV_API}?{params}"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "LocalAI-PowerElectronics-Collector/1.0 (personal-research; polite-rate-limit)"},
    )
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                return resp.read()
        except Exception as exc:
            last_err = exc
            time.sleep(2.5 * (2**attempt))
    raise RuntimeError(f"arXiv fetch failed for query={query!r}: {last_err}")


def parse_entries(xml_bytes: bytes, topic: str) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    items: list[dict] = []
    for entry in root.findall("atom:entry", NS):
        raw_id = clean_ws(entry.findtext("atom:id", "", NS))
        title = clean_ws(entry.findtext("atom:title", "", NS))
        summary = clean_ws(entry.findtext("atom:summary", "", NS))
        if not raw_id or not title or len(summary) < 80:
            continue
        aid = norm_arxiv_id(raw_id)
        authors = [
            clean_ws(a.findtext("atom:name", "", NS))
            for a in entry.findall("atom:author", NS)
            if a.findtext("atom:name", "", NS)
        ]
        cats = [c.attrib.get("term", "") for c in entry.findall("atom:category", NS) if c.attrib.get("term")]
        published = clean_ws(entry.findtext("atom:published", "", NS))[:10]
        updated = clean_ws(entry.findtext("atom:updated", "", NS))[:10]
        items.append(
            {
                "arxiv_id": aid,
                "title_hash": title_hash(title),
                "topic": topic,
                "title": title,
                "published": published,
                "updated": updated,
                "authors": authors[:8],
                "categories": cats[:6],
                "url": f"https://arxiv.org/abs/{aid}",
                "summary": summary,
                "collected_at": now,
            }
        )
    return items


def is_relevant_pe(item: dict) -> bool:
    """Require either a strong PE keyword in the title, or >=2 distinct strong hits overall.

    Prevents generic IoT/privacy 'digital twin' papers from polluting kb_pe_frontier.
    """
    title_l = item["title"].lower()
    blob = f"{item['title']} {item['summary']}".lower()
    strong_terms = (
        "converter", "inverter", "rectifier", "mosfet", "gan hemt", "sic mosfet",
        "sic ", "gan ", "llc resonant", "cllc", "dual-active-bridge", "dual active bridge",
        "buck", "boost", "flyback", "totem-pole", "pfc", "zvs", "zcs",
        "soft-switching", "soft switching", "power electronics", "solid-state transformer",
        "solid state transformer", "plecs", "ltspice", "simulink", "c2000", "stm32",
        "dc-dc", "ac-dc", "vrm", "switching loss", "gate driver", "microinverter",
        "dynamic voltage restorer", "voltage sag", "active power filter", "statcom",
        "static bypass", "bypass switch", "harmonic mitigation", "power quality",
        "ieee 519", "semi f47", "thyristor", "dvr ", " dvr", "ups ",
    )
    title_hit = any(k in title_l for k in strong_terms)
    distinct_hits = sum(1 for k in strong_terms if k in blob)
    return title_hit or distinct_hits >= 2


def prune_irrelevant(conn: sqlite3.Connection) -> int:
    cur = conn.execute("SELECT arxiv_id, title, summary FROM papers")
    to_drop = [
        aid for aid, title, summary in cur.fetchall()
        if not is_relevant_pe({"title": title, "summary": summary})
    ]
    for aid in to_drop:
        conn.execute("DELETE FROM papers WHERE arxiv_id = ?", (aid,))
    if to_drop:
        conn.commit()
    return len(to_drop)


def export_cleaned(conn: sqlite3.Connection, out_dir: Path) -> tuple[int, int]:
    out_dir.mkdir(parents=True, exist_ok=True)
    cur = conn.execute(
        "SELECT arxiv_id, topic, title, published, updated, authors, categories, url, summary "
        "FROM papers ORDER BY published DESC, arxiv_id DESC"
    )
    frontier_docs: list[dict] = []
    sim_docs: list[dict] = []
    for row in cur.fetchall():
        aid, topic, title, pub, upd, authors_j, cats_j, url, summary = row
        authors = json.loads(authors_j)
        cats = json.loads(cats_j)
        text = (
            f"Title: {title}\n"
            f"arXiv: {aid} | Published: {pub} | Topic: {topic} | Categories: {', '.join(cats)}\n"
            f"Authors: {', '.join(authors)}\n"
            f"Abstract: {summary}\n"
            f"Source: {url}"
        )
        doc = {
            "id": f"arxiv:{aid}",
            "collection": "kb_pe_sim_code" if topic == "pe_sim_code" else "kb_pe_frontier",
            "source_type": "arxiv_abstract",
            "topic": topic,
            "title": title,
            "published": pub,
            "url": url,
            "text": text,
        }
        if topic == "pe_sim_code":
            sim_docs.append(doc)
        else:
            frontier_docs.append(doc)

    (out_dir / "kb_pe_frontier.jsonl").write_text(
        "\n".join(json.dumps(d, ensure_ascii=False) for d in frontier_docs) + ("\n" if frontier_docs else ""),
        encoding="utf-8",
    )
    (out_dir / "kb_pe_sim_code_papers.jsonl").write_text(
        "\n".join(json.dumps(d, ensure_ascii=False) for d in sim_docs) + ("\n" if sim_docs else ""),
        encoding="utf-8",
    )
    return len(frontier_docs), len(sim_docs)


def main() -> int:
    parser = argparse.ArgumentParser(description="Collect recent power electronics papers from arXiv API.")
    parser.add_argument("--data-dir", required=True, help="Root local_ai_data directory.")
    parser.add_argument("--delay", type=float, default=3.5, help="Seconds to sleep between API requests.")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    raw_dir = data_dir / "raw"
    cleaned_dir = data_dir / "cleaned"
    db_path = data_dir / "state" / "collector.sqlite"
    raw_dir.mkdir(parents=True, exist_ok=True)

    conn = init_db(db_path)
    today = dt.date.today().strftime("%Y%m%d")
    raw_file = raw_dir / f"arxiv_pe_{today}.jsonl"

    inserted = 0
    skipped_dup = 0
    skipped_irrel = 0
    raw_records: list[dict] = []

    for idx, (topic, query, limit) in enumerate(QUERIES):
        if idx > 0:
            time.sleep(max(args.delay, 3.0))
        try:
            xml_bytes = fetch_feed(query, limit)
            entries = parse_entries(xml_bytes, topic)
        except Exception as exc:
            print(f"[WARN] topic={topic} failed: {exc}", file=sys.stderr)
            continue
        raw_records.extend(entries)
        topic_new = 0
        for item in entries:
            if not is_relevant_pe(item):
                skipped_irrel += 1
                continue
            try:
                conn.execute(
                    """
                    INSERT INTO papers (
                        arxiv_id, title_hash, topic, title, published, updated,
                        authors, categories, url, summary, collected_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["arxiv_id"],
                        item["title_hash"],
                        item["topic"],
                        item["title"],
                        item["published"],
                        item["updated"],
                        json.dumps(item["authors"], ensure_ascii=False),
                        json.dumps(item["categories"], ensure_ascii=False),
                        item["url"],
                        item["summary"],
                        item["collected_at"],
                    ),
                )
                inserted += 1
                topic_new += 1
            except sqlite3.IntegrityError:
                skipped_dup += 1
        conn.commit()
        print(f"[TOPIC] {topic}: fetched={len(entries)}, new={topic_new}")

    if raw_records:
        with raw_file.open("a", encoding="utf-8") as f:
            for rec in raw_records:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    pruned = prune_irrelevant(conn)
    n_frontier, n_sim = export_cleaned(conn, cleaned_dir)
    total_db = conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
    conn.close()
    print(
        f"[DONE] inserted={inserted} skipped_dup={skipped_dup} skipped_irrel={skipped_irrel} "
        f"pruned={pruned} total_db={total_db} frontier_jsonl={n_frontier} sim_papers_jsonl={n_sim}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
