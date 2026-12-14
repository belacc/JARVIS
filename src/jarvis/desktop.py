"""JARVIS Windows desktop application and GitHub release updater."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
from urllib.request import Request, urlopen

from jarvis.build_info import BUILD_TAG
from jarvis.config import settings

APP_NAME = "JARVIS"
APP_VERSION = os.getenv("JARVIS_VERSION", "0.1.0")
REPOSITORY = os.getenv("JARVIS_GITHUB_REPOSITORY", "belacc/JARVIS")
API_URL = os.getenv("JARVIS_API_URL", "http://127.0.0.1:8000")
ASSET_NAME = os.getenv("JARVIS_UPDATE_ASSET", "JARVIS-Setup.exe")
API_BASE = "https://api.github.com"
BG = "#0b1020"
PANEL = "#111a2e"
PANEL_LIGHT = "#18243b"
TEXT = "#edf2ff"
MUTED = "#91a0bd"
ACCENT = "#6c8cff"
GREEN = "#48d6a2"
API_START_ERROR: str | None = None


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
    except Exception as exc:
        raise UpdateError("GitHub provjera trenutno nije dostupna.") from exc


def send_chat(message: str) -> str:
    payload = json.dumps({"message": message}).encode("utf-8")
    request = Request(
        f"{API_URL}/api/v1/chat",
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": "JARVIS-desktop"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=120) as response:
            return str(json.loads(response.read().decode("utf-8"))["reply"])
    except Exception as exc:
        raise UpdateError("JARVIS servis nije dostupan. Provjeri da li Ollama radi.") from exc


def get_tasks() -> list[dict]:
    try:
        with urlopen(f"{API_URL}/api/v1/tasks", timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise UpdateError("Task servis trenutno nije dostupan.") from exc


def create_task(description: str) -> dict:
    payload = json.dumps({"description": description}).encode("utf-8")
    request = Request(
        f"{API_URL}/api/v1/tasks", data=payload,
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        detail = getattr(exc, "read", lambda: b"")()
        try:
            message = json.loads(detail.decode("utf-8")).get("detail", "Nije moguće kreirati task.")
        except (ValueError, AttributeError):
            message = "Nije moguće kreirati task."
        raise UpdateError(message) from exc


def remove_task(task_id: str) -> None:
    request = Request(f"{API_URL}/api/v1/tasks/{task_id}", method="DELETE")
    try:
        with urlopen(request, timeout=10):
            return
    except Exception as exc:
        raise UpdateError("Task nije obrisan.") from exc


def cancel_task(task_id: str) -> dict:
    request = Request(f"{API_URL}/api/v1/tasks/{task_id}/cancel", method="POST")
    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        detail = getattr(exc, "read", lambda: b"")()
        try:
            message = json.loads(detail.decode("utf-8")).get("detail", "Task nije otkazan.")
        except (ValueError, AttributeError):
            message = "Task nije otkazan."
        raise UpdateError(message) from exc


def get_task_approvals(task_id: str) -> list[dict]:
    try:
        with urlopen(f"{API_URL}/api/v1/tasks/{task_id}/approvals", timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise UpdateError("Nije moguće učitati approval zahtjeve.") from exc


def request_task_approval(task_id: str) -> dict:
    request = Request(f"{API_URL}/api/v1/tasks/{task_id}/request-approval", method="POST")
    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise UpdateError("Nije moguće zatražiti approval.") from exc


def decide_task_approval(approval_id: str, approved: bool) -> dict:
    payload = json.dumps({"approved": approved}).encode("utf-8")
    request = Request(
        f"{API_URL}/api/v1/approvals/{approval_id}/decision", data=payload,
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise UpdateError("Odluka o approval zahtjevu nije sačuvana.") from exc


def get_memory() -> list[dict]:
    try:
        with urlopen(f"{API_URL}/api/v1/memory", timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise UpdateError("Memorija trenutno nije dostupna.") from exc


def save_memory(category: str, content: str) -> dict:
    payload = json.dumps({
        "category": category, "content": content, "consent_confirmed": True
    }).encode("utf-8")
    request = Request(f"{API_URL}/api/v1/memory", data=payload,
                      headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise UpdateError("Memorija nije sačuvana.") from exc


def remove_memory(memory_id: str) -> None:
    request = Request(f"{API_URL}/api/v1/memory/{memory_id}", method="DELETE")
    try:
        with urlopen(request, timeout=10):
            return
    except Exception as exc:
        raise UpdateError("Memorija nije obrisana.") from exc


def get_projects() -> list[dict]:
    try:
        with urlopen(f"{API_URL}/api/v1/projects", timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise UpdateError("Projekti trenutno nisu dostupni.") from exc


def add_project(path: str) -> dict:
    payload = json.dumps({"path": path, "consent_confirmed": True}).encode("utf-8")
    request = Request(
        f"{API_URL}/api/v1/projects", data=payload,
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        detail = getattr(exc, "read", lambda: b"")()
        try:
            message = json.loads(detail.decode("utf-8")).get("detail", "Folder nije dodan.")
        except (ValueError, AttributeError):
            message = "Folder nije dodan."
        raise UpdateError(message) from exc


def select_project(project_id: str) -> dict:
    request = Request(f"{API_URL}/api/v1/projects/{project_id}/select", method="POST")
    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise UpdateError("Aktivni projekat nije promijenjen.") from exc


def remove_project(project_id: str) -> None:
    request = Request(f"{API_URL}/api/v1/projects/{project_id}", method="DELETE")
    try:
        with urlopen(request, timeout=10):
            return
    except Exception as exc:
        raise UpdateError("Projekat nije uklonjen.") from exc


def start_local_api() -> None:
    global API_START_ERROR
    try:
        import uvicorn

        from jarvis.api.main import app

        old_log = Path(os.getenv("LOCALAPPDATA", tempfile.gettempdir())) / "JARVIS" / "logs" / "startup.log"
        old_log.unlink(missing_ok=True)
        uvicorn.run(app, host="127.0.0.1", port=8000, log_config=None, log_level="error")
    except Exception:  # noqa: BLE001 - record startup failure for diagnosis
        API_START_ERROR = traceback.format_exc()
        log_dir = Path(os.getenv("LOCALAPPDATA", tempfile.gettempdir())) / "JARVIS" / "logs"
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            (log_dir / "startup.log").write_text(API_START_ERROR, encoding="utf-8")
        except OSError:
            pass
        return


def latest_release() -> dict:
    releases = _request_json(f"{API_BASE}/repos/{REPOSITORY}/releases?per_page=20")
    if not isinstance(releases, list):
        raise UpdateError("GitHub je vratio neispravnu listu izdanja.")
    for release in releases:
        if not release.get("draft") and any(
            a.get("name") == ASSET_NAME and a.get("state") == "uploaded"
            for a in release.get("assets", [])
        ):
            return release
    raise UpdateError("Nije pronađeno objavljeno JARVIS izdanje.")


def download_update(release: dict, target: Path) -> Path:
    asset = next((a for a in release.get("assets", []) if a.get("name") == ASSET_NAME), None)
    if not asset or not asset.get("browser_download_url"):
        raise UpdateError("Izdanje nema instalacijsku datoteku.")
    temporary = target.with_name("JARVIS-Setup.new.exe")
    with (
        urlopen(Request(asset["browser_download_url"], headers=_headers()), timeout=120) as source,
        temporary.open("wb") as destination,
    ):
        while chunk := source.read(1024 * 1024):
            destination.write(chunk)
    digest = asset.get("digest", "")
    if digest.startswith("sha256:"):
        actual = hashlib.sha256(temporary.read_bytes()).hexdigest()
        if actual != digest.removeprefix("sha256:"):
            temporary.unlink(missing_ok=True)
            raise UpdateError("Provjera integriteta update datoteke nije uspjela.")
    return temporary


class DesktopApp:
    def __init__(self) -> None:
        threading.Thread(target=start_local_api, daemon=True).start()
        self.root = tk.Tk()
        self.root.title("JARVIS")
        self.root.geometry("1120x740")
        self.root.minsize(900, 620)
        self.root.configure(bg=BG)
        icon_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2])) / "assets" / "jarvis-icon.png"
        if icon_path.exists():
            self._window_icon = tk.PhotoImage(file=str(icon_path))
            self.root.iconphoto(True, self._window_icon)
        self._set_style()
        self.status = tk.StringVar(value="Pokrećem lokalni servis…")
        self._build_layout()
        self.root.after(1400, self.check_api)
        self.root.after(1600, self.refresh_tasks)
        self.root.after(1800, self._periodic_dashboard_refresh)
        self.root.after(2500, self.check_update)
        self.root.after(300_000, self._periodic_check)

    def _set_style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("Panel.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=("Segoe UI", 9))
        style.configure("Panel.TLabel", background=PANEL, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=BG, foreground=TEXT,
                        font=("Segoe UI Semibold", 22))
        style.configure("Section.TLabel", background=BG, foreground=TEXT,
                        font=("Segoe UI Semibold", 12))
        style.configure("Nav.TButton", background=PANEL, foreground=MUTED,
                        borderwidth=0, padding=(14, 11), anchor="w", font=("Segoe UI", 10))
        style.map("Nav.TButton", background=[("active", PANEL_LIGHT)],
                  foreground=[("active", TEXT)])
        style.configure("Accent.TButton", background=ACCENT, foreground="white",
                        borderwidth=0, padding=(17, 10), font=("Segoe UI Semibold", 10))
        style.map("Accent.TButton", background=[("active", "#829cff")])

    def _build_layout(self) -> None:
        shell = ttk.Frame(self.root)
        shell.pack(fill="both", expand=True)
        nav = tk.Frame(shell, bg=PANEL, width=220)
        nav.pack(side="left", fill="y")
        nav.pack_propagate(False)
        tk.Label(nav, text="✦  JARVIS", bg=PANEL, fg=TEXT,
                 font=("Segoe UI Semibold", 18)).pack(anchor="w", padx=22, pady=(26, 4))
        tk.Label(nav, text="PERSONAL AI ASSISTANT", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w", padx=24, pady=(0, 28))
        ttk.Button(nav, text="◈   Command Center", style="Nav.TButton",
                   command=lambda: self.chat_input.focus_set()).pack(fill="x", padx=12, pady=2)
        ttk.Button(nav, text="◷   Zadaci", style="Nav.TButton",
                   command=self.open_task_manager).pack(fill="x", padx=12, pady=2)
        for title, command in (
            ("▦   Projekti", self.open_projects),
            ("▤   Memorija", self.open_memory),
            ("⌘   Alati", None),
        ):
            if command is None:
                ttk.Button(nav, text=title, style="Nav.TButton", state="disabled").pack(
                    fill="x", padx=12, pady=2
                )
            else:
                ttk.Button(nav, text=title, style="Nav.TButton", command=command).pack(
                    fill="x", padx=12, pady=2
                )
        tk.Frame(nav, bg="#26324a", height=1).pack(fill="x", padx=18, pady=20)
        tk.Label(nav, text="RADNI PROSTOR", bg=PANEL, fg=MUTED,
                 font=("Segoe UI Semibold", 8)).pack(anchor="w", padx=24, pady=(0, 8))
        ttk.Button(nav, text="⚙   Provjeri ažuriranja", style="Nav.TButton",
                   command=self.check_update).pack(fill="x", padx=12, pady=2)
        bottom = tk.Frame(nav, bg=PANEL)
        bottom.pack(side="bottom", fill="x", padx=20, pady=20)
        tk.Label(bottom, text="●", bg=PANEL, fg=GREEN, font=("Segoe UI", 12)).pack(side="left")
        tk.Label(bottom, text="  Lokalni režim", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left")

        main = ttk.Frame(shell, padding=(30, 24, 30, 18))
        main.pack(side="left", fill="both", expand=True)
        top = ttk.Frame(main)
        top.pack(fill="x", pady=(0, 22))
        titleblock = ttk.Frame(top)
        titleblock.pack(side="left")
        ttk.Label(titleblock, text="Dobrodošao u JARVIS", style="Title.TLabel").pack(anchor="w")
        ttk.Label(titleblock, text="Tvoj privatni AI asistent, pokrenut lokalno.",
                  style="Muted.TLabel").pack(anchor="w", pady=(3, 0))
        self.update_button = ttk.Button(top, text="Provjeri ažuriranja",
                                        command=self.check_update)
        self.update_button.pack(side="right", anchor="n", pady=5)

        cards = ttk.Frame(main)
        cards.pack(fill="x", pady=(0, 12))
        self.card_values: dict[str, tk.Label] = {}
        for label, value, note in (
            ("SISTEM", "Provjera…", "Lokalni API"),
            ("AI MODEL", "Provjera…", "Lokalni model"),
            ("ZADACI", "0", "Sačuvani planovi"),
        ):
            card = tk.Frame(cards, bg=PANEL, padx=16, pady=13)
            card.pack(side="left", fill="x", expand=True, padx=(0, 10))
            tk.Label(card, text=label, bg=PANEL, fg=MUTED,
                     font=("Segoe UI Semibold", 8)).pack(anchor="w")
            value_label = tk.Label(card, text=value, bg=PANEL, fg=TEXT,
                                   font=("Segoe UI Semibold", 14))
            value_label.pack(anchor="w", pady=(5, 1))
            self.card_values[label] = value_label
            tk.Label(card, text=note, bg=PANEL, fg=MUTED,
                     font=("Segoe UI", 8)).pack(anchor="w")

        intelligence = ttk.Frame(main)
        intelligence.pack(fill="x", pady=(0, 12))
        core = tk.Frame(intelligence, bg=PANEL, padx=14, pady=10)
        core.pack(side="left", fill="both", expand=True, padx=(0, 10))
        tk.Label(core, text="AI CORE OVERVIEW", bg=PANEL, fg=MUTED,
                 font=("Segoe UI Semibold", 8)).pack(anchor="w")
        self.core_status = tk.Label(core, text="Provjeravam model…", bg=PANEL, fg=TEXT,
                                    font=("Segoe UI Semibold", 11))
        self.core_status.pack(anchor="w", pady=(7, 3))
        tk.Label(core, text=f"Ollama · {settings.ollama_model}", bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w")

        feed = tk.Frame(intelligence, bg=PANEL, padx=14, pady=10)
        feed.pack(side="left", fill="both", expand=True)
        tk.Label(feed, text="LIVE ACTIVITY", bg=PANEL, fg=MUTED,
                 font=("Segoe UI Semibold", 8)).pack(anchor="w")
        self.activity_list = tk.Listbox(feed, height=3, bg=PANEL, fg=TEXT,
                                        relief="flat", font=("Segoe UI", 8), activestyle="none")
        self.activity_list.pack(fill="both", expand=True, pady=(5, 0))
        self.activity_list.insert("end", "Čekam audit događaje…")

        task_header = ttk.Frame(main)
        task_header.pack(fill="x", pady=(0, 7))
        ttk.Label(task_header, text="Zadaci", style="Section.TLabel").pack(side="left")
        ttk.Button(task_header, text="＋ Novi task", command=self.new_task).pack(side="right")
        self.task_list = tk.Listbox(main, height=3, bg=PANEL, fg=TEXT,
                                    selectbackground=ACCENT, relief="flat",
                                    font=("Segoe UI", 9), activestyle="none")
        self.task_list.pack(fill="x", pady=(0, 13))
        self.task_list.bind("<Double-Button-1>", lambda _event: self.open_selected_task())
        task_actions = ttk.Frame(main)
        task_actions.pack(fill="x", pady=(0, 10))
        ttk.Button(task_actions, text="Pregled plana", command=self.open_selected_task).pack(
            side="left"
        )
        ttk.Button(task_actions, text="Obriši task", command=self.delete_selected_task).pack(
            side="left", padx=8
        )
        ttk.Button(task_actions, text="Osvježi", command=self.refresh_tasks).pack(side="right")
        self.task_list.insert("end", "Učitavam taskove…")
        ttk.Label(main, text="Razgovor", style="Section.TLabel").pack(anchor="w", pady=(0, 9))
        chat_wrap = tk.Frame(main, bg=PANEL, padx=1, pady=1)
        chat_wrap.pack(fill="both", expand=True)
        self.chat = tk.Text(chat_wrap, state="disabled", wrap="word", bg=PANEL,
                            fg=TEXT, insertbackground=TEXT, relief="flat", padx=18, pady=16,
                            font=("Segoe UI", 10), spacing1=3, spacing3=10,
                            selectbackground=ACCENT)
        self.chat.pack(fill="both", expand=True)
        self.chat.tag_configure("assistant", foreground="#9db2ff", font=("Segoe UI Semibold", 9))
        self.chat.tag_configure("user", foreground=GREEN, font=("Segoe UI Semibold", 9))
        self.chat.tag_configure("body", foreground=TEXT, font=("Segoe UI", 10))
        self._append_message("JARVIS", "Zdravo! Tu sam. Napiši poruku i započnimo razgovor.")

        compose = tk.Frame(main, bg=PANEL, padx=10, pady=8)
        compose.pack(fill="x", pady=(12, 5))
        self.chat_input = tk.Text(compose, height=2, wrap="word", bg=PANEL, fg=TEXT,
                                  insertbackground=TEXT, relief="flat", font=("Segoe UI", 10))
        self.chat_input.pack(side="left", fill="both", expand=True, padx=(5, 10))
        self.chat_input.bind("<Return>", self._enter_to_send)
        ttk.Button(compose, text="Pošalji  ↑", style="Accent.TButton",
                   command=self.send_message).pack(side="right", padx=4)
        ttk.Label(main, textvariable=self.status, style="Muted.TLabel").pack(anchor="w", pady=(4, 0))

    def _append_message(self, speaker: str, message: str) -> None:
        self.chat.configure(state="normal")
        tag = "user" if speaker == "Ti" else "assistant"
        self.chat.insert("end", speaker + "\n", tag)
        self.chat.insert("end", message + "\n\n", "body")
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def _enter_to_send(self, event: tk.Event) -> str | None:
        if event.state & 0x0001:
            return None
        self.send_message()
        return "break"

    def send_message(self) -> None:
        message = self.chat_input.get("1.0", "end").strip()
        if not message:
            return
        self.chat_input.delete("1.0", "end")
        self._append_message("Ti", message)
        self.status.set("JARVIS priprema odgovor…")

        def worker() -> None:
            try:
                result = send_chat(message)
            except UpdateError as exc:
                result = str(exc)
            self.root.after(0, lambda result=result: self._chat_result(result))

        threading.Thread(target=worker, daemon=True).start()

    def _chat_result(self, result: str) -> None:
        self._append_message("JARVIS", result)
        self.status.set("Spreman")

    def check_api(self) -> None:
        def worker() -> None:
            try:
                with urlopen(f"{API_URL}/health", timeout=3) as response:
                    online = response.status == 200
            except Exception:  # noqa: BLE001 - health probe reports offline on connection errors
                online = False
            label = "Servis je spreman" if online else "Servis se pokreće"
            self.root.after(0, lambda: self._set_api_status(label, online))

        threading.Thread(target=worker, daemon=True).start()

    def _set_api_status(self, label: str, online: bool) -> None:
        self.status.set(label)
        self.card_values["SISTEM"].configure(
            text="Online" if online else "Offline", fg=GREEN if online else "#ff7887"
        )
        self.root.after(15_000, self.check_api)

    def refresh_tasks(self) -> None:
        def worker() -> None:
            try:
                tasks = get_tasks()
                error = None
            except UpdateError as exc:
                tasks, error = [], str(exc)
            self.root.after(0, lambda: self._show_tasks(tasks, error))

        threading.Thread(target=worker, daemon=True).start()

    def refresh_dashboard(self) -> None:
        def worker() -> None:
            try:
                with urlopen(f"{API_URL}/api/v1/system/status", timeout=5) as response:
                    system = json.loads(response.read().decode("utf-8"))
                with urlopen(f"{API_URL}/api/v1/activity", timeout=5) as response:
                    activity = json.loads(response.read().decode("utf-8"))
                error = None
            except Exception as exc:  # noqa: BLE001 - dashboard shows service errors in place
                system, activity, error = {}, [], str(exc)
            self.root.after(0, lambda: self._show_dashboard(system, activity, error))

        threading.Thread(target=worker, daemon=True).start()

    def _periodic_dashboard_refresh(self) -> None:
        self.refresh_dashboard()
        self.root.after(15_000, self._periodic_dashboard_refresh)

    def _show_dashboard(
        self, system: dict, activity: list[dict], error: str | None
    ) -> None:
        if error:
            self.core_status.configure(text="API servis nije dostupan", fg="#ff7887")
            return
        provider = system.get("ollama", {})
        if not provider.get("available"):
            self.card_values["AI MODEL"].configure(text="Offline", fg="#ff7887")
            self.core_status.configure(text="Ollama nije pokrenuta", fg="#ff7887")
        elif not provider.get("model_installed"):
            self.card_values["AI MODEL"].configure(text="Model nedostaje", fg="#e9bb70")
            self.core_status.configure(text="Model nije preuzet u Ollama", fg="#e9bb70")
        else:
            self.card_values["AI MODEL"].configure(text="Online", fg=GREEN)
            self.core_status.configure(text="Lokalni AI spreman", fg=GREEN)
        self.activity_list.delete(0, "end")
        labels = {
            "task_created": "Novi task je sačuvan",
            "approval_requested": "Zatražen je approval plana",
            "approval_decided": "Donesena je approval odluka",
            "memory_created": "Dodana je stavka u memoriju",
            "memory_deleted": "Obrisana je stavka iz memorije",
            "task_deleted": "Task je obrisan",
            "project_created": "Dodan je projektni folder",
            "project_selected": "Promijenjen je aktivni projekat",
            "project_deleted": "Uklonjen je projektni folder",
            "task_cancelled": "Task je otkazan",
        }
        if not activity:
            self.activity_list.insert("end", "Još nema aktivnosti.")
        for event in activity:
            title = labels.get(event["event_type"], "JARVIS aktivnost")
            stamp = event["created_at"].replace("T", " ")[:16]
            self.activity_list.insert("end", f"{title}  ·  {stamp}")

    def _show_tasks(self, tasks: list[dict], error: str | None) -> None:
        self.task_list.delete(0, "end")
        if error:
            self.task_list.insert("end", error)
            return
        self.card_values["ZADACI"].configure(text=str(len(tasks)))
        self.tasks = tasks
        if not tasks:
            self.task_list.insert("end", "Još nema taskova — napravi prvi plan.")
            return
        localized_status = {
            "received": "PRIMLJEN", "understood": "RAZUMIJEVANJE",
            "planned": "PLANIRAN", "validated": "PROVJEREN",
            "awaiting_approval": "ČEKA ODOBRENJE", "approved": "ODOBREN",
            "executing": "IZVRŠAVA SE", "verifying": "PROVJERAVA SE",
            "rejected": "ODBIJEN", "completed": "ZAVRŠEN", "failed": "GREŠKA",
            "cancelled": "OTKAZAN",
        }
        for task in tasks[:3]:
            description = task["description"].replace("\n", " ")
            status = localized_status.get(task["status"], task["status"].upper())
            self.task_list.insert("end", f"{status}  ·  {description[:100]}")

    def open_selected_task(self) -> None:
        selection = self.task_list.curselection()
        if not selection:
            self.status.set("Izaberi task iz liste pa otvori pregled.")
            return
        index = selection[0]
        if not hasattr(self, "tasks") or index >= len(self.tasks):
            return
        self.open_task_details(self.tasks[index])

    def open_task_details(self, task: dict) -> None:
        window = tk.Toplevel(self.root)
        window.title("Pregled taska")
        window.configure(bg=BG)
        window.geometry("620x520")
        window.transient(self.root)
        body = tk.Frame(window, bg=BG, padx=22, pady=18)
        body.pack(fill="both", expand=True)
        tk.Label(body, text=task["description"], bg=BG, fg=TEXT,
                 font=("Segoe UI Semibold", 15), wraplength=560, justify="left").pack(anchor="w")
        tk.Label(body, text=f"Status: {task['status']}  ·  Plan predložen JARVIS-om",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 14))
        tk.Label(body, text="Koraci plana", bg=BG, fg=TEXT,
                 font=("Segoe UI Semibold", 10)).pack(anchor="w", pady=(0, 6))
        plan = tk.Text(body, height=11, wrap="word", bg=PANEL, fg=TEXT,
                       relief="flat", padx=12, pady=10, font=("Segoe UI", 10))
        plan.pack(fill="both", expand=True)
        for number, step in enumerate(task["plan"], start=1):
            plan.insert("end", f"{number}. {step}\n\n")
        plan.configure(state="disabled")
        note = tk.Label(body, text="Approval potvrđuje plan. Ne pokreće nikakve alate.",
                        bg=BG, fg="#e9bb70", font=("Segoe UI", 9))
        note.pack(anchor="w", pady=(10, 8))
        controls = tk.Frame(body, bg=BG)
        controls.pack(fill="x")
        if task["status"] == "planned":
            ttk.Button(controls, text="Zatraži approval",
                       command=lambda: self._request_approval(task, window)).pack(side="left")
        if task["status"] == "awaiting_approval":
            ttk.Button(controls, text="Učitaj odluku",
                       command=lambda: self._load_pending_approval(task, window)).pack(side="left")
        if task["status"] not in {
            "executing", "verifying", "completed", "failed", "rejected", "cancelled",
        }:
            ttk.Button(
                controls, text="Otkaži task",
                command=lambda: self._cancel_task(task, window, window.destroy),
            ).pack(side="left", padx=(8, 0))
        ttk.Button(controls, text="Zatvori", command=window.destroy).pack(side="right")

    def _request_approval(self, task: dict, window: tk.Toplevel) -> None:
        if not messagebox.askyesno(
            "Potvrdi plan", "Zatražiti approval za prikazani plan? Ovo ne izvršava plan.",
            parent=window,
        ):
            return

        def worker() -> None:
            try:
                request_task_approval(task["id"])
                result = "Approval zahtjev je kreiran."
            except UpdateError as exc:
                result = str(exc)
            self.root.after(0, lambda: self._approval_done(result, window))

        threading.Thread(target=worker, daemon=True).start()

    def _load_pending_approval(self, task: dict, window: tk.Toplevel) -> None:
        def worker() -> None:
            try:
                approvals = get_task_approvals(task["id"])
                approval = next((item for item in approvals if item["status"] == "pending"), None)
                error = None if approval else "Za ovaj task nema otvorenog approval zahtjeva."
            except UpdateError as exc:
                approval, error = None, str(exc)
            self.root.after(0, lambda: self._show_pending_approval(approval, error, task, window))

        threading.Thread(target=worker, daemon=True).start()

    def _show_pending_approval(
        self, approval: dict | None, error: str | None, task: dict, window: tk.Toplevel
    ) -> None:
        if error:
            messagebox.showerror("Approval", error, parent=window)
            return
        assert approval is not None
        decision = messagebox.askyesnocancel(
            "Odluka o planu",
            "Da = odobri plan\nNe = odbij plan\nOdustani = bez promjene\n\n"
            "Odobrenje samo bilježi odluku. Alati se ne izvršavaju.",
            parent=window,
        )
        if decision is None:
            return
        approved = decision

        def worker() -> None:
            try:
                decide_task_approval(approval["id"], approved)
                result = "Plan je odobren." if approved else "Plan je odbijen."
            except UpdateError as exc:
                result = str(exc)
            self.root.after(0, lambda: self._approval_done(result, window))

        threading.Thread(target=worker, daemon=True).start()

    def _approval_done(self, result: str, window: tk.Toplevel) -> None:
        self.status.set(result)
        window.destroy()
        self.refresh_tasks()

    def focus_tasks(self) -> None:
        self.task_list.focus_set()
        self.refresh_tasks()

    def open_task_manager(self) -> None:
        window = tk.Toplevel(self.root)
        window.title("JARVIS · Zadaci")
        window.geometry("760x560")
        window.configure(bg=BG)
        window.transient(self.root)
        body = tk.Frame(window, bg=BG, padx=20, pady=18)
        body.pack(fill="both", expand=True)
        tk.Label(body, text="Svi zadaci", bg=BG, fg=TEXT,
                 font=("Segoe UI Semibold", 17)).pack(anchor="w")
        tk.Label(body, text="Pregled planova i njihovog approval statusa.", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 12))
        list_frame = tk.Frame(body, bg=BG)
        list_frame.pack(fill="both", expand=True)
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        items = tk.Listbox(list_frame, bg=PANEL, fg=TEXT, selectbackground=ACCENT,
                           relief="flat", font=("Segoe UI", 9), activestyle="none",
                           yscrollcommand=scrollbar.set)
        items.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=items.yview)
        manager = {"tasks": []}

        def reload() -> None:
            def worker() -> None:
                try:
                    tasks = get_tasks()
                    error = None
                except UpdateError as exc:
                    tasks, error = [], str(exc)
                self.root.after(0, lambda: show(tasks, error))

            def show(tasks: list[dict], error: str | None) -> None:
                items.delete(0, "end")
                manager["tasks"] = tasks
                if error:
                    items.insert("end", error)
                elif not tasks:
                    items.insert("end", "Još nema zadataka.")
                else:
                    for task in tasks:
                        status = task["status"].replace("_", " ").upper()
                        items.insert("end", f"{status}  ·  {task['description'][:160]}")
                self.refresh_tasks()

            threading.Thread(target=worker, daemon=True).start()

        def selected() -> dict | None:
            selection = items.curselection()
            if not selection or selection[0] >= len(manager["tasks"]):
                return None
            return manager["tasks"][selection[0]]

        controls = tk.Frame(body, bg=BG)
        controls.pack(fill="x", pady=(12, 0))
        ttk.Button(controls, text="Pregled plana", command=lambda: self._manager_open(selected())).pack(side="left")
        ttk.Button(controls, text="Obriši", command=lambda: self._manager_delete(selected(), reload)).pack(side="left", padx=8)
        ttk.Button(controls, text="Otkaži", command=lambda: self._manager_cancel(selected(), reload)).pack(side="left")
        ttk.Button(controls, text="＋ Novi task", command=lambda: self.new_task(reload)).pack(side="left")
        ttk.Button(controls, text="Osvježi", command=reload).pack(side="right", padx=(0, 8))
        ttk.Button(controls, text="Zatvori", command=window.destroy).pack(side="right")
        items.bind("<Double-Button-1>", lambda _event: self._manager_open(selected()))
        reload()

    def _manager_open(self, task: dict | None) -> None:
        if task:
            self.open_task_details(task)

    def _manager_cancel(self, task: dict | None, on_done) -> None:
        if task:
            self._cancel_task(task, self.root, on_done)

    def _cancel_task(self, task: dict, parent, on_done=None) -> None:
        if task["status"] in {
            "executing", "verifying", "completed", "failed", "rejected", "cancelled",
        }:
            self.status.set("Ovaj task se ne može otkazati u trenutnom statusu.")
            return
        if not messagebox.askyesno(
            "Otkazati task?",
            "Otkazati plan i zatvoriti sve otvorene approval zahtjeve?\n\n"
            "Task ostaje u historiji, a alati se ne izvršavaju.",
            parent=parent,
        ):
            return

        def worker() -> None:
            try:
                cancel_task(task["id"])
                result = "Task je otkazan."
            except UpdateError as exc:
                result = str(exc)

            def finish() -> None:
                self.status.set(result)
                self.refresh_tasks()
                if on_done:
                    on_done()

            self.root.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()

    def _manager_delete(self, task: dict | None, on_done) -> None:
        if not task:
            return
        if not messagebox.askyesno(
            "Obrisati task?", f"Obrisati task i njegove approval zapise?\n\n{task['description']}",
            parent=self.root,
        ):
            return

        def worker() -> None:
            try:
                remove_task(task["id"])
                error = None
            except UpdateError as exc:
                error = str(exc)
            self.root.after(0, lambda: (self.status.set(error or "Task obrisan."), on_done()))

        threading.Thread(target=worker, daemon=True).start()

    def delete_selected_task(self) -> None:
        selection = self.task_list.curselection()
        if not selection or not hasattr(self, "tasks") or selection[0] >= len(self.tasks):
            return
        task = self.tasks[selection[0]]
        if not messagebox.askyesno(
            "Obrisati task?", f"Obrisati task i njegove approval zapise?\n\n{task['description']}",
            parent=self.root,
        ):
            return

        def worker() -> None:
            try:
                remove_task(task["id"])
                result = "Task obrisan."
            except UpdateError as exc:
                result = str(exc)
            self.root.after(0, lambda: self._task_created(result))

        threading.Thread(target=worker, daemon=True).start()

    def new_task(self, on_done=None) -> None:
        description = simpledialog.askstring(
            "Novi task", "Šta želiš da JARVIS isplanira?", parent=self.root
        )
        if not description or not description.strip():
            return
        self.status.set("Čuvam task…")

        def worker() -> None:
            try:
                task = create_task(description.strip())
                message = f"Task je sačuvan kao plan ({task['status']}); nije izvršen."
            except UpdateError as exc:
                message = str(exc)
            self.root.after(0, lambda: self._task_created(message, on_done))

        threading.Thread(target=worker, daemon=True).start()

    def _task_created(self, message: str, on_done=None) -> None:
        self.status.set(message)
        self.refresh_tasks()
        if on_done:
            on_done()

    def open_memory(self) -> None:
        window = tk.Toplevel(self.root)
        window.title("JARVIS memorija")
        window.configure(bg=BG)
        window.geometry("700x520")
        window.transient(self.root)
        body = tk.Frame(window, bg=BG, padx=20, pady=18)
        body.pack(fill="both", expand=True)
        tk.Label(body, text="Sačuvana memorija", bg=BG, fg=TEXT,
                 font=("Segoe UI Semibold", 17)).pack(anchor="w")
        tk.Label(body, text="Ove stavke mogu biti korištene kao kontekst razgovora.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(4, 12))
        items = tk.Listbox(body, bg=PANEL, fg=TEXT, selectbackground=ACCENT,
                           relief="flat", font=("Segoe UI", 9), activestyle="none")
        items.pack(fill="both", expand=True)
        controls = tk.Frame(body, bg=BG)
        controls.pack(fill="x", pady=(12, 0))
        ttk.Button(controls, text="＋ Dodaj memoriju",
                   command=lambda: self.add_memory(items)).pack(side="left")
        ttk.Button(controls, text="Obriši izabranu",
                   command=lambda: self.delete_selected_memory(items)).pack(side="left", padx=8)
        ttk.Button(controls, text="Zatvori", command=window.destroy).pack(side="right")
        self.refresh_memory(items)

    def refresh_memory(self, items: tk.Listbox) -> None:
        def worker() -> None:
            try:
                memories = get_memory()
                error = None
            except UpdateError as exc:
                memories, error = [], str(exc)
            self.root.after(0, lambda: self._show_memory(items, memories, error))

        threading.Thread(target=worker, daemon=True).start()

    def _show_memory(
        self, items: tk.Listbox, memories: list[dict], error: str | None
    ) -> None:
        if not items.winfo_exists():
            return
        items.delete(0, "end")
        self.memory_items = memories
        if error:
            items.insert("end", error)
            return
        if not memories:
            items.insert("end", "Memorija je prazna.")
            return
        for item in memories:
            items.insert("end", f"{item['category']}  ·  {item['content']}")

    def add_memory(self, items: tk.Listbox) -> None:
        category = simpledialog.askstring(
            "Vrsta memorije", "Unesi preference ili project_context:",
            initialvalue="preference", parent=items.winfo_toplevel(),
        )
        if category not in {"preference", "project_context"}:
            if category is not None:
                messagebox.showerror("Memorija", "Koristi preference ili project_context.",
                                     parent=items.winfo_toplevel())
            return
        content = simpledialog.askstring(
            "Nova memorija", "Šta želiš da JARVIS zapamti? (do 500 znakova)",
            parent=items.winfo_toplevel(),
        )
        if not content or not content.strip():
            return
        if len(content.strip()) > 500:
            messagebox.showerror("Memorija", "Memorija može imati najviše 500 znakova.",
                                 parent=items.winfo_toplevel())
            return
        if not messagebox.askyesno(
            "Potvrdi memoriju", f"Sačuvati ovu stavku kao {category}?\n\n{content.strip()}",
            parent=items.winfo_toplevel(),
        ):
            return

        def worker() -> None:
            try:
                save_memory(category, content.strip())
                error = None
            except UpdateError as exc:
                error = str(exc)
            self.root.after(0, lambda: self._memory_changed(items, error))

        threading.Thread(target=worker, daemon=True).start()

    def delete_selected_memory(self, items: tk.Listbox) -> None:
        selection = items.curselection()
        if not selection or selection[0] >= len(getattr(self, "memory_items", [])):
            return
        item = self.memory_items[selection[0]]
        if not messagebox.askyesno(
            "Obriši memoriju?", f"Trajno obrisati ovu stavku?\n\n{item['content']}",
            parent=items.winfo_toplevel(),
        ):
            return

        def worker() -> None:
            try:
                remove_memory(item["id"])
                error = None
            except UpdateError as exc:
                error = str(exc)
            self.root.after(0, lambda: self._memory_changed(items, error))

        threading.Thread(target=worker, daemon=True).start()

    def _memory_changed(self, items: tk.Listbox, error: str | None) -> None:
        self.status.set(error or "Memorija ažurirana.")
        self.refresh_memory(items)

    def open_projects(self) -> None:
        window = tk.Toplevel(self.root)
        window.title("JARVIS · Projekti")
        window.geometry("760x530")
        window.configure(bg=BG)
        window.transient(self.root)
        body = tk.Frame(window, bg=BG, padx=20, pady=18)
        body.pack(fill="both", expand=True)
        tk.Label(body, text="Projektni kontekst", bg=BG, fg=TEXT,
                 font=("Segoe UI Semibold", 17)).pack(anchor="w")
        tk.Label(
            body,
            text=("Dodaj folder koji JARVIS smije čitati kao kontekst. "
                  "Tekstualne i izvorne datoteke ostaju neizmijenjene."),
            bg=BG, fg=MUTED, font=("Segoe UI", 9), wraplength=690, justify="left",
        ).pack(anchor="w", pady=(4, 12))
        list_frame = tk.Frame(body, bg=BG)
        list_frame.pack(fill="both", expand=True)
        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        items = tk.Listbox(
            list_frame, bg=PANEL, fg=TEXT, selectbackground=ACCENT, relief="flat",
            font=("Segoe UI", 9), activestyle="none", yscrollcommand=scrollbar.set,
        )
        items.pack(side="left", fill="both", expand=True)
        scrollbar.configure(command=items.yview)
        manager: dict[str, list[dict]] = {"projects": []}

        def reload() -> None:
            def worker() -> None:
                try:
                    projects = get_projects()
                    error = None
                except UpdateError as exc:
                    projects, error = [], str(exc)
                self.root.after(0, lambda: show(projects, error))

            def show(projects: list[dict], error: str | None) -> None:
                if not items.winfo_exists():
                    return
                items.delete(0, "end")
                manager["projects"] = projects
                if error:
                    items.insert("end", error)
                elif not projects:
                    items.insert("end", "Još nema registrovanih projektnih foldera.")
                else:
                    for project in projects:
                        marker = "● AKTIVAN" if project["selected"] else "○"
                        items.insert("end", f"{marker}  {project['name']}  ·  {project['root_path']}")

            threading.Thread(target=worker, daemon=True).start()

        def selected() -> dict | None:
            selection = items.curselection()
            if not selection or selection[0] >= len(manager["projects"]):
                return None
            return manager["projects"][selection[0]]

        def choose_folder() -> None:
            path = filedialog.askdirectory(
                parent=window, title="Odaberi projekat", mustexist=True,
            )
            if not path:
                return
            if not messagebox.askyesno(
                "Dozvoli projektni kontekst?",
                "JARVIS će čitati ograničen broj tekstualnih i izvornih datoteka iz ovog "
                "foldera tokom razgovora. Neće mijenjati datoteke. Nastaviti?",
                parent=window,
            ):
                return

            def worker() -> None:
                try:
                    project = add_project(path)
                    error = f"Aktivni projekat: {project['name']}"
                except UpdateError as exc:
                    error = str(exc)
                self.root.after(0, lambda: (self.status.set(error), reload()))

            threading.Thread(target=worker, daemon=True).start()

        def activate() -> None:
            project = selected()
            if not project:
                return

            def worker() -> None:
                try:
                    result = select_project(project["id"])
                    error = f"Aktivni projekat: {result['name']}"
                except UpdateError as exc:
                    error = str(exc)
                self.root.after(0, lambda: (self.status.set(error), reload()))

            threading.Thread(target=worker, daemon=True).start()

        def remove() -> None:
            project = selected()
            if not project:
                return
            if not messagebox.askyesno(
                "Ukloniti projekat?",
                f"Ukloniti {project['name']} iz JARVIS-a? Datoteke i folder ostaju na disku.",
                parent=window,
            ):
                return

            def worker() -> None:
                try:
                    remove_project(project["id"])
                    error = "Projektni folder je uklonjen iz JARVIS-a."
                except UpdateError as exc:
                    error = str(exc)
                self.root.after(0, lambda: (self.status.set(error), reload()))

            threading.Thread(target=worker, daemon=True).start()

        controls = tk.Frame(body, bg=BG)
        controls.pack(fill="x", pady=(12, 0))
        ttk.Button(controls, text="＋ Dodaj folder", command=choose_folder).pack(side="left")
        ttk.Button(controls, text="Postavi aktivni", command=activate).pack(side="left", padx=8)
        ttk.Button(controls, text="Ukloni", command=remove).pack(side="left")
        ttk.Button(controls, text="Osvježi", command=reload).pack(side="right", padx=(0, 8))
        ttk.Button(controls, text="Zatvori", command=window.destroy).pack(side="right")
        reload()

    def _periodic_check(self) -> None:
        self.check_update()
        self.root.after(300_000, self._periodic_check)

    def check_update(self) -> None:
        if BUILD_TAG == "development":
            self.status.set("Razvojni build · automatska provjera updatea nije aktivna")
            return
        self.status.set("Provjeravam novu verziju…")

        def worker() -> None:
            try:
                release = latest_release()
                self.root.after(0, lambda: self._update_result(release))
            except UpdateError:
                self.root.after(0, lambda: self.status.set("Radi lokalno · update provjera nije uspjela"))

        threading.Thread(target=worker, daemon=True).start()

    def _update_result(self, release: dict) -> None:
        if release.get("tag_name") == BUILD_TAG:
            self.status.set("Servis spreman · aplikacija je ažurna")
            return
        tag = release.get("tag_name", "nova verzija")
        if not messagebox.askyesno("JARVIS ažuriranje", f"Dostupna je verzija {tag}. Instalirati?"):
            self.status.set(f"Dostupna je verzija {tag}")
            return
        self.status.set("Preuzimam ažuriranje… Otvoriće se instalacijski program.")
        try:
            current = Path(sys.executable).resolve()
            installer = download_update(release, current)
            subprocess.Popen([str(installer)], close_fds=True)
            self.root.destroy()
        except Exception as exc:  # noqa: BLE001 - show actionable update error
            self.status.set(f"Ažuriranje nije uspjelo: {exc}")

    def run(self) -> None:
        self.root.mainloop()


if __name__ == "__main__":
    DesktopApp().run()
