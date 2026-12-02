"""Core logic for Xbox_Xixo_Extractor.

The GUI lives in xbox_extractor.py; everything that can be tested without
Tkinter lives here.
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, Sequence

APP_DIR = Path(__file__).resolve().parent
VENDOR_DIR = APP_DIR / "vendor" / "extract-xiso"
BINARY = VENDOR_DIR / "build" / "extract-xiso"

ARCHIVE_SUFFIXES = {".zip", ".rar", ".7z"}
TEMP_PREFIX = ".xbox_extractor_tmp_"

LogFn = Callable[[str], None]
StatusFn = Callable[[str], None]


class ProcessingError(Exception):
    """A recoverable error while processing one item."""


@dataclass(frozen=True)
class Result:
    item: Path
    status: str  # "success" | "skipped" | "failed"
    message: str = ""


# ---------------------------------------------------------------------------
# Naming
# ---------------------------------------------------------------------------

_ILLEGAL_NAME_CHARS = re.compile(r'[<>:"/\\|?*]')


def clean_game_name(name: str) -> str:
    """Turn an ISO stem into a safe folder/ZIP name.

    Removes ``(axekin.com)``, collapses whitespace, strips characters that
    are illegal on exFAT/Windows filesystems and falls back to ``XboxGame``
    when nothing useful is left.
    """

    name = re.sub(r"\(\s*axekin\.com\s*\)", "", name, flags=re.IGNORECASE)
    name = _ILLEGAL_NAME_CHARS.sub("-", name)
    name = re.sub(r"\s+", " ", name).strip()
    name = name.rstrip(" .")
    if not name or name in {".", ".."}:
        return "XboxGame"
    return name


# ---------------------------------------------------------------------------
# Finding files
# ---------------------------------------------------------------------------

_PART_RAR_RE = re.compile(r"\.part(\d+)\.rar$", re.IGNORECASE)
_RAR_VOLUME_RE = re.compile(r"\.r\d{2,3}$", re.IGNORECASE)


def is_secondary_rar_part(name: str) -> bool:
    """True for parts that are not the first volume of a multi-part RAR."""

    match = _PART_RAR_RE.search(name)
    if match:
        return int(match.group(1)) != 1
    return bool(_RAR_VOLUME_RE.search(name))


def _is_relative_to(path: Path, base: Path) -> bool:
    try:
        path.relative_to(base)
        return True
    except ValueError:
        return False


def _walk_files(root: Path, excludes: Sequence[Path] = ()) -> Iterator[Path]:
    root = Path(root).expanduser().resolve()
    excluded = tuple(Path(path).expanduser().resolve() for path in excludes)

    for dirpath, dirnames, filenames in os.walk(root):
        current = Path(dirpath)
        dirnames[:] = [
            dirname
            for dirname in dirnames
            if dirname != ".git"
            and not dirname.startswith(TEMP_PREFIX)
            and not any(
                _is_relative_to(current / dirname, excluded_path)
                for excluded_path in excluded
            )
        ]
        for filename in filenames:
            path = current / filename
            if any(_is_relative_to(path, excluded_path) for excluded_path in excluded):
                continue
            yield path


def find_isos(root: Path, excludes: Sequence[Path] = ()) -> list[Path]:
    return sorted(
        path for path in _walk_files(root, excludes) if path.suffix.lower() == ".iso"
    )


def find_archives(root: Path, excludes: Sequence[Path] = ()) -> list[Path]:
    archives: list[Path] = []
    for path in _walk_files(root, excludes):
        suffix = path.suffix.lower()
        if suffix not in ARCHIVE_SUFFIXES:
            continue
        if suffix == ".rar" and is_secondary_rar_part(path.name):
            continue
        archives.append(path)
    return sorted(archives)


def archive_contains_iso(path: Path) -> bool:
    """Best-effort check whether an archive contains an ``.iso`` member.

    Used when scanning a folder so that already finished output ZIPs (which
    contain game files, not ISOs) are not treated as input archives again.
    If the archive cannot be inspected, we return True and let extraction
    decide.
    """

    path = Path(path)
    suffix = path.suffix.lower()
    command: list[str] | None = None

    if suffix == ".zip" and shutil.which("unzip"):
        command = ["unzip", "-Z1", str(path)]
    elif shutil.which("bsdtar"):
        command = ["bsdtar", "-tf", str(path)]

    if command is None:
        return True

    try:
        completed = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            errors="replace",
            timeout=300,
        )
    except (OSError, subprocess.TimeoutExpired):
        return True

    if completed.returncode != 0:
        return True

    return any(
        line.rstrip().lower().endswith(".iso")
        for line in completed.stdout.splitlines()
    )


# ---------------------------------------------------------------------------
# Running commands with live output
# ---------------------------------------------------------------------------


def stream_process(
    command: Sequence[object],
    cwd: Path | str | None = None,
    on_line: LogFn | None = None,
    on_progress: LogFn | None = None,
    env: dict[str, str] | None = None,
) -> int:
    """Run a command and stream its output.

    ``on_line`` receives normal (newline-terminated) output, while
    ``on_progress`` receives carriage-return terminated progress lines.
    """

    arguments = [str(argument) for argument in command]
    if on_line:
        on_line("$ " + " ".join(shlex.quote(argument) for argument in arguments))

    process = subprocess.Popen(
        arguments,
        cwd=str(cwd) if cwd is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=0,
        env=env,
    )

    if process.stdout is None:
        raise ProcessingError(f"Could not capture output of {arguments[0]}.")

    descriptor = process.stdout.fileno()
    buffer = b""

    try:
        while True:
            chunk = os.read(descriptor, 8192)
            if not chunk:
                break
            buffer += chunk

            while True:
                match = re.search(rb"[\r\n]", buffer)
                if match is None:
                    break

                line = buffer[: match.start()].decode("utf-8", "replace")
                separator = buffer[match.start() : match.start() + 1]
                buffer = buffer[match.end() :]

                if separator == b"\r":
                    if on_progress and line.strip():
                        on_progress(line)
                elif on_line:
                    on_line(line)

        if buffer:
            if on_line:
                on_line(buffer.decode("utf-8", "replace"))
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        else:
            process.wait()
        if process.stdout is not None:
            process.stdout.close()

    return process.returncode


def extract_archive(
    archive: Path,
    destination: Path,
    log: LogFn = print,
    status: StatusFn | None = None,
) -> None:
    """Extract a ZIP/RAR/7z archive into ``destination``."""

    archive = Path(archive)
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    status = status or (lambda _text: None)

    suffix = archive.suffix.lower()
    candidates: list[tuple[list[str], Path | None]] = []

    if suffix == ".zip":
        if shutil.which("unzip"):
            candidates.append(
                (
                    ["unzip", "-o", "-q", str(archive), "-d", str(destination)],
                    None,
                )
            )
        if shutil.which("bsdtar"):
            candidates.append(
                (["bsdtar", "-xf", str(archive), "-C", str(destination)], None)
            )
    elif suffix == ".rar":
        if shutil.which("bsdtar"):
            candidates.append(
                (["bsdtar", "-xf", str(archive), "-C", str(destination)], None)
            )
        if shutil.which("unrar"):
            candidates.append((["unrar", "x", "-o+", "-y", str(archive)], destination))
        if shutil.which("7z"):
            candidates.append(
                (["7z", "x", "-y", f"-o{destination}", str(archive)], None)
            )
    elif suffix == ".7z":
        if shutil.which("7z"):
            candidates.append(
                (["7z", "x", "-y", f"-o{destination}", str(archive)], None)
            )
        if shutil.which("bsdtar"):
            candidates.append(
                (["bsdtar", "-xf", str(archive), "-C", str(destination)], None)
            )
    else:
        raise ProcessingError(f"Unsupported archive type: {archive.suffix or archive.name}")

    if not candidates:
        raise ProcessingError(
            f"No extraction tool found for {archive.suffix}. "
            "Install bsdtar (libarchive), unrar or 7z."
        )

    errors: list[str] = []
    for command, command_cwd in candidates:
        status(f"Extracting archive: {archive.name}")
        log(f"Extracting archive: {archive}")
        return_code = stream_process(
            command, cwd=command_cwd, on_line=log, on_progress=status
        )
        if return_code == 0:
            return
        errors.append(f"{command[0]} exited with code {return_code}")
        log(f"WARNING: {errors[-1]}")

    raise ProcessingError("Archive extraction failed: " + "; ".join(errors))


# ---------------------------------------------------------------------------
# Processor
# ---------------------------------------------------------------------------


class Processor:
    """Process selected folders/archives into cleaned game ZIPs."""

    def __init__(
        self,
        output_root: Path | str,
        log: LogFn = print,
        status: StatusFn | None = None,
    ) -> None:
        self.output_root = Path(output_root).expanduser().resolve()
        self.output_root.mkdir(parents=True, exist_ok=True)
        self.log = log
        self.status = status or (lambda _text: None)
        self._current_name = ""

    def process_item(self, item: Path | str) -> list[Result]:
        item_path = Path(item).expanduser()
        try:
            item_path = item_path.resolve()
        except OSError:
            pass

        if not item_path.exists():
            return [self._record(item_path, "failed", "Path does not exist.")]

        try:
            if item_path.is_file():
                return self._process_file(item_path)
            if item_path.is_dir():
                return self._process_dir(item_path)
            return [self._record(item_path, "failed", "Unsupported path type.")]
        except ProcessingError as error:
            return [self._record(item_path, "failed", str(error))]
        except Exception as error:  # pragma: no cover - safety net
            return [
                self._record(item_path, "failed", f"Unexpected error: {error}")
            ]

    # -- item types ---------------------------------------------------------

    def _process_file(self, path: Path) -> list[Result]:
        suffix = path.suffix.lower()
        if suffix == ".rar" and is_secondary_rar_part(path.name):
            raise ProcessingError(
                "This is not the first part of a multi-part RAR."
            )
        if suffix in ARCHIVE_SUFFIXES:
            return self._process_archive(path)
        if suffix == ".iso":
            return [self._process_iso(path)]
        raise ProcessingError(f"Unsupported file type: {path.suffix or path.name}")

    def _process_dir(self, folder: Path) -> list[Result]:
        folder = folder.resolve()
        excludes = [] if folder == self.output_root else [self.output_root]

        archives = find_archives(folder, excludes)
        isos = find_isos(folder, excludes)

        if not archives and not isos:
            raise ProcessingError("No archives or ISO files found.")

        results: list[Result] = []

        for archive in archives:
            try:
                if not archive_contains_iso(archive):
                    results.append(
                        self._record(archive, "skipped", "No ISO found in archive.")
                    )
                    continue
                results.extend(self._process_archive(archive))
            except ProcessingError as error:
                results.append(self._record(archive, "failed", str(error)))
            except Exception as error:  # pragma: no cover - safety net
                results.append(
                    self._record(archive, "failed", f"Unexpected error: {error}")
                )

        for iso in isos:
            results.append(self._process_iso(iso))

        return results

    # -- archives -----------------------------------------------------------

    def _process_archive(self, archive: Path) -> list[Result]:
        archive = archive.resolve()
        temporary = Path(
            tempfile.mkdtemp(prefix=TEMP_PREFIX, dir=str(self.output_root))
        )
        self.log(f"\n=== Archive: {archive} ===")

        try:
            extract_archive(archive, temporary, self.log, self.status)
            isos = find_isos(temporary)

            if not isos:
                return [self._record(archive, "skipped", "No ISO found in archive.")]

            results: list[Result] = []
            for iso in isos:
                try:
                    results.append(self._process_iso(iso, source_archive=archive))
                finally:
                    try:
                        iso.unlink()
                    except OSError:
                        pass
            return results
        finally:
            shutil.rmtree(temporary, ignore_errors=True)

    # -- ISOs ---------------------------------------------------------------

    def _process_iso(
        self, iso: Path, source_archive: Path | None = None
    ) -> Result:
        iso = iso.resolve()
        name = clean_game_name(iso.stem)
        self._current_name = name

        zip_path = self.output_root / f"{name}.zip"
        target_dir = self.output_root / name

        if source_archive is not None:
            try:
                if zip_path.resolve() == source_archive.resolve():
                    zip_path = self.output_root / f"{name} (extracted).zip"
                    self.log(
                        "WARNING: output ZIP would overwrite the source archive; "
                        f"using {zip_path.name} instead."
                    )
            except OSError:
                pass

        if zip_path.exists():
            return self._record(iso, "skipped", f"ZIP already exists: {zip_path.name}")

        if target_dir.exists():
            try:
                non_empty = any(target_dir.iterdir())
            except OSError:
                non_empty = True
            if non_empty:
                return self._record(
                    iso,
                    "skipped",
                    f"Folder already exists and is not empty: {target_dir.name}",
                )

        iso_size = 0
        try:
            iso_size = iso.stat().st_size
        except OSError:
            pass

        if iso_size:
            try:
                free = shutil.disk_usage(self.output_root).free
                needed = int(iso_size * 2.2)
                if free < needed:
                    self.log(
                        "WARNING: low disk space in "
                        f"{self.output_root}: {free / 1e9:.1f} GB free, "
                        f"about {needed / 1e9:.1f} GB recommended."
                    )
            except OSError:
                pass

        self.log(f"\n=== ISO: {iso} ===")
        self.log(f"Game folder: {target_dir}")

        zip_created = False
        try:
            command = [str(BINARY), "-d", str(target_dir), str(iso)]
            if shutil.which("stdbuf"):
                command = ["stdbuf", "-o0", "-e0"] + command

            return_code = stream_process(
                command,
                cwd=str(self.output_root),
                on_line=self.log,
                on_progress=self._iso_progress,
            )
            if return_code != 0:
                raise ProcessingError(f"extract-xiso exited with code {return_code}.")

            if not target_dir.is_dir():
                raise ProcessingError(
                    "extract-xiso finished, but the target folder was not created."
                )

            self.status(f"Creating ZIP: {zip_path.name}")
            self.log(f"Creating ZIP: {zip_path}")
            folder_argument = target_dir.name
            if folder_argument.startswith("-"):
                folder_argument = f"./{folder_argument}"

            return_code = stream_process(
                ["zip", "-r", "-q", "-nw", str(zip_path), "--", folder_argument],
                cwd=str(self.output_root),
                on_line=self.log,
                on_progress=self.status,
            )
            zip_created = zip_path.exists()
            if return_code != 0:
                raise ProcessingError(f"zip exited with code {return_code}.")

            self.status(f"Verifying ZIP: {zip_path.name}")
            return_code = stream_process(
                ["unzip", "-tq", str(zip_path)],
                on_line=self.log,
                on_progress=self.status,
            )
            if return_code != 0:
                raise ProcessingError("ZIP verification failed.")

            try:
                shutil.rmtree(target_dir)
                self.log(f"Removed work folder: {target_dir}")
            except OSError as error:
                self.log(f"WARNING: could not remove work folder {target_dir}: {error}")

            return self._record(iso, "success", zip_path.name)

        except Exception as error:
            if zip_created and zip_path.exists():
                try:
                    zip_path.unlink()
                    self.log(f"Removed incomplete ZIP: {zip_path}")
                except OSError:
                    pass
            return self._record(
                iso,
                "failed",
                f"{error} Work folder kept: {target_dir} "
                "(remove it to retry).",
            )

    # -- helpers ------------------------------------------------------------

    def _iso_progress(self, line: str) -> None:
        text = line.strip()
        match = re.search(r"\[(\d+)%\]", text)
        if match:
            self.status(f"Extracting {self._current_name}: {match.group(1)}%")
            return
        if text:
            if len(text) > 120:
                text = text[:117] + "..."
            self.status(text)

    def _record(self, item: Path, status: str, message: str = "") -> Result:
        result = Result(Path(item), status, message)
        label = {"success": "OK", "skipped": "SKIP", "failed": "FAIL"}[status]
        if message:
            self.log(f"[{label}] {result.item}: {message}")
        else:
            self.log(f"[{label}] {result.item}")
        return result
