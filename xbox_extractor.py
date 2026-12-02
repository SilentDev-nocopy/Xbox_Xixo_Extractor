"""Tkinter GUI for Xbox_Xixo_Extractor."""

from __future__ import annotations

import os
import queue
import shutil
import threading
import tkinter as tk
from collections import Counter
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from xbox_core import BINARY, Processor, Result


class XboxExtractorApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Xbox ISO Extractor")
        self.root.geometry("980x760")

        self.inputs: list[Path] = []
        self.is_running = False
        self.messages: queue.Queue[tuple[str, object]] = queue.Queue()

        self._build_ui()
        self._check_environment()
        self.root.after(100, self._poll_messages)

    # -- UI -----------------------------------------------------------------

    def _build_ui(self) -> None:
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        input_frame = ttk.LabelFrame(
            main, text="Input folders / archives", padding=8
        )
        input_frame.pack(fill="x")

        list_frame = ttk.Frame(input_frame)
        list_frame.pack(fill="x")

        self.input_list = tk.Listbox(
            list_frame, height=7, selectmode=tk.EXTENDED, activestyle="none"
        )
        scrollbar = ttk.Scrollbar(
            list_frame, orient="vertical", command=self.input_list.yview
        )
        self.input_list.configure(yscrollcommand=scrollbar.set)
        self.input_list.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        input_buttons = ttk.Frame(input_frame)
        input_buttons.pack(fill="x", pady=(6, 0))

        self.add_folder_button = ttk.Button(
            input_buttons, text="Add Folder", command=self.add_folder
        )
        self.add_folder_button.pack(side="left")
        self.add_archive_button = ttk.Button(
            input_buttons, text="Add Archive", command=self.add_archive
        )
        self.add_archive_button.pack(side="left", padx=(6, 0))
        self.remove_button = ttk.Button(
            input_buttons, text="Remove Selected", command=self.remove_selected
        )
        self.remove_button.pack(side="left", padx=(6, 0))
        self.clear_button = ttk.Button(
            input_buttons, text="Clear", command=self.clear_inputs
        )
        self.clear_button.pack(side="left", padx=(6, 0))

        output_frame = ttk.LabelFrame(
            main, text="Output folder (required)", padding=8
        )
        output_frame.pack(fill="x", pady=(8, 0))

        self.output_var = tk.StringVar()
        self.output_entry = ttk.Entry(output_frame, textvariable=self.output_var)
        self.output_entry.pack(side="left", fill="x", expand=True)
        self.browse_output_button = ttk.Button(
            output_frame, text="Browse", command=self.browse_output
        )
        self.browse_output_button.pack(side="left", padx=(6, 0))

        self.start_button = ttk.Button(main, text="Start", command=self.start)
        self.start_button.pack(pady=10)

        self.progress = ttk.Progressbar(main, mode="determinate", maximum=1, value=0)
        self.progress.pack(fill="x")

        self.status_var = tk.StringVar(value="Ready.")
        self.status_label = ttk.Label(
            main, textvariable=self.status_var, anchor="w"
        )
        self.status_label.pack(fill="x", pady=(4, 0))

        self.log_widget = scrolledtext.ScrolledText(
            main, height=18, wrap="word", font=("TkFixedFont", 10)
        )
        self.log_widget.pack(fill="both", expand=True, pady=(8, 0))
        self.log_widget.configure(state="disabled")

    def _check_environment(self) -> None:
        problems: list[str] = []

        if not BINARY.is_file():
            problems.append(
                f"extract-xiso is not built ({BINARY}). Run ./install.sh first."
            )
        elif not os.access(BINARY, os.X_OK):
            problems.append(f"extract-xiso is not executable ({BINARY}).")

        for tool in ("zip", "unzip"):
            if not shutil.which(tool):
                problems.append(f"missing command: {tool}")

        if not any(
            shutil.which(tool) for tool in ("bsdtar", "unrar", "7z", "7za")
        ):
            problems.append("missing archive extractor: install bsdtar, unrar or 7z")

        if problems:
            for problem in problems:
                self.log(f"WARNING: {problem}")
            self.status("Missing dependencies - see log.")
        else:
            self.log(f"Ready. Using {BINARY}")

    # -- input list ---------------------------------------------------------

    def add_folder(self) -> None:
        if self.is_running:
            return
        folder = filedialog.askdirectory(
            title="Select a folder containing an archive or ISO"
        )
        if folder:
            self._add_inputs([Path(folder)])

    def add_archive(self) -> None:
        if self.is_running:
            return
        selected = filedialog.askopenfilenames(
            title="Select archives",
            filetypes=[
                ("Archives", "*.zip *.rar *.7z"),
                ("ZIP files", "*.zip"),
                ("RAR files", "*.rar"),
                ("7z files", "*.7z"),
                ("All files", "*.*"),
            ],
        )
        if selected:
            self._add_inputs([Path(path) for path in selected])

    def _add_inputs(self, paths: list[Path]) -> None:
        existing = {path.resolve() for path in self.inputs}
        for path in paths:
            path = path.expanduser().resolve()
            if path in existing:
                continue
            self.inputs.append(path)
            existing.add(path)
            self.input_list.insert(tk.END, str(path))
        self.status(f"{len(self.inputs)} item(s) selected.")

    def remove_selected(self) -> None:
        if self.is_running:
            return
        selection = list(self.input_list.curselection())
        for index in reversed(selection):
            self.input_list.delete(index)
            del self.inputs[index]
        self.status(f"{len(self.inputs)} item(s) selected.")

    def clear_inputs(self) -> None:
        if self.is_running:
            return
        self.inputs.clear()
        self.input_list.delete(0, tk.END)
        self.status("Input list cleared.")

    def browse_output(self) -> None:
        if self.is_running:
            return
        folder = filedialog.askdirectory(title="Select output folder")
        if folder:
            self.output_var.set(folder)

    # -- running ------------------------------------------------------------

    def start(self) -> None:
        if self.is_running:
            return

        if not self.inputs:
            messagebox.showerror("Error", "Add at least one folder or archive.")
            return

        output_text = self.output_var.get().strip()
        if not output_text:
            messagebox.showerror("Error", "Select an output folder.")
            return

        output_root = Path(output_text).expanduser()
        if not output_root.is_dir():
            messagebox.showerror(
                "Error", "The selected output folder does not exist."
            )
            return

        if not BINARY.is_file():
            messagebox.showerror(
                "Error",
                "extract-xiso is not built.\n\n"
                f"Expected binary:\n{BINARY}\n\n"
                "Run ./install.sh in the project folder first.",
            )
            return

        missing = [tool for tool in ("zip", "unzip") if not shutil.which(tool)]
        if missing:
            messagebox.showerror(
                "Error",
                "Missing required command(s): " + ", ".join(missing),
            )
            return

        self.is_running = True
        self._set_controls_running(True)
        self.progress.configure(maximum=max(1, len(self.inputs)), value=0)
        self._clear_log()
        self.log("Starting...")

        inputs = list(self.inputs)
        threading.Thread(
            target=self._worker,
            args=(inputs, output_root),
            daemon=True,
        ).start()

    def _worker(self, inputs: list[Path], output_root: Path) -> None:
        results: list[Result] = []

        try:
            processor = Processor(output_root, log=self.log, status=self.status)
            total = len(inputs)
            for index, item in enumerate(inputs, start=1):
                self.status(f"Processing {index}/{total}: {item.name}")
                self.log("")
                self.log(f"########## [{index}/{total}] {item} ##########")
                results.extend(processor.process_item(item))
                self.set_progress(index)
        except Exception as error:  # pragma: no cover - safety net
            self.log(f"FATAL: {error}")
            results.append(Result(Path("<worker>"), "failed", str(error)))
        finally:
            self.messages.put(("done", results))

    def _finish(self, results: list[Result]) -> None:
        self.is_running = False
        self._set_controls_running(False)

        counts = Counter(result.status for result in results)
        summary = (
            f"Successful: {counts['success']}\n"
            f"Skipped: {counts['skipped']}\n"
            f"Failed: {counts['failed']}"
        )

        self.log("")
        self.log("=== Finished ===")
        self.log(summary)
        self.status(
            f"Done: {counts['success']} successful, "
            f"{counts['skipped']} skipped, {counts['failed']} failed."
        )

        if counts["failed"]:
            messagebox.showwarning("Finished with errors", summary)
        else:
            messagebox.showinfo("Finished", summary)

    def _set_controls_running(self, running: bool) -> None:
        state = "disabled" if running else "normal"
        for button in (
            self.add_folder_button,
            self.add_archive_button,
            self.remove_button,
            self.clear_button,
            self.browse_output_button,
            self.start_button,
        ):
            button.configure(state=state)

        self.output_entry.configure(state=state)
        self.input_list.configure(state=tk.DISABLED if running else tk.NORMAL)
        self.start_button.configure(text="Running..." if running else "Start")

    # -- log / status -------------------------------------------------------

    def log(self, text: str) -> None:
        """Thread-safe log write."""

        self.messages.put(("log", str(text)))

    def status(self, text: str) -> None:
        """Thread-safe status write."""

        self.messages.put(("status", text))

    def set_progress(self, value: float) -> None:
        self.messages.put(("progress", value))

    def _poll_messages(self) -> None:
        try:
            while True:
                kind, payload = self.messages.get_nowait()
                if kind == "log":
                    self._append_log(str(payload))
                elif kind == "status":
                    self.status_var.set(str(payload))
                elif kind == "progress":
                    self.progress.configure(value=payload)
                elif kind == "done":
                    self._finish(payload)  # type: ignore[arg-type]
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self._poll_messages)

    def _append_log(self, text: str) -> None:
        self.log_widget.configure(state="normal")
        self.log_widget.insert(tk.END, text)
        if not text.endswith("\n"):
            self.log_widget.insert(tk.END, "\n")
        self.log_widget.see(tk.END)
        self.log_widget.configure(state="disabled")

    def _clear_log(self) -> None:
        self.log_widget.configure(state="normal")
        self.log_widget.delete("1.0", tk.END)
        self.log_widget.configure(state="disabled")

    # -- shutdown -----------------------------------------------------------

    def on_close(self) -> None:
        if self.is_running:
            if not messagebox.askyesno(
                "Exit",
                "A process is still running. Exit anyway?\n\n"
                "The current extraction may continue in the background.",
            ):
                return
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    app = XboxExtractorApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()


if __name__ == "__main__":
    main()
