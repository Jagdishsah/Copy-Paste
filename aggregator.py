"""Build a deterministic, local text snapshot of the source tree."""

import os
import subprocess
import tempfile
from pathlib import Path


OUTPUT_FILE = "Code_Master.txt"
EXCLUDE_DIRS = {
    ".git", "__pycache__", "venv", ".venv", ".streamlit", "Data",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules",
}
EXCLUDE_FILES = {"secrets.toml", OUTPUT_FILE, "Code.txt", "aggregator.py"}
INCLUDE_EXTENSIONS = {".py", ".md", ".txt", ".toml", ".yaml", ".yml"}


def get_git_info():
    try:
        log = subprocess.check_output(["git", "log", "-n", "5", "--oneline"]).decode()
        return f"RECENT COMMITS:\n{log}\n"
    except (OSError, subprocess.CalledProcessError):
        return ""


def _scan(startpath):
    root = Path(startpath).resolve()
    for directory, dirs, files in os.walk(root):
        directory = Path(directory)
        dirs[:] = sorted(
            name for name in dirs
            if name not in EXCLUDE_DIRS and not (directory / name).is_symlink()
        )
        selected = []
        for name in sorted(files):
            path = directory / name
            if (
                name not in EXCLUDE_FILES
                and path.suffix in INCLUDE_EXTENSIONS
                and not path.is_symlink()
                and path.is_file()
            ):
                selected.append(path)
        yield directory, selected


def _format_tree(root, entries):
    tree = ["PROJECT TREE", "============"]
    for directory, files in entries:
        level = len(directory.relative_to(root).parts)
        tree.append(f"{'    ' * level}{directory.name}/")
        for path in files:
            tree.append(f"{'    ' * (level + 1)}{path.name}")
    return "\n".join(tree)


def generate_tree(startpath):
    root = Path(startpath).resolve()
    return _format_tree(root, _scan(root))


def aggregate_code(startpath):
    root = Path(startpath).resolve()
    output = root / OUTPUT_FILE
    entries = list(_scan(root))
    temp_path = None
    try:
        # Replace the previous snapshot only after the new one is complete.
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n",
            dir=root, prefix=".code-export-", suffix=".tmp", delete=False,
        ) as out:
            temp_path = Path(out.name)
            out.write(_format_tree(root, entries))
            out.write("\n\n" + "=" * 80 + "\n")
            out.write("FILE CONTENTS\n")
            out.write("=" * 80 + "\n\n")

            for _, files in entries:
                for path in files:
                    rel_path = path.relative_to(root).as_posix()
                    print(f"Adding: {rel_path}")
                    out.write(f"PROGRAM: {rel_path}\n")
                    out.write("-" * 80 + "\n")
                    try:
                        out.write(path.read_text(encoding="utf-8"))
                    except (OSError, UnicodeError) as exc:
                        out.write(f"ERROR READING FILE: {exc}")
                    out.write("\n\n")
        os.replace(temp_path, output)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)
    return output


if __name__ == "__main__":
    print(f"🚀 Generating {OUTPUT_FILE}...")
    output = aggregate_code(Path.cwd())
    print(f"✅ Done! Open {output} to see your project snapshot.")
