#!/usr/bin/env python3
"""
daily-tidy — end-of-day file sorter.

Sweeps loose files out of Desktop/Downloads into an organised, cloud-synced
folder tree. Project keywords route files to their project folder; everything
else routes by file type; anything unrecognised lands in _Inbox for manual
triage. Nothing is ever deleted or overwritten.

Usage:
    python3 tidy.py --dry-run    # show what would move, touch nothing
    python3 tidy.py              # actually move files

Edit config.json (next to this script) to change sources, destination,
project keywords or type routing.
"""

import argparse
import json
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_config():
    with open(HERE / "config.json", encoding="utf-8") as f:
        return json.load(f)


def detect_cloud_root(cfg):
    """Return the destination root, creating it if needed.

    If config's destination_root is set, use it verbatim. Otherwise try the
    usual cloud-sync folders (iCloud Drive, Google Drive) and fall back to a
    local folder — with a loud warning, since local-only defeats the purpose.
    """
    configured = cfg.get("destination_root", "").strip()
    if configured:
        root = Path(configured).expanduser()
        root.mkdir(parents=True, exist_ok=True)
        return root, None

    home = Path.home()
    candidates = [
        home / "Library" / "Mobile Documents" / "com~apple~CloudDocs",  # iCloud (Mac)
    ]
    # Google Drive for desktop (Mac): ~/Library/CloudStorage/GoogleDrive-<email>/My Drive
    cloud_storage = home / "Library" / "CloudStorage"
    if cloud_storage.is_dir():
        for entry in sorted(cloud_storage.iterdir()):
            if entry.name.startswith("GoogleDrive-"):
                candidates.append(entry / "My Drive")
    # Google Drive / OneDrive (Windows)
    candidates += [
        Path("G:/My Drive"),
        home / "Google Drive",
        home / "OneDrive",
    ]

    for base in candidates:
        if base.is_dir():
            root = base / cfg.get("folder_name", "Sorted")
            root.mkdir(parents=True, exist_ok=True)
            return root, None

    root = home / cfg.get("folder_name", "Sorted")
    root.mkdir(parents=True, exist_ok=True)
    warning = (
        "WARNING: no cloud-sync folder found — sorting into %s, which is "
        "LOCAL ONLY. Set destination_root in config.json to a synced folder." % root
    )
    return root, warning


def project_for(name, projects):
    """Return project folder name if any keyword matches the filename."""
    lowered = name.lower()
    for folder, keywords in projects.items():
        for kw in keywords:
            if kw.lower() in lowered:
                return folder
    return None


def category_for(path, types):
    ext = path.suffix.lower().lstrip(".")
    for folder, exts in types.items():
        if ext in exts:
            return folder
    return None


def unique_destination(dest):
    """Never overwrite: suffix ' (1)', ' (2)', ... on collision."""
    if not dest.exists():
        return dest
    stem, suffix = dest.stem, dest.suffix
    n = 1
    while True:
        candidate = dest.with_name("%s (%d)%s" % (stem, n, suffix))
        if not candidate.exists():
            return candidate
        n += 1


def sweep(cfg, dry_run):
    root, warning = detect_cloud_root(cfg)
    log_lines = []
    if warning:
        print(warning)
        log_lines.append(warning)

    min_age = cfg.get("min_age_minutes", 60) * 60
    now = time.time()
    ignore = set(n.lower() for n in cfg.get("ignore_names", []))
    projects = cfg.get("projects", {})
    types = cfg.get("types", {})
    moved = 0

    for source in cfg.get("sources", []):
        src_dir = Path(source).expanduser()
        if not src_dir.is_dir():
            continue
        for item in sorted(src_dir.iterdir()):
            if item.name.startswith(".") or item.name.lower() in ignore:
                continue
            if item.is_symlink():
                continue
            # Leave very recent files alone — they may still be in use
            # (an unfinished download, a bounce mid-export).
            try:
                if now - item.stat().st_mtime < min_age:
                    continue
            except OSError:
                continue

            project = project_for(item.name, projects)
            if project:
                target_dir = root / "Projects" / project
            elif item.is_dir():
                target_dir = root / "_Inbox"  # folders are triaged by hand
            else:
                category = category_for(item, types)
                target_dir = root / category if category else root / "_Inbox"

            dest = unique_destination(target_dir / item.name)
            line = "%s  %s  ->  %s" % (
                datetime.now().strftime("%Y-%m-%d %H:%M"),
                item,
                dest,
            )
            if dry_run:
                print("[dry-run] " + line)
            else:
                target_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(item), str(dest))
                print(line)
                log_lines.append(line)
            moved += 1

    if not dry_run and log_lines:
        log_file = root / "tidy-log.txt"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write("\n".join(log_lines) + "\n")

    label = "would move" if dry_run else "moved"
    print("daily-tidy: %s %d item(s). Destination: %s" % (label, moved, root))


def main():
    parser = argparse.ArgumentParser(description="End-of-day file sorter")
    parser.add_argument("--dry-run", action="store_true",
                        help="show what would move without touching anything")
    args = parser.parse_args()
    try:
        cfg = load_config()
    except FileNotFoundError:
        sys.exit("config.json not found next to tidy.py")
    sweep(cfg, args.dry_run)


if __name__ == "__main__":
    main()
