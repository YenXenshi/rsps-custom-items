#!/usr/bin/env python3
"""Install the 317 Custom Item Kit cache tools into a SwiftFUP folder.

Usage:
    python install.py <path-to-SwiftFUP-folder>

Copies the 5 Tarnish*.kt injectors into
SwiftFUP/packing/src/main/kotlin/org/jire/swiftfup/packing/ and adds
the Gradle tasks from gradle/packing-tasks.kts to
SwiftFUP/packing/build.gradle.kts. Safe to run again.
"""
import re
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
TASKS_FILE = KIT / "gradle" / "packing-tasks.kts"
INJECTORS = (
    "TarnishModelInjector.kt",
    "TarnishModelReplace.kt",
    "TarnishItemDump.kt",
    "TarnishAnimInjector.kt",
    "TarnishGfxInjector.kt",
)
PACKAGE_DIR = Path("packing/src/main/kotlin/org/jire/swiftfup/packing")
BUILD_FILE = Path("packing/build.gradle.kts")
TASK_DECL = re.compile(r'tasks\.register(?:<JavaExec>)?\s*\(\s*"(\w+)"')


def usage():
    print(__doc__.strip())


def load_kit():
    """Check the kit files and return the (task name, code) blocks."""
    missing = [name for name in INJECTORS if not (KIT / name).is_file()]
    if not TASKS_FILE.is_file():
        missing.append(TASKS_FILE.relative_to(KIT).as_posix())
    if missing:
        raise ValueError(f"Missing kit files in {KIT}: {', '.join(missing)}")
    text = TASKS_FILE.read_text(encoding="utf-8")
    blocks = []
    for chunk in re.split(r"\n\s*\n(?=tasks\.register)", text.strip()):
        match = TASK_DECL.match(chunk)
        if match:
            blocks.append((match.group(1), chunk.strip()))
    if len(blocks) != len(INJECTORS):
        raise ValueError(f"Expected {len(INJECTORS)} tasks in {TASKS_FILE}, found {len(blocks)}.")
    return blocks


def main(argv):
    args = argv[1:]
    if args and args[0] in ("-h", "--help"):
        usage()
        return 0
    if len(args) != 1:
        usage()
        return 2

    target = Path(args[0]).expanduser().resolve()
    package_dir = target / PACKAGE_DIR
    build_file = target / BUILD_FILE

    if not target.is_dir():
        print(f"Folder not found: {target}")
        return 1
    if not package_dir.is_dir() or not build_file.is_file():
        print(f"Not a SwiftFUP folder: {target}")
        print(f"Expected {PACKAGE_DIR.as_posix()} and {BUILD_FILE.as_posix()} inside it.")
        return 1

    try:
        blocks = load_kit()
    except (OSError, UnicodeDecodeError, ValueError) as error:
        print(error)
        return 1

    print(f"SwiftFUP folder: {target}")

    try:
        for name in INJECTORS:
            src = KIT / name
            dst = package_dir / name
            if dst.is_file() and dst.read_bytes() == src.read_bytes():
                print(f"  same     {name}")
            else:
                shutil.copyfile(src, dst)
                print(f"  copied   {name}")
    except OSError as error:
        print(f"Could not write injector: {error}")
        print("Close any program that has the files open and run the command again.")
        return 1

    try:
        raw = build_file.read_bytes()
        newline = "\r\n" if b"\r\n" in raw else "\n"
        build_text = raw.decode("utf-8")
        declared = set(TASK_DECL.findall(build_text))
        to_add = [(name, code) for name, code in blocks if name not in declared]
        if not to_add:
            print("  tasks    already in packing/build.gradle.kts")
        else:
            added = (newline + newline).join(
                code.replace("\n", newline) for _, code in to_add
            )
            base = build_text.rstrip()
            text = (base + newline + newline if base else "") + added + newline
            build_file.write_bytes(text.encode("utf-8"))
            print(f"  added    {len(to_add)} Gradle tasks to packing/build.gradle.kts")
    except (OSError, UnicodeDecodeError) as error:
        print(f"Could not update {BUILD_FILE.as_posix()}: {error}")
        print("The injectors are copied, but the Gradle tasks are not added.")
        print("Close any program that has the file open and run the command again.")
        return 1

    print()
    print("Done. Next: run the Gradle tasks from your SwiftFUP folder (README.md, Quick start, step 3).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
