#!/usr/bin/env python3

import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox
import subprocess
import threading
import os

REPO_URL = "https://github.com/XboxDev/extract-xiso.git"

# Keep extract-xiso inside the application's own directory
APP_DIR = os.path.expanduser("~/.local/share/xbox_extractor")
REPO_DIR = os.path.join(APP_DIR, "extract-xiso")
BINARY = os.path.join(REPO_DIR, "build", "extract-xiso")


class XboxExtractor:

    def __init__(self, root):
        self.root = root
        self.root.title("Xbox ISO Extractor")
        self.root.geometry("900x650")

        # =========================
        # ISO FILE
        # =========================

        iso_frame = tk.Frame(root)
        iso_frame.pack(fill="x", padx=10, pady=(10, 5))

        tk.Label(
            iso_frame,
            text="ISO File:"
        ).pack(anchor="w")

        iso_row = tk.Frame(iso_frame)
        iso_row.pack(fill="x", pady=(3, 0))

        self.iso_entry = tk.Entry(iso_row)
        self.iso_entry.pack(
            side="left",
            fill="x",
            expand=True
        )

        browse_iso_btn = tk.Button(
            iso_row,
            text="Browse",
            command=self.browse_iso
        )
        browse_iso_btn.pack(side="left", padx=(5, 0))

        # =========================
        # OUTPUT FOLDER
        # =========================

        output_frame = tk.Frame(root)
        output_frame.pack(fill="x", padx=10, pady=5)

        tk.Label(
            output_frame,
            text="Output Folder:"
        ).pack(anchor="w")

        output_row = tk.Frame(output_frame)
        output_row.pack(fill="x", pady=(3, 0))

        self.output_entry = tk.Entry(output_row)
        self.output_entry.pack(
            side="left",
            fill="x",
            expand=True
        )

        browse_output_btn = tk.Button(
            output_row,
            text="Browse",
            command=self.browse_output
        )
        browse_output_btn.pack(side="left", padx=(5, 0))

        # =========================
        # EXTRACT BUTTON
        # =========================

        extract_btn = tk.Button(
            root,
            text="Install + Extract",
            command=self.start,
            height=2
        )
        extract_btn.pack(pady=10)

        # =========================
        # OUTPUT LOG
        # =========================

        self.output = scrolledtext.ScrolledText(root)
        self.output.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 10)
        )

    # =========================================================
    # LOGGING
    # =========================================================

    def log(self, text):
        self.output.insert(tk.END, text)
        self.output.see(tk.END)
        self.root.update_idletasks()

    # =========================================================
    # BROWSE ISO
    # =========================================================

    def browse_iso(self):

        filename = filedialog.askopenfilename(
            title="Select Xbox ISO",
            filetypes=[
                ("ISO Files", "*.iso"),
                ("All Files", "*.*")
            ]
        )

        if filename:
            self.iso_entry.delete(0, tk.END)
            self.iso_entry.insert(0, filename)

    # =========================================================
    # BROWSE OUTPUT FOLDER
    # =========================================================

    def browse_output(self):

        folder = filedialog.askdirectory(
            title="Select Extraction Folder"
        )

        if folder:
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, folder)

    # =========================================================
    # RUN COMMAND
    # =========================================================

    def run_command(self, cmd, cwd=None):

        self.log(
            f"\n$ {' '.join(cmd)}\n\n"
        )

        process = subprocess.Popen(
            cmd,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True
        )

        for line in process.stdout:
            self.log(line)

        process.wait()

        if process.returncode != 0:
            raise RuntimeError(
                f"Command failed:\n{' '.join(cmd)}"
            )

    # =========================================================
    # INSTALL / BUILD EXTRACT-XISO
    # =========================================================

    def install_extract_xiso(self):

        if os.path.exists(BINARY):

            self.log(
                "\nextract-xiso already installed.\n"
            )

            return BINARY

        self.log(
            "\n=== INSTALLING extract-xiso ===\n"
        )

        os.makedirs(APP_DIR, exist_ok=True)

        # Clone repository
        if not os.path.exists(REPO_DIR):

            self.run_command([
                "git",
                "clone",
                REPO_URL,
                REPO_DIR
            ])

        # Build directory
        build_dir = os.path.join(
            REPO_DIR,
            "build"
        )

        os.makedirs(
            build_dir,
            exist_ok=True
        )

        # CMake
        self.run_command(
            ["cmake", ".."],
            cwd=build_dir
        )

        # Make
        self.run_command(
            [
                "make",
                "-j",
                str(os.cpu_count() or 1)
            ],
            cwd=build_dir
        )

        if not os.path.exists(BINARY):

            raise RuntimeError(
                "Build completed but "
                "extract-xiso was not found."
            )

        return BINARY

    # =========================================================
    # EXTRACT ISO
    # =========================================================

    def extract_iso(self, binary, iso_path, output_folder):

        self.log(
            "\n=== EXTRACTING ISO ===\n"
        )

        iso_path = os.path.abspath(
            iso_path
        )

        output_folder = os.path.abspath(
            output_folder
        )

        os.makedirs(
            output_folder,
            exist_ok=True
        )

        self.log(
            f"\nISO:\n{iso_path}\n"
        )

        self.log(
            f"\nOutput folder:\n{output_folder}\n"
        )

        # Run extract-xiso directly in the
        # folder selected by the user.
        self.run_command(
            [
                binary,
                "-x",
                iso_path
            ],
            cwd=output_folder
        )

        self.log(
            "\n=== DONE ===\n"
        )

        self.log(
            f"\nExtracted files are located in:\n"
            f"{output_folder}\n"
        )

        # Open the selected folder
        if shutil_which("xdg-open"):

            subprocess.Popen([
                "xdg-open",
                output_folder
            ])

    # =========================================================
    # WORKER THREAD
    # =========================================================

    def worker(self):

        try:

            iso_path = self.iso_entry.get().strip()
            output_folder = self.output_entry.get().strip()

            if not iso_path:

                raise RuntimeError(
                    "Please select an ISO first."
                )

            if not output_folder:

                raise RuntimeError(
                    "Please select an output folder."
                )

            if not os.path.isfile(iso_path):

                raise RuntimeError(
                    "The selected ISO does not exist."
                )

            binary = self.install_extract_xiso()

            self.extract_iso(
                binary,
                iso_path,
                output_folder
            )

            messagebox.showinfo(
                "Finished",
                "Extraction completed!"
            )

        except Exception as e:

            self.log(
                f"\n\nERROR:\n{e}\n"
            )

            messagebox.showerror(
                "Error",
                str(e)
            )

    # =========================================================
    # START
    # =========================================================

    def start(self):

        threading.Thread(
            target=self.worker,
            daemon=True
        ).start()


def shutil_which(command):

    import shutil

    return shutil.which(command)


# =============================================================
# START GUI
# =============================================================

root = tk.Tk()

app = XboxExtractor(root)

root.mainloop()
```
