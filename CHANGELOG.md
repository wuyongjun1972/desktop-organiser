# Changelog

All notable changes to this project will be documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).
Versioning follows [Semantic Versioning](https://semver.org/).

---

## [Unreleased]

---

## [1.2.0] - 2026-10-23

### Added

**File deletion with confirmation**
- `POST /delete` endpoint that accepts `{"paths": [...]}` and deletes files after safety validation
- Strict safety guards prevent deletion of:
  - Files outside configured scan roots (Desktop/Downloads)
  - Log files in the `logs/` directory
  - Any file inside the project folder itself
  - Symbolic links
  - Non-existent paths
- Per-file result reporting: successful deletions, failures with error messages, file sizes
- Immutable deletion logs written to `logs/deletions-YYYY-MM-DD.jsonl` (never auto-deleted)

**Frontend confirmation modal**
- Full-screen overlay with clear warning banner: "This action is irreversible"
- Detailed file list showing filenames, sizes, and paths (truncated for display)
- Total size and file count displayed before proceeding
- Confirmed by typing confirmation or clicking button (explicit UI action)
- Results modal after deletion: success count, failure count, bytes freed, detailed per-file list

**Delete Files button**
- Added to Decisions tab actions bar
- Only visible when at least one file is tagged for deletion
- Gathers all files tagged "🗑 Delete", shows confirmation modal, executes deletion

---

## [1.1.0] - 2026-10-23

### Added

**Multi-select bulk tagging (All Files tab)**
- Checkbox column on every file row for individual selection
- Select-all header checkbox (supports checked / unchecked / indeterminate states)
- Bulk action toolbar slides in above the table whenever ≥1 row is checked, showing selection count
- Bulk tag dropdown: apply ✅ Keep, 🗑 Delete, 📦 Move, or ✕ Remove tag to all selected files at once
- "Deselect all" button clears the entire selection without re-scanning
- Selected rows highlighted in accent colour for clear visual feedback
- Selection is preserved across filter/sort changes; cleared on Refresh Scan

**Scroll navigation**
- Floating button cluster fixed in the bottom-right corner:
  - ▲ Scroll to top (fades in after scrolling 300px down)
  - ↑ Page Up — scroll up ~85% of viewport height
  - ↓ Page Down — scroll down ~85% of viewport height
  - ▼ Scroll to bottom
- Keyboard shortcuts: `PageUp`, `PageDown`, `Home`, `End` — active when focus is not in a form field

---

## [1.0.0] - 2026-10-23

### Added

**Backend (`server.py`)**
- Local Python HTTP server on port 8765 — stdlib only, no pip install required
- `GET /` serves `index.html`
- `GET /scan` returns a JSON array of file metadata for all files in `~/Desktop` and `~/Downloads`
- Recursive scan skipping hidden files and directories (`.` prefix)
- Rich metadata per file: name, path, size_bytes, extension, modified, created, last_opened, source, category, duplicate_hash, duplicate_name_size
- Batched `mdls` calls (200 files/batch) for efficient macOS last-opened date retrieval — scan time ~13s for 12,000+ files
- Category assignment via `CATEGORY_MAP`: Images, Videos, Documents, Archives, Apps, Scripts, Other
- Duplicate detection: exact (MD5 hash, only computed for name+size candidates) and soft (same name + size)
- CORS headers on all responses
- Fully read-only: never writes, moves, deletes, or modifies any file

**Launcher (`start.sh`)**
- One-command startup: Python check, port-in-use check, server start, browser open
- Graceful Ctrl+C handling
- Helpful error messages for common failure modes

**Dashboard (`index.html`)**
- Single-page app, no external dependencies, works fully offline
- Automatic dark/light mode following macOS `prefers-color-scheme`
- Manual theme override (light/dark/system) with toggle button and localStorage persistence
- Summary stats bar: Total Files, Total Size, Duplicates, Unreviewed
- Refresh Scan button: re-fetches metadata without losing localStorage tags

- **By Category tab**: file count + total size per category, expandable file lists, emoji icons, per-row tag dropdown
- **All Files tab**: sortable columns (name, size, dates, source, category), filter by source/category/flag, filename search
- **Visual flags**: Large (>100 MB), Old (not opened in >1 year), Duplicate badges with color coding and a legend
- **Decisions tab**: tagged files grouped by Keep / Delete / Move, counts per group, read-only notice
- **CSV export**: exports all tagged files with Name, Path, Size, Category, Source, Flags, Tag, Dates

**Tagging**
- Keep / Delete / Move tag dropdown per file row in all tabs
- Tags persisted in `localStorage` keyed by absolute file path
- Tags survive page refresh, server restart, and Refresh Scan
- Tags for files no longer in scan results shown with ⚠ Not found in Decisions tab

**Version Control**
- Git repository initialised with `main` branch
- `setup-github.sh` for connecting a GitHub remote when ready
- `.gitignore` excluding macOS system files, Python bytecode, editor files

**Documentation**
- `README.md`: architecture, prerequisites, how to run, how to extend, troubleshooting table
- `USERGUIDE.md`: full tab walkthroughs, flag explanations, tagging guide, CSV export guide, FAQ
- `CHANGELOG.md` (this file)
- Inline docstrings on every Python function
- JSDoc-style comments on every JavaScript function
- CSS section comments explaining theming approach and colour choices

---

## [0.1.0] - 2026-10-23

### Added
- Project scaffold: `desktop-organiser/` folder created on Desktop
- Git initialised with `main` branch
- `.gitignore` excluding macOS system files, Python bytecode, and env files
- `README.md`, `USERGUIDE.md`, `CHANGELOG.md` with initial content
- `setup-github.sh` with step-by-step GitHub remote setup instructions
- Placeholder files for `server.py`, `index.html`, `start.sh`
