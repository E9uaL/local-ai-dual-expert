# Contributing

Thank you for your interest in **local-ai-dual-expert**.

## Privacy & Security Rules (Mandatory)

Before opening a pull request or submitting an issue, please verify that your changes do **not** include:

- Private/Tailscale IP addresses (`192.168.x.x`, `100.64.0.0/10`), IPv6 prefixes, MAC addresses, or hostnames
- Personal usernames, emails, SSH private keys (`id_*`), API tokens, passwords, or `.env.local` / `.nas_env` files
- Unsanitized `NAS_CHANGELOG.md`, raw VM UUIDs, internal service ports, or personal `inbox/` PDFs
- Uncropped screenshots exposing browser tabs, bookmarks, or private URLs

## Script & Line-Ending Conventions

- Keep `*.sh`, `*.py`, `*.md`, `*.json`, `*.jsonl`, and `*.html` on **LF** line endings (`.gitattributes` enforces this).
- Keep `*.ps1` scripts on **CRLF** line endings and **UTF-8 with BOM** when containing non-ASCII characters (required by Windows PowerShell 5.1 `-File`).
- Test Python changes with `python -m py_compile` and shell scripts with `bash -n`.
- Never commit generated weights (`*.gguf`, `*.safetensors`, `*.pt`), SQLite databases, or runtime caches (`rag_store/`, `runs/`, `drafts/`).
