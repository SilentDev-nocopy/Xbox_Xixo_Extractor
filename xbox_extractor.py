import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox
import subprocess
import threading
import os
import shutil



REPO_URL = "https://github.com/XboxDev/extract-xiso.git"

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


        self.extract_btn = tk.Button(
            root,
            text="Install + Extract",
            command=self.start,
            height=2
        )

        self.extract_btn.pack(
            pady=10
        )

        self.output = scrolledtext.ScrolledText(
            root
        )

        self.output.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 10)
        )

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
    def extract_iso(self, binary, iso_path, output_folder):

        self.log(
        "\n========================================\n"
        "            EXTRACTING ISO\n"
        "========================================\n"
    )

    iso_path = os.path.abspath(
        iso_path
    )

    output_folder = os.path.abspath(
        os.path.expanduser(
            output_folder
        )
    )

    # The selected folder is the parent folder.
    #
    # extract-xiso will automatically create a folder
    # based on the ISO name.
    #
    # Example:
    #
    # Selected folder:
    # /home/gyuri/Games/Xbox
    #
    # ISO:
    # Halo 2.iso
    #
    # Result:
    # /home/gyuri/Games/Xbox/Halo 2/
    #

    os.makedirs(
        output_folder,
        exist_ok=True
    )

    self.log(
        f"\nISO:\n"
        f"{iso_path}\n"
    )

    self.log(
        f"\nOutput folder:\n"
        f"{output_folder}\n"
    )

    self.log(
        "\nExtracting game files...\n"
    )

    # Run extract-xiso directly in the selected
    # parent folder.
    #
    # extract-xiso creates the game-name folder.
    self.run_command(
        [
            binary,
            "-x",
            iso_path
        ],
        cwd=output_folder
    )

    # Work out the folder extract-xiso created
    game_name = os.path.splitext(
        os.path.basename(
            iso_path
        )
    )[0]

    game_folder = os.path.join(
        output_folder,
        game_name
    )

    self.log(
        "\n========================================\n"
        "          EXTRACTION COMPLETE\n"
        "========================================\n"
    )

    self.log(
        f"\nGame extracted to:\n"
        f"{game_folder}\n"
    )

    # Open the extracted game folder
    if shutil.which("xdg-open"):

        if os.path.isdir(game_folder):

            subprocess.Popen([
                "xdg-open",
                game_folder
            ])
        else:

            # Fallback: open the selected output folder
            subprocess.Popen([
                "xdg-open",
                output_folder
            ])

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

    def install_extract_xiso(self):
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

        os.makedirs(
            APP_DIR,
            exist_ok=True
        )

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

        build_dir = os.path.join(
            REPO_DIR,
            "build"
        )

        os.makedirs(
            build_dir,
            exist_ok=True
        )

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

        if not os.path.isfile(BINARY):

            raise RuntimeError(
                "Build completed, but the "
                "extract-xiso binary was not found."
            )

        self.log(
            "\n✓ extract-xiso successfully built.\n"
        )

        return BINARY

    def worker(self):

        try:

            iso_path = self.root.after(
                0
            )

            iso_path = self.iso_entry.get().strip()
            output_folder = self.output_entry.get().strip()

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

            if not output_folder:

                raise RuntimeError(
                    "Please select an output folder."
                )

            os.makedirs(
                output_folder,
                exist_ok=True
            )

            binary = self.install_extract_xiso()

            self.extract_iso(
                binary,
                iso_path,
                output_folder
            )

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

    def start(self):

        if self.is_running:

            return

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

        threading.Thread(
            target=self.worker_with_paths,
            args=(
                iso_path,
                output_folder
            ),
            daemon=True
        ).start()

    def worker_with_paths(
        self,
        iso_path,
        output_folder
    ):

        try:

            if not os.path.isfile(
                iso_path
            ):

                raise RuntimeError(
                    "The selected ISO does not exist."
                )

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

            binary = self.install_extract_xiso()

            self.extract_iso(
                binary,
                iso_path,
                output_folder
            )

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


if __name__ == "__main__":

    root = tk.Tk()

    app = XboxExtractor(
        root
    )

    root.mainloop()