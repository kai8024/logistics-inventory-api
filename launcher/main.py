"""Windows-friendly graphical and command-line launcher for Nexo Logístico."""

import argparse
import queue
import sys
import threading
from collections.abc import Callable
from tkinter import BOTH, END, LEFT, X, Button, Frame, Label, Text, Tk, messagebox
from tkinter.ttk import Progressbar

from app import __version__
from launcher.core import LauncherError, LocalLauncher, installation_directory


def configure_console() -> None:
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


class LauncherWindow:
    def __init__(self, root: Tk) -> None:
        self.root = root
        self.events: queue.Queue[tuple[str, str]] = queue.Queue()
        self.busy = False
        root.title(f"Nexo Logístico {__version__}")
        root.geometry("680x490")
        root.minsize(580, 440)
        root.configure(bg="#f3f6f7")
        root.protocol("WM_DELETE_WINDOW", self.close)

        header = Frame(root, bg="#142e38", padx=24, pady=20)
        header.pack(fill=X)
        Label(header, text="Nexo Logístico", bg="#142e38", fg="white", font=("Segoe UI", 22, "bold")).pack(anchor="w")
        Label(header, text=f"Lanzador local · versión {__version__}", bg="#142e38", fg="#a7d9d2", font=("Segoe UI", 10)).pack(anchor="w")

        content = Frame(root, bg="#f3f6f7", padx=23, pady=16)
        content.pack(fill=BOTH, expand=True)
        self.status = Label(content, text="Inicia los servicios para usar la aplicación.", bg="#f3f6f7", fg="#344951", font=("Segoe UI", 10), anchor="w")
        self.status.pack(fill=X, pady=(0, 12))

        actions = Frame(content, bg="#f3f6f7")
        actions.pack(fill=X, pady=(0, 12))
        self.buttons = []
        for label, action, primary in (
            ("Iniciar", lambda launcher: launcher.start(), True),
            ("Abrir aplicación", lambda launcher: launcher.open_application(), False),
            ("Credenciales", lambda launcher: launcher.open_credentials(), False),
            ("Detener", lambda launcher: launcher.stop(), False),
        ):
            button = Button(
                actions, text=label, command=lambda callback=action: self.run(callback),
                bg="#10776e" if primary else "white", fg="white" if primary else "#344951",
                activebackground="#0b5e57" if primary else "#dceae8", activeforeground="white" if primary else "#142e38",
                font=("Segoe UI", 10, "bold"), relief="flat", padx=14, pady=10,
            )
            button.pack(side=LEFT, padx=(0, 7))
            self.buttons.append(button)

        self.progress = Progressbar(content, mode="indeterminate")
        self.progress.pack(fill=X, pady=(0, 10))
        Label(content, text="Registro de actividad", bg="#f3f6f7", fg="#344951", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.log = Text(content, bg="white", fg="#28444b", relief="flat", font=("Consolas", 10), height=9, wrap="word", state="disabled", padx=10, pady=10)
        self.log.pack(fill=BOTH, expand=True, pady=(6, 0))
        self.root.after(100, self.poll)

    def run(self, action: Callable[[LocalLauncher], object]) -> None:
        if self.busy:
            return
        self.busy = True
        self.status.configure(text="Operación en curso…")
        for button in self.buttons:
            button.configure(state="disabled")
        self.progress.start(10)

        def worker() -> None:
            try:
                launcher = LocalLauncher(installation_directory(), lambda line: self.events.put(("log", line)))
                result = action(launcher)
                self.events.put(("done", str(result) if result else "Operación completada."))
            except Exception as exc:
                self.events.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def poll(self) -> None:
        while True:
            try:
                kind, value = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "log":
                self.log.configure(state="normal")
                self.log.insert(END, value + "\n")
                self.log.see(END)
                self.log.configure(state="disabled")
            else:
                self.busy = False
                self.progress.stop()
                self.status.configure(text=value if kind == "done" else "La operación requiere atención.")
                for button in self.buttons:
                    button.configure(state="normal")
                if kind == "error":
                    messagebox.showerror("Nexo Logístico", value)
        self.root.after(100, self.poll)

    def close(self) -> None:
        if self.busy:
            messagebox.showinfo("Nexo Logístico", "Espera a que termine la operación antes de cerrar el lanzador.")
        else:
            self.root.destroy()


def main() -> int:
    configure_console()
    parser = argparse.ArgumentParser(description="Lanzador local de Nexo Logístico")
    parser.add_argument("action", nargs="?", choices=["start", "stop", "status", "open", "credentials"])
    parser.add_argument("--no-browser", action="store_true", help="Iniciar los servicios sin abrir el navegador")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args()
    if args.action is None:
        root = Tk()
        LauncherWindow(root)
        root.mainloop()
        return 0

    try:
        launcher = LocalLauncher(installation_directory(), print)
        if args.action == "start":
            launcher.start(open_browser=not args.no_browser)
        elif args.action == "stop":
            launcher.stop()
        elif args.action == "status":
            url = launcher.url()
            print(url if url else "Nexo Logístico no está en ejecución.")
            return 0 if url else 1
        elif args.action == "open":
            launcher.open_application()
        else:
            launcher.open_credentials()
        return 0
    except (LauncherError, OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
