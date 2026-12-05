#!/usr/bin/env python3
"""
server.py — Local HTTP server for the desktop-organiser dashboard.

Serves file metadata from ~/Desktop and ~/Downloads as JSON over HTTP.
Supports file deletion (with strict safety checks) and writes immutable
deletion logs to the logs/ directory inside the project folder.

Usage:
    python3 server.py

Then open http://localhost:8765 in your browser.
Or use ./start.sh which handles startup automatically.

Endpoints:
    GET  /        → serves index.html
    GET  /scan    → returns JSON array of file metadata objects
    POST /delete  → deletes specified files after safety validation;
                    returns per-file results and writes a log entry

Logging:
    Every deletion request (successful or not) is appended to a JSONL
    file in logs/ named by date: logs/deletions-YYYY-MM-DD.jsonl
    Log files are NEVER automatically deleted by this server.
"""

# --- Standard library imports (no pip install required) ---
import hashlib
import http.server
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path

# =============================================================================
# --- Configuration ---
# =============================================================================

# Port the server listens on. Change this if 8765 conflicts with another app.
PORT = 8765

# Folders to scan. Resolved dynamically using Path.home() so this works
# regardless of where the project folder is located on disk.
SCAN_FOLDERS = [
    Path.home() / "Desktop",
    Path.home() / "Downloads",
]

# Hidden file/folder prefix — entries starting with this character are skipped.
HIDDEN_PREFIX = "."

# Number of file paths to pass to mdls in a single subprocess call.
# Larger batches are faster but may hit OS argument-length limits.
# 200 is a safe default on macOS.
MDLS_BATCH_SIZE = 200

# Directory where deletion logs are written.
# Resolved relative to this script so it works wherever the project lives.
# This directory is created automatically on first deletion if it doesn't exist.
LOGS_DIR = Path(__file__).parent.resolve() / "logs"

# The deletion endpoint will ONLY delete files whose resolved absolute path
# starts with one of these roots. This prevents the dashboard from being used
# to delete arbitrary files elsewhere on the system.
# Mirrors SCAN_FOLDERS — keep these two in sync if you add more folders.
SAFE_DELETION_ROOTS = SCAN_FOLDERS

# =============================================================================
# --- File Scanning ---
# =============================================================================

# CATEGORY_MAP maps lowercase file extensions to human-readable category names.
# Files whose extension does not match any category are assigned "Other".
# To add a new category: add a new key with a set of extensions.
# To add extensions to an existing category: add to the relevant set.
CATEGORY_MAP = {
    # Raster and vector image formats
    "Images": {
        ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".tif",
        ".webp", ".heic", ".heif", ".svg", ".raw", ".cr2", ".nef",
        ".arw", ".dng", ".ico", ".icns",
    },
    # Video formats
    "Videos": {
        ".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".m4v",
        ".webm", ".3gp", ".ogv", ".ts", ".mts",
    },
    # Documents and office formats (includes plain text and markdown)
    "Documents": {
        ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
        ".txt", ".md", ".markdown", ".csv", ".rtf", ".odt", ".ods",
        ".odp", ".pages", ".numbers", ".key", ".epub", ".mobi",
    },
    # Compressed archives and disk images
    "Archives": {
        ".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".rar",
        ".7z", ".dmg", ".pkg", ".iso",
    },
    # macOS application bundles — listed before Archives so .app takes priority
    "Apps": {
        ".app",
    },
    # Source code and executable scripts
    "Scripts": {
        ".sh", ".bash", ".zsh", ".fish", ".py", ".js", ".ts",
        ".rb", ".pl", ".php", ".swift", ".go", ".rs", ".c",
        ".cpp", ".h", ".java", ".kt", ".r", ".lua",
    },
}

# Build a flat reverse-lookup dict: extension → category name.
# Definition order matters: earlier categories win for overlapping extensions.
_EXT_TO_CATEGORY: dict[str, str] = {}
for _cat, _exts in CATEGORY_MAP.items():
    for _ext in _exts:
        if _ext not in _EXT_TO_CATEGORY:  # first definition wins
            _EXT_TO_CATEGORY[_ext] = _cat


def get_category(extension: str) -> str:
    """Return the human-readable category for a given file extension.

    Args:
        extension: Lowercase file extension including the dot, e.g. '.pdf'.

    Returns:
        Category name string. Returns 'Other' for unrecognised extensions.
    """
    return _EXT_TO_CATEGORY.get(extension, "Other")


def batch_get_last_opened(paths: list[Path]) -> dict[str, str | None]:
    """Return last-opened dates for a list of files using batched mdls calls.

    Calls `mdls` with multiple paths at once to minimise subprocess overhead.
    This is significantly faster than calling mdls once per file.

    mdls output format for multiple files:
        kMDItemFSName       = "file1.pdf"
        kMDItemLastUsedDate = 2024-03-15 10:30:00 +0000

        kMDItemFSName       = "file2.jpg"
        kMDItemLastUsedDate = (null)

    Args:
        paths: List of file paths to query.

    Returns:
        Dict mapping absolute path string → ISO datetime string or None.
        If mdls is unavailable (non-macOS), returns {path: None} for all paths.
    """
    result: dict[str, str | None] = {str(p): None for p in paths}

    if not paths:
        return result

    # Process in batches to avoid exceeding OS argument length limits
    for i in range(0, len(paths), MDLS_BATCH_SIZE):
        batch = paths[i : i + MDLS_BATCH_SIZE]
        try:
            proc = subprocess.run(
                ["mdls", "-name", "kMDItemFSName", "-name", "kMDItemLastUsedDate"]
                + [str(p) for p in batch],
                capture_output=True,
                text=True,
                timeout=30,
            )
            _parse_mdls_batch(proc.stdout, batch, result)
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
            # mdls not available or timed out — leave all as None
            pass

    return result


def _parse_mdls_batch(output: str, batch: list[Path], result: dict) -> None:
    """Parse the stdout of a batched mdls call and update result in place.

    mdls outputs one block per file. Each block contains kMDItemFSName and
    kMDItemLastUsedDate lines. Blocks are separated by blank lines.

    We match each block to a path by index (mdls preserves input order).

    Args:
        output: Raw stdout string from mdls.
        batch: The paths that were passed to this mdls call (in order).
        result: Dict to update with {path_str: last_opened_iso_or_None}.
    """
    # Split output into per-file blocks (separated by blank lines)
    blocks = output.strip().split("\n\n") if output.strip() else []

    for idx, block in enumerate(blocks):
        if idx >= len(batch):
            break
        path_str = str(batch[idx])
        last_opened = None
        for line in block.splitlines():
            if "kMDItemLastUsedDate" in line and "(null)" not in line:
                # Line format: "kMDItemLastUsedDate = 2024-03-15 10:30:00 +0000"
                parts = line.split(" = ", 1)
                if len(parts) == 2:
                    date_str = parts[1].strip()
                    try:
                        dt = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S %z")
                        last_opened = dt.isoformat()
                    except ValueError:
                        last_opened = None
        result[path_str] = last_opened


def compute_md5(path: Path, chunk_size: int = 65536) -> str | None:
    """Compute the MD5 hash of a file, reading in chunks to handle large files.

    Args:
        path: Path to the file.
        chunk_size: Number of bytes to read per chunk (default 64 KB).

    Returns:
        Hex MD5 digest string, or None if the file could not be read
        (e.g. PermissionError, file vanished during scan).
    """
    hasher = hashlib.md5()
    try:
        with open(path, "rb") as f:
            while chunk := f.read(chunk_size):
                hasher.update(chunk)
        return hasher.hexdigest()
    except (PermissionError, OSError, IOError):
        # Unreadable file — skip hashing. None is never used as a duplicate key
        # so this file won't be falsely matched.
        return None


def format_iso(timestamp: float) -> str:
    """Convert a Unix timestamp (float) to an ISO 8601 datetime string.

    Args:
        timestamp: Unix timestamp (seconds since epoch).

    Returns:
        ISO 8601 string in local time without timezone suffix,
        e.g. '2024-03-15T10:30:00'.
    """
    return datetime.fromtimestamp(timestamp).replace(microsecond=0).isoformat()


def scan_folder(folder: Path, source_name: str) -> list[dict]:
    """Recursively scan a folder and return a list of file metadata dicts.

    Skips hidden files and directories (names starting with '.').
    Skips symbolic links to avoid double-counting or following loops.

    Args:
        folder: Path to the folder to scan.
        source_name: Human-readable label for this folder (e.g. 'Desktop').

    Returns:
        List of file metadata dicts with basic fields populated:
            name, path, size_bytes, extension, modified, created, source.
        last_opened, category, duplicate_hash, duplicate_name_size are
        added later by enrich_files().
    """
    files = []
    if not folder.exists():
        return files

    try:
        entries = list(folder.rglob("*"))
    except PermissionError:
        return files

    for entry in entries:
        # Skip hidden files and directories (e.g. .DS_Store, .git/)
        # Check each path component relative to the scan root
        relative_parts = entry.parts[len(folder.parts):]
        if any(part.startswith(HIDDEN_PREFIX) for part in relative_parts):
            continue

        # Only process regular files — skip dirs, symlinks, device files, etc.
        if not entry.is_file() or entry.is_symlink():
            continue

        try:
            stat = entry.stat()
        except (PermissionError, OSError):
            # File may be inaccessible or have disappeared — skip it
            continue

        extension = entry.suffix.lower()  # e.g. '.pdf', '' for no extension

        files.append({
            "name": entry.name,
            "path": str(entry),
            "size_bytes": stat.st_size,
            "extension": extension,
            "modified": format_iso(stat.st_mtime),
            # st_birthtime is macOS-specific (creation time).
            # Falls back to mtime on other platforms.
            "created": format_iso(getattr(stat, "st_birthtime", stat.st_mtime)),
            "source": source_name,
            # Populated by enrich_files():
            "last_opened": None,
            "category": None,
            "duplicate_hash": False,
            "duplicate_name_size": False,
        })

    return files


def enrich_files(files: list[dict]) -> list[dict]:
    """Add last_opened, category, and duplicate flags to each file dict.

    Modifies the dicts in place and returns the list.

    Duplicate detection strategy:
        duplicate_name_size — True if another file has the same filename AND size.
                              Fast: computed from metadata already in memory.
        duplicate_hash      — True if another file has the same MD5 content hash.
                              Only computed for files that share a (name, size) pair,
                              so we only read the content of likely duplicates rather
                              than hashing every file. This keeps scan time low.

    Args:
        files: List of file metadata dicts from scan_folder().

    Returns:
        The same list with all extra fields populated.
    """
    # --- Step 1: Assign category to every file ---
    for f in files:
        f["category"] = get_category(f["extension"])

    # --- Step 2: Batch-fetch last_opened dates via mdls ---
    # Passing all paths at once in batches is orders of magnitude faster than
    # one subprocess call per file.
    paths = [Path(f["path"]) for f in files]
    last_opened_map = batch_get_last_opened(paths)
    for f in files:
        f["last_opened"] = last_opened_map.get(f["path"])

    # --- Step 3: Name+size duplicate detection (fast, metadata only) ---
    # Two files with the same name and byte size are very likely the same content.
    name_size_groups: dict[tuple, list[dict]] = {}
    for f in files:
        key = (f["name"], f["size_bytes"])
        name_size_groups.setdefault(key, []).append(f)

    # Collect candidate files for content hashing (those sharing name+size)
    hash_candidates: list[dict] = []
    for key, group in name_size_groups.items():
        if len(group) >= 2:
            for f in group:
                f["duplicate_name_size"] = True
                hash_candidates.append(f)

    # --- Step 4: Exact duplicate detection via MD5 hash ---
    # Only hash files that are already name+size candidates — this avoids reading
    # the full content of every file and keeps scan time manageable.
    # Files with unreadable content get None hash and are excluded from matching.
    hash_groups: dict[str, list[dict]] = {}
    for f in hash_candidates:
        h = compute_md5(Path(f["path"]))
        if h is not None:
            hash_groups.setdefault(h, []).append(f)

    for h, group in hash_groups.items():
        if len(group) >= 2:
            for f in group:
                f["duplicate_hash"] = True

    return files


def build_scan_response() -> list[dict]:
    """Scan all configured folders and return enriched file metadata.

    This is the main entry point called on every /scan request.

    Returns:
        JSON-serialisable list of enriched file metadata dicts.
    """
    all_files = []
    for folder in SCAN_FOLDERS:
        # Use the folder's base name as the source label ('Desktop', 'Downloads')
        source_name = folder.name
        all_files.extend(scan_folder(folder, source_name))

    return enrich_files(all_files)


# =============================================================================
# --- File Deletion ---
# =============================================================================

def is_safe_to_delete(path: Path) -> tuple[bool, str]:
    """Check whether a file path is safe to delete.

    Safety rules (ALL must pass):
      1. Path must resolve to an actual file (not a directory or symlink).
      2. The resolved absolute path must fall inside one of the SAFE_DELETION_ROOTS.
         This prevents deleting files outside the scanned folders.
      3. Path must not reside inside the project's own logs/ directory.
         Log files are never to be deleted by this server.
      4. Path must not be inside the desktop-organiser project folder itself.
         This prevents accidental self-deletion of the app.

    Args:
        path: The Path object to validate.

    Returns:
        (True, "") if safe to delete.
        (False, reason_string) if not safe.
    """
    try:
        resolved = path.resolve()
    except OSError as e:
        return False, f"Cannot resolve path: {e}"

    # Rule 1: must be a regular file
    if not resolved.exists():
        return False, "File does not exist"
    if not resolved.is_file():
        return False, "Path is not a regular file"
    if resolved.is_symlink():
        return False, "Will not delete symbolic links"

    # Rule 2: must be inside one of the allowed scan roots
    in_allowed_root = any(
        str(resolved).startswith(str(root.resolve()) + os.sep)
        or resolved == root.resolve()
        for root in SAFE_DELETION_ROOTS
    )
    if not in_allowed_root:
        return False, f"File is outside allowed deletion roots ({', '.join(str(r) for r in SAFE_DELETION_ROOTS)})"

    # Rule 3: must not be inside the logs/ directory
    logs_resolved = LOGS_DIR.resolve()
    if str(resolved).startswith(str(logs_resolved) + os.sep):
        return False, "Log files cannot be deleted via this endpoint"

    # Rule 4: must not be inside the project folder
    project_resolved = Path(__file__).parent.resolve()
    if str(resolved).startswith(str(project_resolved) + os.sep):
        return False, "Files inside the desktop-organiser project folder cannot be deleted"

    return True, ""


def delete_files(paths: list[str]) -> list[dict]:
    """Delete a list of files after running safety checks on each one.

    Each file is checked independently. A failure on one file does not
    prevent the others from being processed.

    Args:
        paths: List of absolute path strings to delete.

    Returns:
        List of result dicts, one per input path:
        {
            "path":    str,
            "name":    str,
            "success": bool,
            "error":   str | None,  # None when success is True
            "size_bytes": int | None
        }
    """
    results = []

    for path_str in paths:
        path = Path(path_str)
        name = path.name
        size_bytes = None

        # Safety check first — never delete without passing all guards
        safe, reason = is_safe_to_delete(path)
        if not safe:
            results.append({
                "path": path_str,
                "name": name,
                "success": False,
                "error": reason,
                "size_bytes": None,
            })
            continue

        # Record size before deleting (for the log)
        try:
            size_bytes = path.stat().st_size
        except OSError:
            size_bytes = None

        # Attempt deletion
        try:
            path.unlink()
            results.append({
                "path": path_str,
                "name": name,
                "success": True,
                "error": None,
                "size_bytes": size_bytes,
            })
        except PermissionError as e:
            results.append({
                "path": path_str,
                "name": name,
                "success": False,
                "error": f"Permission denied: {e}",
                "size_bytes": size_bytes,
            })
        except OSError as e:
            results.append({
                "path": path_str,
                "name": name,
                "success": False,
                "error": str(e),
                "size_bytes": size_bytes,
            })

    return results


# =============================================================================
# --- Deletion Logging ---
# =============================================================================

def write_deletion_log(results: list[dict], requested_by: str = "dashboard") -> Path:
    """Append a deletion event record to the daily JSONL log file.

    Log files are stored in LOGS_DIR and named by date:
        logs/deletions-YYYY-MM-DD.jsonl

    Each line in the log is a self-contained JSON object (JSONL format)
    representing one deletion request with all its results. This makes
    logs easy to parse, grep, or import into a spreadsheet.

    Log files are NEVER deleted or rotated by this function or any other
    part of the server. They accumulate indefinitely as an audit trail.

    Args:
        results: The list of per-file result dicts from delete_files().
        requested_by: Label for who triggered the deletion (default: 'dashboard').

    Returns:
        The Path of the log file that was written to.

    Raises:
        OSError: If the log directory cannot be created or the file cannot
                 be written. The caller should handle this gracefully.
    """
    # Ensure the logs directory exists (created once, never deleted)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    # Daily log file — one file per calendar day, appended across multiple deletions
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = LOGS_DIR / f"deletions-{today}.jsonl"

    # Build the log record
    timestamp = datetime.now().isoformat(timespec="seconds")
    deleted = [r for r in results if r["success"]]
    failed  = [r for r in results if not r["success"]]

    record = {
        "timestamp":     timestamp,
        "requested_by":  requested_by,
        "requested":     len(results),
        "deleted":       len(deleted),
        "failed":        len(failed),
        "total_bytes_freed": sum(r["size_bytes"] or 0 for r in deleted),
        "files": [
            {
                "path":       r["path"],
                "name":       r["name"],
                "size_bytes": r["size_bytes"],
                "success":    r["success"],
                "error":      r["error"],
            }
            for r in results
        ],
    }

    # Append as a single JSON line (JSONL format)
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    return log_file


# =============================================================================
# --- HTTP Handler ---
# =============================================================================

# Resolve the directory containing this script so index.html can be served
# regardless of what the current working directory is when the server starts.
SCRIPT_DIR = Path(__file__).parent.resolve()


class DashboardHandler(http.server.BaseHTTPRequestHandler):
    """HTTP request handler for the desktop-organiser dashboard.

    Routes:
        GET  /         → serves index.html
        GET  /scan     → returns file metadata as JSON
        POST /delete   → deletes specified files (with safety checks) and logs results
        Other paths    → 404 Not Found
    """

    def do_GET(self) -> None:
        """Dispatch incoming GET requests to the appropriate handler."""
        if self.path in ("/", "/index.html"):
            self._serve_file(SCRIPT_DIR / "index.html", "text/html; charset=utf-8")
        elif self.path == "/scan":
            self._serve_scan()
        else:
            self._send_404()

    def do_POST(self) -> None:
        """Dispatch incoming POST requests to the appropriate handler."""
        if self.path == "/delete":
            self._handle_delete()
        else:
            self._send_404()

    def _handle_delete(self) -> None:
        """Handle POST /delete — validate, delete files, log results.

        Request body (JSON):
            { "paths": ["/absolute/path/to/file1", "/absolute/path/to/file2"] }

        Response body (JSON):
            {
                "deleted":  int,   // number of files successfully deleted
                "failed":   int,   // number of files that could not be deleted
                "log_file": str,   // path to the log file that was written
                "results": [
                    { "path": str, "name": str, "success": bool,
                      "error": str|null, "size_bytes": int|null }
                ]
            }

        Errors:
            400 if the request body is missing or malformed
            500 if deletion or logging raised an unexpected exception
        """
        # Read and parse the request body
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(content_length)
            body = json.loads(raw_body.decode("utf-8"))
        except (ValueError, json.JSONDecodeError) as e:
            err = json.dumps({"error": f"Invalid JSON body: {e}"}).encode("utf-8")
            self._send_response(400, "application/json", err)
            return

        paths = body.get("paths")
        if not isinstance(paths, list) or not paths:
            err = json.dumps({"error": "'paths' must be a non-empty list of strings"}).encode("utf-8")
            self._send_response(400, "application/json", err)
            return

        # Validate types — every element must be a string
        if not all(isinstance(p, str) for p in paths):
            err = json.dumps({"error": "Every element in 'paths' must be a string"}).encode("utf-8")
            self._send_response(400, "application/json", err)
            return

        try:
            # Delete the files (each validated individually)
            results = delete_files(paths)

            # Write an immutable log entry regardless of outcome
            log_file = write_deletion_log(results)

            deleted_count = sum(1 for r in results if r["success"])
            failed_count  = sum(1 for r in results if not r["success"])

            response = {
                "deleted":  deleted_count,
                "failed":   failed_count,
                "log_file": str(log_file),
                "results":  results,
            }
            body_out = json.dumps(response, ensure_ascii=False).encode("utf-8")
            self._send_response(200, "application/json", body_out)

        except Exception as e:
            err = json.dumps({"error": f"Deletion failed unexpectedly: {e}"}).encode("utf-8")
            self._send_response(500, "application/json", err)

    def _serve_scan(self) -> None:
        """Run a fresh scan and return all file metadata as JSON."""
        try:
            data = build_scan_response()
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self._send_response(200, "application/json", body)
        except Exception as e:
            # Return a structured JSON error rather than an HTML traceback
            error_body = json.dumps({"error": str(e)}).encode("utf-8")
            self._send_response(500, "application/json", error_body)

    def _serve_file(self, path: Path, content_type: str) -> None:
        """Read a file from disk and send it as an HTTP response.

        Args:
            path: File to serve.
            content_type: MIME type string for the Content-Type header.
        """
        if not path.exists():
            self._send_404()
            return
        try:
            body = path.read_bytes()
            self._send_response(200, content_type, body)
        except OSError:
            self._send_404()

    def _send_response(self, status: int, content_type: str, body: bytes) -> None:
        """Send an HTTP response with appropriate headers.

        Includes CORS headers so that JavaScript fetch() calls work
        even when the page is served from the same localhost origin.

        Args:
            status: HTTP status code.
            content_type: MIME type string.
            body: Raw response body bytes.
        """
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache, no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_404(self) -> None:
        """Send a 404 Not Found JSON response."""
        body = b'{"error": "Not found"}'
        self._send_response(404, "application/json", body)

    def log_message(self, format: str, *args) -> None:
        """Override default handler logging for cleaner terminal output."""
        print(f"  {self.address_string()} → {format % args}")


# =============================================================================
# --- Server Startup ---
# =============================================================================

def main() -> None:
    """Start the HTTP server and block until Ctrl+C is pressed."""
    server_address = ("", PORT)
    httpd = http.server.HTTPServer(server_address, DashboardHandler)

    print()
    print("╔════════════════════════════════════════════╗")
    print("║       desktop-organiser — server           ║")
    print("╠════════════════════════════════════════════╣")
    print(f"║  Listening on  http://localhost:{PORT}       ║")
    print("║  Scanning:                                 ║")
    for folder in SCAN_FOLDERS:
        label = f"  ~/{ folder.relative_to(Path.home()) }"
        print(f"║  {label:<42} ║")
    print("╠════════════════════════════════════════════╣")
    print("║  Press Ctrl+C to stop                      ║")
    print("╚════════════════════════════════════════════╝")
    print()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  Server stopped.")


if __name__ == "__main__":
    main()
