from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SCRIPTS_ROOT = PROJECT_ROOT / "app" / "scripts"
GENERATED_IMPORTS = PROJECT_ROOT / "app" / "framework" / "generated_plugin_imports.py"


def discover_plugin_imports() -> list[str]:
    modules: set[str] = set()
    for plugin_dir in sorted([p for p in SCRIPTS_ROOT.iterdir() if p.is_dir()]):
        py_files = list(plugin_dir.glob("*.py"))
        for py_file in py_files:
            if py_file.name == "__pycache__":
                continue
            stem = py_file.stem
            modules.add(f"app.scripts.{plugin_dir.name}.{stem}")
    return sorted(modules)


def regenerate_generated_imports() -> list[str]:
    modules = discover_plugin_imports()
    content = [
        '"""Generated plugin imports for PyInstaller hidden import stability."""',
        "",
        "PLUGIN_HIDDEN_IMPORTS = [",
    ]
    for module in modules:
        content.append(f'    "{module}",')
    content.append("]")
    GENERATED_IMPORTS.write_text("\n".join(content) + "\n", encoding="utf-8")
    return modules


def run_pyinstaller(onefile: bool = True, clean: bool = False) -> int:
    cmd = [sys.executable, "-m", "PyInstaller", "app.spec"]
    if clean:
        cmd.append("--clean")
    if onefile:
        cmd.append("--noconfirm")
    proc = subprocess.run(cmd, cwd=PROJECT_ROOT)
    return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="Build helper for LaunchBox")
    parser.add_argument("--skip-pyinstaller", action="store_true", help="Only regenerate hidden imports")
    parser.add_argument("--clean", action="store_true", help="Run PyInstaller with --clean")
    args = parser.parse_args()

    modules = regenerate_generated_imports()
    print(f"Generated {len(modules)} hidden imports in {GENERATED_IMPORTS}")

    if args.skip_pyinstaller:
        return 0
    return run_pyinstaller(clean=args.clean)


if __name__ == "__main__":
    raise SystemExit(main())
