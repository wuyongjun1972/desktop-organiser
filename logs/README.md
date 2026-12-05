# Deletion Logs

This folder contains deletion audit logs created by the desktop-organiser dashboard.

## Format

One file per calendar day:

```
deletions-YYYY-MM-DD.jsonl
```

Each line is a self-contained JSON object (JSONL format) representing one deletion
request. Example:

```json
{
  "timestamp": "2026-10-23T09:30:00",
  "requested_by": "dashboard",
  "requested": 3,
  "deleted": 3,
  "failed": 0,
  "total_bytes_freed": 4194304,
  "files": [
    { "path": "/Users/you/Downloads/old-file.zip", "name": "old-file.zip", "size_bytes": 2097152, "success": true, "error": null },
    { "path": "/Users/you/Desktop/draft.pdf",      "name": "draft.pdf",    "size_bytes": 1048576, "success": true, "error": null },
    { "path": "/Users/you/Downloads/broken.dmg",   "name": "broken.dmg",   "size_bytes": 1048576, "success": true, "error": null }
  ]
}
```

## Important

- **Log files are never automatically deleted** by the server or the dashboard.
- They accumulate indefinitely as a permanent audit trail.
- You can delete log files manually from this folder at any time — they are purely for your reference.
- Do not move this folder outside the `desktop-organiser` project folder while the server is running.
