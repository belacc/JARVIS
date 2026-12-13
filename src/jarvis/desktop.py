"""Small Windows desktop shell with a safe GitHub Release updater.

The updater downloads only the configured release asset, verifies GitHub's
published SHA-256 digest when available, then uses a short-lived helper script
to replace the executable after this process exits.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import messagebox
from urllib.request import Request, urlopen

from jarvis.build_info import BUILD_TAG

APP_NAME = "JARVIS"
APP_VERSION = os.getenv("JARVIS_VERSION", "0.1.0")
REPOSITORY = os.getenv("JARVIS_GITHUB_REPOSITORY", "")
ASSET_NAME = os.getenv("JARVIS_UPDATE_ASSET", "JARVIS.exe")
API_BASE = "https://api.github.com"


class UpdateError(RuntimeError):
    pass


def _headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "JARVIS-desktop-updater",
    }
    token = os.getenv("JARVIS_GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _request_json(url: str) -> dict | list:
    try:
        with urlopen(Request(url, headers=_headers()), timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - convert network failures to app-level error
        raise UpdateError("GitHub update check failed") from exc


def latest_release() -> dict:
    if not REPOSITORY or "/" not in REPOSITORY:
        raise UpdateError("JARVIS_GITHUB_REPOSITORY is not configured")
    releases = _request_json(f"{API_BASE}/repos/{REPOSITORY}/releases?per_page=20")
    if not isinstance(releases, list):
        raise UpdateError("GitHub returned an invalid release list")
    for release in releases:
        if not release.get("draft") and any(
            asset.get("name") == ASSET_NAME and asset.get("state") == "uploaded"
            for asset in release.get("assets", [])
        ):
            return release
    raise UpdateError("No published JARVIS release asset found")


def download_update(release: dict, target: Path) -> Path:
    asset = next(
        (item for item in release.get("assets", []) if item.get("name") == ASSET_NAME),
        None,
    )
    if not asset or not asset.get("browser_download_url"):
        raise UpdateError("Release does not contain the configured executable")
    temporary = target.with_suffix(target.suffix + ".new")
    with urlopen(Request(asset["browser_download_url"], headers=_headers()), timeout=120) as source:
        with temporary.open("wb") as destination:
            while chunk := source.read(1024 * 1024):
                destination.write(chunk)
    digest = asset.get("digest", "")
    if digest.startswith("sha256:"):
        actual = hashlib.sha256(temporary.read_bytes()).hexdigest()
        if actual != digest.removeprefix("sha256:"):
            temporary.unlink(missing_ok=True)
            raise UpdateError("Downloaded update failed SHA-256 verification")
    return temporary


def install_after_exit(new_file: Path, current_file: Path) -> None:
    script = Path(tempfile.gettempdir()) / f"jarvis-update-{os.getpid()}.cmd"
    script.write_text(
        "@echo off\n"
        "timeout /t 2 /nobreak >nul\n"
        f'move /Y "{new_file}" "{current_file}" >nul\n'
        f'start "" "{current_file}" --updated\n'
        f'del "%~f0"\n',
        encoding="utf-8",
    )
    subprocess.Popen(["cmd.exe", "/c", str(script)], creationflags=subprocess.CREATE_NO_WINDOW)


def check_for_update() -> tuple[dict, bool]:
    release = latest_release()
    return release, release.get("tag_name") != BUILD_TAG


class DesktopApp:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title(APP_NAME)
        self.root.geometry("520x260")
        self.status = tk.StringVar(value=f"JARVIS {APP_VERSION}")
        tk.Label(self.root, text="JARVIS", font=("Segoe UI", 24, "bold")).pack(pady=(28, 8))
        tk.Label(self.root, textvariable=self.status, wraplength=460).pack(pady=8)
        tk.Button(self.root, text="Provjeri update", command=self.check_update).pack(pady=12)
        self.root.after(1500, self.check_update)
        self.root.after(300_000, self._periodic_check)

    def _periodic_check(self) -> None:
        self.check_update()
        self.root.after(300_000, self._periodic_check)

    def check_update(self) -> None:
        self.status.set("Provjeravam GitHub release...")

        def worker() -> None:
            try:
                release, available = check_for_update()
                self.root.after(0, lambda: self._update_result(release, available))
            except UpdateError as exc:
                self.root.after(0, lambda: self.status.set(str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _update_result(self, release: dict, available: bool) -> None:
        if not available:
            self.status.set("Aplikacija je ažurna.")
            return
        tag = release.get("tag_name", "novi release")
        if not messagebox.askyesno("JARVIS update", f"Dostupan je {tag}. Instalirati sada?"):
            self.status.set(f"Update {tag} je odgođen.")
            return
        try:
            current = Path(sys.executable).resolve()
            new_file = download_update(release, current)
            install_after_exit(new_file, current)
            self.root.destroy()
        except Exception as exc:  # noqa: BLE001 - show update failure in UI
            self.status.set(f"Update nije instaliran: {exc}")

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    DesktopApp().run()
