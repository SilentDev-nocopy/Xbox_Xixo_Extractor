#!/usr/bin/env python3

import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox
import subprocess
import threading
import os
import shutil


# =============================================================
# CONFIGURATION
# =============================================================

REPO_URL = "https://github.com/XboxDev/extract-xiso.git"

# Application data directory
APP_DIR = os.path.expanduser(
    "~/.local/share/xbox_extractor"
)

# Where extract-xiso source code will be stored
REPO_DIR = os.path.join(
    APP_DIR,
    "extract-xiso"
)

# Compiled extract-xiso binary
BINARY = os.path.join(
    REPO_DIR,
    "build",
    "extract-xiso"
)


# =============================================================
# MAIN APPLICATION
# =============================================================

class XboxExtractor:

    def __init__(self, root):

        self.root = root

        self.root.title(
            "Xbox ISO Extractor"
        )

        self.root.geometry(
            "900x650"
        )

        # Prevent multiple extractions at once
        self.is_running = False

        # =====================================================
        # ISO FILE
        # =====================================================

        iso_frame = tk.Frame(root)

        iso_frame.pack(
            fill="x",
            padx=10,
            pady=(10, 5)
        )

        tk.Label(
            iso_frame,
            text="ISO File:"
        ).pack(
            anchor="w"
        )

        iso_row = tk.Frame(
            iso_frame
        )

        iso_row.pack(
            fill="x",
            pady=(3, 0)
        )

        self.iso_entry = tk.Entry(
            iso_row
        )

        self.iso_entry.pack(
            side="left",
            fill="x",
            expand=True
        )

        self.browse_iso_btn = tk.Button(
            iso_row,
            text="Browse",
            command=self.browse_iso
        )

        self.browse_iso_btn.pack(
            side="left",
            padx=(5, 0)
        )

        # =====================================================
        # OUTPUT FOLDER
        # =====================================================

        output_frame = tk.Frame(root)

        output_frame.pack(
            fill="x",
            padx=10,
            pady=5
        )

        tk.Label(
            output_frame,
            text="Output Folder:"
        ).pack(
            anchor="w"
        )

        output_row = tk.Frame(
            output_frame
        )

        output_row.pack(
            fill="x",
            pady=(3, 0)
        )

        self.output_entry = tk.Entry(
            output_row
        )

        self.output_entry.pack(
            side="left",
            fill="x",
            expand=True
        )

        self.browse_output_btn = tk.Button(
            output_row,
            text="Browse",
            command=self.browse_output
        )

        self.browse_output_btn.pack(
            side="left",
            padx=(5, 0)
        )

        # =====================================================
        # EXTRACT BUTTON
        # =====================================================

        self.extract_btn = tk.Button(
            root,
            text="Install + Extract",
            command=self.start,
            height=2
        )

        self.extract_btn.pack(
            pady=10
        )

        # =====================================================
        # OUTPUT LOG
        # =====================================================

        self.output = scrolledtext.ScrolledText(
            root
        )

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

        # Tkinter widgets should normally be updated from
        # the main thread.
        self.root.after(
            0,
            self._write_log,
            text
        )

    def _write_log(self, text):

        self.output.insert(
            tk.END,
            text
        )

        self.output.see(
            tk.END
        )

    # =========================================================
    # BROWSE ISO
    # =========================================================

    def browse_iso(self):

        filename = filedialog.askopenfilename(
            title="Select Xbox ISO",
            filetypes=[
                (
                    "ISO Files",
                    "*.iso"
                ),
                (
                    "All Files",
                    "*.*"
                )
            ]
        )

        if filename:

            self.iso_entry.delete(
                0,
                tk.END
            )

            self.iso_entry.insert(
                0,
                filename
            )

    # =========================================================
    # BROWSE OUTPUT FOLDER
    # =========================================================

    def browse_output(self):

        folder = filedialog.askdirectory(
            title="Select Extraction Folder"
        )

        if folder:

            self.output_entry.delete(
                0,
                tk.END
            )

            self.output_entry.insert(
                0,
                folder
            )

    # =========================================================
    # RUN COMMAND
    # =========================================================

    def run_command(
        self,
        cmd,
        cwd=None
    ):

        command_string = " ".join(
            str(x)
            for x in cmd
        )

        self.log(
            f"\n$ {command_string}\n\n"
        )

        process = subprocess.Popen(
            [str(x) for x in cmd],
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1
        )

        for line in process.stdout:

            self.log(
                line
            )

        process.wait()

        if process.returncode != 0:

            raise RuntimeError(
                f"Command failed with exit code "
                f"{process.returncode}:\n"
                f"{command_string}"
            )

    # =========================================================
    # INSTALL / BUILD EXTRACT-XISO
    # =========================================================

    def install_extract_xiso(self):

        # Already built
        if os.path.isfile(BINARY):

            self.log(
                "\nextract-xiso is already installed.\n"
            )

            return BINARY

        self.log(
            "\n========================================\n"
            "       INSTALLING extract-xiso\n"
            "========================================\n"
        )

        # Create application directory
        os.makedirs(
            APP_DIR,
            exist_ok=True
        )

        # -----------------------------------------------------
        # Clone repository
        # -----------------------------------------------------

        if not os.path.isdir(REPO_DIR):

            self.log(
                "\nCloning extract-xiso repository...\n"
            )

            self.run_command([
                "git",
                "clone",
                REPO_URL,
                REPO_DIR
            ])

        else:

            self.log(
                "\nextract-xiso source already exists.\n"
            )

        # -----------------------------------------------------
        # Build directory
        # -----------------------------------------------------

        build_dir = os.path.join(
            REPO_DIR,
            "build"
        )

        os.makedirs(
            build_dir,
            exist_ok=True
        )

        # -----------------------------------------------------
        # CMake
        # -----------------------------------------------------

        self.log(
            "\nConfiguring with CMake...\n"
        )

        self.run_command(
            [
                "cmake",
                ".."
            ],
            cwd=build_dir
        )

        # -----------------------------------------------------
        # Make
        # -----------------------------------------------------

        self.log(
            "\nBuilding extract-xiso...\n"
        )

        self.run_command(
            [
                "make",
                "-j",
                str(
                    os.cpu_count() or 1
                )
            ],
            cwd=build_dir
        )

        # -----------------------------------------------------
        # Verify binary
        # -----------------------------------------------------

        if not os.path.isfile(BINARY):

            raise RuntimeError(
                "Build completed, but the "
                "extract-xiso binary was not found."
            )

        self.log(
            "\n✓ extract-xiso successfully built.\n"
        )

        return BINARY

    # =========================================================
    # EXTRACT ISO
    # =========================================================

    def extract_iso(
        self,
        binary,
        iso_path,
        output_folder
    ):

        self.log(
            "\n========================================\n"
            "            EXTRACTING ISO\n"
            "========================================\n"
        )

        # Convert paths to absolute paths
        iso_path = os.path.abspath(
            iso_path
        )

        output_folder = os.path.abspath(
            output_folder
        )

        # -----------------------------------------------------
        # Get game name from ISO filename
        # -----------------------------------------------------
        #
        # Example:
        #
        # Halo 2.iso
        #
        # becomes:
        #
        # Halo 2
        #

        game_name = os.path.splitext(
            os.path.basename(
                iso_path
            )
        )[0]

        # -----------------------------------------------------
        # Create game folder
        # -----------------------------------------------------
        #
        # Selected folder:
        #
        # /Games/Xbox
        #
        # Game folder:
        #
        # /Games/Xbox/Halo 2
        #

        game_folder = os.path.join(
            output_folder,
            game_name
        )

        os.makedirs(
            game_folder,
            exist_ok=True
        )

        # -----------------------------------------------------
        # Display information
        # -----------------------------------------------------

        self.log(
            f"\nISO:\n"
            f"{iso_path}\n"
        )

        self.log(
            f"\nSelected output folder:\n"
            f"{output_folder}\n"
        )

        self.log(
            f"\nGame folder:\n"
            f"{game_folder}\n"
        )

        self.log(
            "\nExtracting game files...\n"
        )

        # -----------------------------------------------------
        # Run extract-xiso
        # -----------------------------------------------------
        #
        # The working directory is the automatically-created
        # game folder.
        #
        # Therefore extract-xiso places the extracted files
        # directly inside:
        #
        # selected_folder/game_name/
        #

        self.run_command(
            [
                binary,
                "-x",
                iso_path
            ],
            cwd=game_folder
        )

        # -----------------------------------------------------
        # Finished
        # -----------------------------------------------------

        self.log(
            "\n========================================\n"
            "          EXTRACTION COMPLETE\n"
            "========================================\n"
        )

        self.log(
            f"\nGame extracted to:\n"
            f"{game_folder}\n"
        )

        # -----------------------------------------------------
        # Open game folder
        # -----------------------------------------------------

        if shutil.which(
            "xdg-open"
        ):

            subprocess.Popen([
                "xdg-open",
                game_folder
            ])

    # =========================================================
    # WORKER
    # =========================================================

    def worker(self):

        try:

            # -------------------------------------------------
            # Read GUI values
            # -------------------------------------------------

            iso_path = self.root.after(
                0
            )

            # Since Tkinter StringVars are not being used,
            # read the entries before starting the worker.
            iso_path = self.iso_entry.get().strip()
            output_folder = self.output_entry.get().strip()

            # -------------------------------------------------
            # Validate ISO
            # -------------------------------------------------

            if not iso_path:

                raise RuntimeError(
                    "Please select an ISO first."
                )

            if not os.path.isfile(
                iso_path
            ):

                raise RuntimeError(
                    "The selected ISO does not exist."
                )

            # -------------------------------------------------
            # Validate output folder
            # -------------------------------------------------

            if not output_folder:

                raise RuntimeError(
                    "Please select an output folder."
                )

            # Create the selected output folder if needed
            os.makedirs(
                output_folder,
                exist_ok=True
            )

            # -------------------------------------------------
            # Install extract-xiso
            # -------------------------------------------------

            binary = self.install_extract_xiso()

            # -------------------------------------------------
            # Extract
            # -------------------------------------------------

            self.extract_iso(
                binary,
                iso_path,
                output_folder
            )

            # -------------------------------------------------
            # Finished message
            # -------------------------------------------------

            self.root.after(
                0,
                lambda: messagebox.showinfo(
                    "Finished",
                    "Xbox ISO extraction completed!"
                )
            )

        except Exception as e:

            self.log(
                f"\n\n========================================\n"
                f"                  ERROR\n"
                f"========================================\n"
                f"\n{e}\n"
            )

            self.root.after(
                0,
                lambda: messagebox.showerror(
                    "Error",
                    str(e)
                )
            )

        finally:

            self.root.after(
                0,
                self.set_idle
            )

    # =========================================================
    # ENABLE GUI
    # =========================================================

    def set_idle(self):

        self.is_running = False

        self.extract_btn.config(
            state=tk.NORMAL
        )

        self.browse_iso_btn.config(
            state=tk.NORMAL
        )

        self.browse_output_btn.config(
            state=tk.NORMAL
        )

    # =========================================================
    # DISABLE GUI
    # =========================================================

    def set_running(self):

        self.is_running = True

        self.extract_btn.config(
            state=tk.DISABLED
        )

        self.browse_iso_btn.config(
            state=tk.DISABLED
        )

        self.browse_output_btn.config(
            state=tk.DISABLED
        )

    # =========================================================
    # START EXTRACTION
    # =========================================================

    def start(self):

        if self.is_running:

            return

        # Read values now, while we're still on the
        # Tkinter main thread.
        iso_path = self.iso_entry.get().strip()
        output_folder = self.output_entry.get().strip()

        if not iso_path:

            messagebox.showerror(
                "Error",
                "Please select an ISO first."
            )

            return

        if not output_folder:

            messagebox.showerror(
                "Error",
                "Please select an output folder."
            )

            return

        self.set_running()

        # Pass the values to the worker so it doesn't have
        # to access Tkinter widgets from another thread.
        threading.Thread(
            target=self.worker_with_paths,
            args=(
                iso_path,
                output_folder
            ),
            daemon=True
        ).start()

    # =========================================================
    # WORKER WITH PATHS
    # =========================================================

    def worker_with_paths(
        self,
        iso_path,
        output_folder
    ):

        try:

            # Validate ISO
            if not os.path.isfile(
                iso_path
            ):

                raise RuntimeError(
                    "The selected ISO does not exist."
                )

            # Validate output folder
            if not output_folder:

                raise RuntimeError(
                    "Please select an output folder."
                )

            output_folder = os.path.abspath(
                os.path.expanduser(
                    output_folder
                )
            )

            os.makedirs(
                output_folder,
                exist_ok=True
            )

            # Install/build extract-xiso
            binary = self.install_extract_xiso()

            # Extract
            self.extract_iso(
                binary,
                iso_path,
                output_folder
            )

            # Success message
            self.root.after(
                0,
                lambda: messagebox.showinfo(
                    "Finished",
                    "Xbox ISO extraction completed!"
                )
            )

        except Exception as e:

            self.log(
                f"\n\n========================================\n"
                f"                  ERROR\n"
                f"========================================\n"
                f"\n{e}\n"
            )

            self.root.after(
                0,
                lambda: messagebox.showerror(
                    "Error",
                    str(e)
                )
            )

        finally:

            self.root.after(
                0,
                self.set_idle
            )


# =============================================================
# START GUI
# =============================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = XboxExtractor(
        root
    )

    root.mainloop()

