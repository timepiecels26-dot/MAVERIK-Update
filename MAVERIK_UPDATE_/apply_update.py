#!/usr/bin/env python3
"""
Apply the MAVERIK Iron Man-level update to an existing MAVERIK project folder.

Usage from inside the extracted update folder:
    python apply_update.py --target C:\\MAVERIK
or on macOS/Linux:
    python apply_update.py --target /path/to/MAVERIK
"""
from __future__ import annotations

import argparse
import datetime as _dt
import shutil
from pathlib import Path

UPDATE_ROOT = Path(__file__).resolve().parent / "update_files"

REQUIRED_MARKER_FILES = ["app.py", "assistant_core.py", "server/server_app.py", "server/server_core.py"]


def assert_target(target: Path) -> None:
    missing = [p for p in REQUIRED_MARKER_FILES if not (target / p).exists()]
    if missing:
        raise SystemExit(f"Target does not look like a MAVERIK project. Missing: {', '.join(missing)}")


def copy_tree(src: Path, dst: Path) -> None:
    for item in src.rglob("*"):
        rel = item.relative_to(src)
        out = dst / rel
        if item.is_dir():
            out.mkdir(parents=True, exist_ok=True)
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, out)


def append_unique(path: Path, lines: list[str]) -> None:
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    with path.open("a", encoding="utf-8") as f:
        for line in lines:
            if line.strip() and line.strip() not in existing:
                f.write(("\n" if not existing.endswith("\n") else "") + line.rstrip() + "\n")
                existing += "\n" + line


def patch_server_app(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if "ironman_router" in text:
        print("server_app.py already includes Iron Man router; skipping router patch.")
        return
    marker = "scheduler = BackgroundScheduler(timezone=\"UTC\")\n"
    insert = """

# MAVERIK Iron Man-level routes are loaded as an additive update.
try:
    from .ironman_routes import router as ironman_router
    app.include_router(ironman_router)
except Exception as exc:  # pragma: no cover - keeps old server alive if optional deps/config are missing
    print(f\"MAVERIK Iron Man router did not load: {exc}\")
"""
    if marker not in text:
        raise SystemExit("Could not find scheduler marker in server_app.py. Patch manually by importing ironman_router and calling app.include_router(ironman_router).")
    text = text.replace(marker, marker + insert)
    path.write_text(text, encoding="utf-8")


def patch_env_example(path: Path) -> None:
    ironman_env = (UPDATE_ROOT / ".env.ironman.example").read_text(encoding="utf-8").splitlines()
    append_unique(path, [line for line in ironman_env if line and not line.startswith("#")])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", required=True, help="Path to existing MAVERIK folder, e.g. C:\\MAVERIK")
    parser.add_argument("--no-backup", action="store_true", help="Skip backup copy")
    args = parser.parse_args()

    target = Path(args.target).expanduser().resolve()
    assert_target(target)

    stamp = _dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    if not args.no_backup:
        backup = target.parent / f"{target.name}_backup_before_ironman_{stamp}"
        print(f"Creating backup: {backup}")
        shutil.copytree(target, backup)

    print("Copying update files...")
    copy_tree(UPDATE_ROOT, target)

    print("Patching server_app.py...")
    patch_server_app(target / "server" / "server_app.py")

    print("Adding Iron Man requirements...")
    req_lines = (UPDATE_ROOT / "requirements_ironman.txt").read_text(encoding="utf-8").splitlines()
    append_unique(target / "requirements.txt", [line for line in req_lines if line and not line.startswith("#")])
    append_unique(target / "server" / "requirements_server.txt", [line for line in req_lines if line and not line.startswith("#")])

    print("Updating .env.example...")
    patch_env_example(target / ".env.example")

    print("\nMAVERIK Iron Man-level update applied.")
    print("Next commands:")
    print(f"  cd {target}")
    print("  .\\.venv\\Scripts\\Activate.ps1   # Windows")
    print("  pip install -r requirements.txt")
    print("  python -m uvicorn server.server_app:app --host 0.0.0.0 --port 8080")
    print("Then open: http://localhost:8080/docs and check /ironman/health")


if __name__ == "__main__":
    main()
