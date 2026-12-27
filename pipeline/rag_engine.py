#!/usr/bin/env python3
"""Five-collection lightweight Hybrid RAG engine (CPU Dense + BM25/Exact via RRF).

Collections (physically isolated index files under rag_store/):
  - kb_pe_fundamentals : curated power electronics theory, formulas, WBG, magnetics, control, DVR/Fab PQ
  - kb_pe_datasheets   : large vendor PDF datasheets & handbooks (isolated so they never dilute formula cards)
  - kb_pe_frontier     : arXiv power electronics & power quality frontier abstracts
  - kb_pe_sim_code     : curated PLECS/LTspice/Python/C2000 cards + arXiv sim/MCU papers
  - kb_nas_ops         : UGOS Pro runbooks + desensitized NAS_CHANGELOG.md

Uses BAAI/bge-small-zh-v1.5 on CPU (0 GPU VRAM conflict with Ollama!).
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np

COLLECTION_SOURCES: dict[str, list[str]] = {
    "kb_pe_fundamentals": ["kb_pe_fundamentals.jsonl", "kb_pe_fundamentals_inbox.jsonl"],
    "kb_pe_datasheets": ["kb_pe_datasheets.jsonl", "kb_pe_datasheets_inbox.jsonl"],
    "kb_pe_frontier": ["kb_pe_frontier_cards.jsonl", "kb_pe_frontier.jsonl", "kb_pe_frontier_inbox.jsonl"],
    "kb_pe_sim_code": ["kb_pe_sim_code.jsonl", "kb_pe_sim_code_papers.jsonl", "kb_pe_sim_code_inbox.jsonl"],
    "kb_nas_ops": ["kb_nas_ops.jsonl", "kb_nas_ops_inbox.jsonl"],
}

DOMAIN_TO_COLLECTION: dict[str, str] = {
    "pe_fundamentals": "kb_pe_fundamentals",
    "pe_datasheets": "kb_pe_datasheets",
    "pe_frontier": "kb_pe_frontier",
    "pe_sim_code": "kb_pe_sim_code",
    "nas_ops": "kb_nas_ops",
}

TOKEN_RE = re.compile(r"[a-zA-Z0-9_:/.-]{2,}|[\u4e00-\u9fff]{1,2}")

# Lightweight CN->EN power-electronics query expansion for cross-lingual BM25 lookup on vendor datasheets
PE_CN_EN_EXPANSION: dict[str, str] = {
    "关断时间": "turn-off time tq",
    "维持电流": "holding current ih haltestrom",
    "擎住电流": "latching current il einraststrom",
    "掣住电流": "latching current il einraststrom",
    "电压上升率": "dv/dt blocking off-state voltage critical rate",
    "临界电压上升率": "dv/dt maximum critical rate",
    "反偏": "commutation voltage reverse recovery antiparallel",
    "反向恢复": "reverse recovery trr qr irm",
    "反并联": "antiparallel free wheeling commutation voltage",
    "相控": "phase control thyristor",
    "快速逆变": "fast turn-off inverter",
    "晶闸管": "thyristor scr",
    "浪涌电流": "surge current itsm i2t",
    "通态": "on-state vt",
    "栅极": "gate trigger ig vg",
    "热阻": "thermal resistance rth",
    "旁路": "bypass static switch",
}


def expand_query_bilingual(query: str) -> str:
    extra = [en for cn, en in PE_CN_EN_EXPANSION.items() if cn in query]
    return f"{query} {' '.join(extra)}" if extra else query


def tokenize(text: str) -> list[str]:
    low = text.lower()
    raw = TOKEN_RE.findall(low)
    tokens: list[str] = []
    for tok in raw:
        tokens.append(tok)
        # Also emit individual CJK chars from bigrams for higher Chinese recall
        if len(tok) == 2 and "\u4e00" <= tok[0] <= "\u9fff" and "\u4e00" <= tok[1] <= "\u9fff":
            tokens.append(tok[0])
            tokens.append(tok[1])
    return tokens


def chunk_doc(doc: dict, max_chars: int = 900, overlap: int = 120) -> list[dict]:
    text = doc.get("text", "").strip()
    if len(text) <= max_chars:
        return [{**doc, "chunk_id": f"{doc['id']}#0", "text": text}]
    chunks: list[dict] = []
    start = 0
    idx = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        piece = text[start:end].strip()
        if piece:
            chunks.append({**doc, "chunk_id": f"{doc['id']}#{idx}", "text": piece})
            idx += 1
        if end >= len(text):
            break
        start = max(start + 1, end - overlap)
    return chunks


class CPUEmbedder:
    def __init__(self, model_dir: str):
        import torch
        from transformers import AutoModel, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModel.from_pretrained(model_dir)
        self.model.eval()

    def encode(self, texts: list[str], batch_size: int = 16, is_query: bool = False) -> np.ndarray:
        if is_query:
            texts = ["为这个句子生成表示以用于检索相关文章：" + t for t in texts]
        vecs = []
        with self.torch.no_grad():
            for i in range(0, len(texts), batch_size):
                batch = texts[i : i + batch_size]
                enc = self.tokenizer(
                    batch,
                    padding=True,
                    truncation=True,
                    max_length=512,
                    return_tensors="pt",
                )
                out = self.model(**enc)
                # BGE uses CLS token pooling + L2 normalization
                emb = out.last_hidden_state[:, 0]
                emb = self.torch.nn.functional.normalize(emb, p=2, dim=1)
                vecs.append(emb.cpu().numpy().astype(np.float32))
        return np.vstack(vecs) if vecs else np.zeros((0, 512), dtype=np.float32)


def build_indexes(data_dir: Path, store_dir: Path, model_dir: str) -> None:
    cleaned_dir = data_dir / "cleaned"
    store_dir.mkdir(parents=True, exist_ok=True)
    embedder = CPUEmbedder(model_dir)

    for col, files in COLLECTION_SOURCES.items():
        chunks: list[dict] = []
        for fn in files:
            fp = cleaned_dir / fn
            if not fp.exists():
                continue
            for line in fp.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                doc = json.loads(line)
                chunks.extend(chunk_doc(doc))
        texts = [f"{c.get('title', '')}\n{c['text']}" for c in chunks]
        embs = embedder.encode(texts, batch_size=16, is_query=False)
        np.save(store_dir / f"{col}.npy", embs)
        (store_dir / f"{col}.json").write_text(
            json.dumps(chunks, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"[INDEXED] {col}: {len(chunks)} chunks, shape={embs.shape}")


class HybridRetriever:
    def __init__(self, store_dir: Path, model_dir: str):
        self.store_dir = store_dir
        self.embedder = CPUEmbedder(model_dir)
        self.cols: dict[str, dict] = {}
        for col in COLLECTION_SOURCES:
            npy = store_dir / f"{col}.npy"
            js = store_dir / f"{col}.json"
            if not npy.exists() or not js.exists():
                continue
            embs = np.load(npy)
            docs = json.loads(js.read_text(encoding="utf-8"))
            tokenized = [tokenize(f"{d.get('title','')} {d.get('text','')}") for d in docs]
            tfs = [Counter(tks) for tks in tokenized]
            dls = [len(tks) for tks in tokenized]
            df = Counter()
            for tf in tfs:
                for t in tf:
                    df[t] += 1
            avgdl = sum(dls) / max(len(dls), 1)
            self.cols[col] = {
                "embs": embs,
                "docs": docs,
                "tfs": tfs,
                "dls": dls,
                "df": df,
                "avgdl": avgdl,
                "N": len(docs),
            }

    def _bm25_scores(self, col_data: dict, query: str, k1: float = 1.5, b: float = 0.75) -> np.ndarray:
        q_tokens = tokenize(expand_query_bilingual(query))
        N = col_data["N"]
        avgdl = col_data["avgdl"]
        df = col_data["df"]
        tfs = col_data["tfs"]
        dls = col_data["dls"]
        scores = np.zeros(N, dtype=np.float32)
        for i in range(N):
            tf = tfs[i]
            dl = dls[i]
            s = 0.0
            for qt in q_tokens:
                f = tf.get(qt, 0)
                if f == 0:
                    continue
                n_q = df[qt]
                idf = math.log(1.0 + (N - n_q + 0.5) / (n_q + 0.5))
                s += idf * (f * (k1 + 1.0)) / (f + k1 * (1.0 - b + b * dl / max(avgdl, 1.0)))
            scores[i] = s
        return scores

    def search(self, collection: str, query: str, top_k: int = 3) -> list[dict]:
        col_data = self.cols[collection]
        q_emb = self.embedder.encode([query], is_query=True)[0]
        dense_scores = col_data["embs"] @ q_emb
        bm25_scores = self._bm25_scores(col_data, query)

        # Reciprocal Rank Fusion (RRF) — robust across Chinese/English acronyms & formulas
        dense_order = np.argsort(-dense_scores)
        bm25_order = np.argsort(-bm25_scores)
        rrf_k = 60.0
        rrf: dict[int, float] = {}
        for rank, idx in enumerate(dense_order):
            rrf[int(idx)] = rrf.get(int(idx), 0.0) + 1.0 / (rrf_k + rank + 1)
        for rank, idx in enumerate(bm25_order):
            if bm25_scores[idx] > 0:
                rrf[int(idx)] = rrf.get(int(idx), 0.0) + 1.0 / (rrf_k + rank + 1)

        ranked = sorted(rrf.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
        results = []
        for idx, score in ranked:
            doc = col_data["docs"][idx]
            results.append(
                {
                    "chunk_id": doc["chunk_id"],
                    "title": doc.get("title", ""),
                    "url": doc.get("url", ""),
                    "text": doc["text"],
                    "rrf_score": round(score, 5),
                    "dense_score": round(float(dense_scores[idx]), 4),
                    "bm25_score": round(float(bm25_scores[idx]), 4),
                }
            )
        return results


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_b = sub.add_parser("build")
    p_b.add_argument("--data-dir", required=True)
    p_b.add_argument("--store-dir", required=True)
    p_b.add_argument("--model-dir", required=True)

    p_q = sub.add_parser("query")
    p_q.add_argument("--store-dir", required=True)
    p_q.add_argument("--model-dir", required=True)
    p_q.add_argument("--collection", required=True)
    p_q.add_argument("--q", required=True)
    p_q.add_argument("--top-k", type=int, default=3)

    args = parser.parse_args()
    if args.cmd == "build":
        build_indexes(Path(args.data_dir), Path(args.store_dir), args.model_dir)
    elif args.cmd == "query":
        r = HybridRetriever(Path(args.store_dir), args.model_dir)
        hits = r.search(args.collection, args.q, top_k=args.top_k)
        for i, h in enumerate(hits, 1):
            print(f"{i}. [{h['chunk_id']}] rrf={h['rrf_score']} dense={h['dense_score']} bm25={h['bm25_score']} | {h['title']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
