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

# Keep everything belonging to the application next to
# xbox_extractor.py.
APP_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

REPO_DIR = os.path.join(
    APP_DIR,
    "extract-xiso"
)

BINARY = os.path.join(
    REPO_DIR,
    "build",
    "extract-xiso"
)


# =============================================================
# APPLICATION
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
        # LOG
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

        if process.stdout:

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

        # Make sure application directory exists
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
        # Verify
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

        iso_path = os.path.abspath(
            os.path.expanduser(
                iso_path
            )
        )

        output_folder = os.path.abspath(
            os.path.expanduser(
                output_folder
            )
        )

        # Make sure the selected parent folder exists.
        os.makedirs(
            output_folder,
            exist_ok=True
        )

        # -----------------------------------------------------
        # Game name
        # -----------------------------------------------------
        #
        # Example:
        #
        # Halo 2.iso
        #
        # Game name:
        #
        # Halo 2
        #

        game_name = os.path.splitext(
            os.path.basename(
                iso_path
            )
        )[0]

        game_folder = os.path.join(
            output_folder,
            game_name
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
            f"\nExpected game folder:\n"
            f"{game_folder}\n"
        )

        self.log(
            "\nExtracting game files...\n"
        )

        # -----------------------------------------------------
        # IMPORTANT
        # -----------------------------------------------------
        #
        # We DO NOT create game_folder here.
        #
        # extract-xiso creates the folder itself.
        #
        # Working directory:
        #
        #     selected_folder/
        #
        # Result:
        #
        #     selected_folder/
        #         Game Name/
        #             extracted files
        #

        self.run_command(
            [
                binary,
                "-x",
                iso_path
            ],
            cwd=output_folder
        )

        # -----------------------------------------------------
        # Check result
        # -----------------------------------------------------

        if os.path.isdir(game_folder):

            self.log(
                "\n========================================\n"
                "          EXTRACTION COMPLETE\n"
                "========================================\n"
            )

            self.log(
                f"\nGame extracted to:\n"
                f"{game_folder}\n"
            )

            # Open extracted game folder
            if shutil.which(
                "xdg-open"
            ):

                subprocess.Popen([
                    "xdg-open",
                    game_folder
                ])

        else:

            self.log(
                "\n========================================\n"
                "      EXTRACTION FINISHED\n"
                "========================================\n"
            )

            self.log(
                "\nThe extraction command finished, "
                "but the expected game folder was "
                "not found.\n"
            )

            self.log(
                f"\nExpected:\n"
                f"{game_folder}\n"
            )

            # Open parent folder instead
            if shutil.which(
                "xdg-open"
            ):

                subprocess.Popen([
                    "xdg-open",
                    output_folder
                ])

    # =========================================================
    # SET GUI IDLE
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
    # SET GUI RUNNING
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
    # START
    # =========================================================

    def start(self):

        if self.is_running:

            return

        # Read GUI values while on the Tkinter
        # main thread.

        iso_path = self.iso_entry.get().strip()
        output_folder = self.output_entry.get().strip()

        # -----------------------------------------------------
        # Validate ISO
        # -----------------------------------------------------

        if not iso_path:

            messagebox.showerror(
                "Error",
                "Please select an ISO first."
            )

            return

        if not os.path.isfile(
            os.path.expanduser(
                iso_path
            )
        ):

            messagebox.showerror(
                "Error",
                "The selected ISO does not exist."
            )

            return

        # -----------------------------------------------------
        # Validate output folder
        # -----------------------------------------------------

        if not output_folder:

            messagebox.showerror(
                "Error",
                "Please select an output folder."
            )

            return

        # -----------------------------------------------------
        # Disable GUI
        # -----------------------------------------------------

        self.set_running()

        # -----------------------------------------------------
        # Run extraction in background
        # -----------------------------------------------------

        threading.Thread(
            target=self.worker,
            args=(
                iso_path,
                output_folder
            ),
            daemon=True
        ).start()

    # =========================================================
    # WORKER
    # =========================================================

    def worker(
        self,
        iso_path,
        output_folder
    ):

        try:

            iso_path = os.path.abspath(
                os.path.expanduser(
                    iso_path
                )
            )

            output_folder = os.path.abspath(
                os.path.expanduser(
                    output_folder
                )
            )

            # -------------------------------------------------
            # Create output directory if necessary
            # -------------------------------------------------

            os.makedirs(
                output_folder,
                exist_ok=True
            )

            # -------------------------------------------------
            # Install/build extract-xiso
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
            # Success message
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
                "\n========================================\n"
                "                  ERROR\n"
                "========================================\n"
                f"\n{e}\n"
            )

            self.root.after(
                0,
                lambda error=e: messagebox.showerror(
                    "Error",
                    str(error)
                )
            )

        finally:

            self.root.after(
                0,
                self.set_idle
            )


# =============================================================
# START APPLICATION
# =============================================================

if __name__ == "__main__":

    root = tk.Tk()

    app = XboxExtractor(
        root
    )

    root.mainloop()