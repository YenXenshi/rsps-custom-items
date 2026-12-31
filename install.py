#!/usr/bin/env python3
"""Install the 317 Custom Item Kit cache tools into a SwiftFUP folder.

Usage:
    python install.py <path-to-SwiftFUP-folder>

Copies the 5 Tarnish*.kt injectors from this folder into
SwiftFUP/packing/src/main/kotlin/org/jire/swiftfup/packing/
and adds the 5 Gradle tasks from gradle/packing-tasks.kts to
SwiftFUP/packing/build.gradle.kts. Safe to run twice.
"""
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
TASKS_FILE = KIT / "gradle" / "packing-tasks.kts"

PACKAGE_DIR = Path("packing/src/main/kotlin/org/jire/swiftfup/packing")
BUILD_FILE = Path("packing/build.gradle.kts")

TASK_NAMES = (
    "tarnishModelInjector",
    "tarnishModelReplace",
    "tarnishItemDump",
    "tarnishAnimInjector",
    "tarnishGfxInjector",
)


def usage():
    print(__doc__.strip())


def main(argv):
    if len(argv) != 2 or argv[1] in ("-h", "--help"):
        usage()
        return 0 if len(argv) == 2 else 2

    target = Path(argv[1]).expanduser().resolve()
    package_dir = target / PACKAGE_DIR
    build_file = target / BUILD_FILE

    if not package_dir.is_dir() or not build_file.is_file():
        print(f"Not a SwiftFUP folder: {target}")
        print(f"Expected {PACKAGE_DIR.as_posix()} and {BUILD_FILE.as_posix()} inside it.")
        return 1

    sources = sorted(KIT.glob("Tarnish*.kt"))
    if not sources:
        print(f"Missing injector files in {KIT}")
        return 1

    print(f"SwiftFUP folder: {target}")

    for src in sources:
        dst = package_dir / src.name
        if dst.is_file() and dst.read_bytes() == src.read_bytes():
            print(f"  same     {src.name}")
            continue
        shutil.copyfile(src, dst)
        print(f"  copied   {src.name}")

    build_text = build_file.read_text(encoding="utf-8")
    present = [name for name in TASK_NAMES if f'"{name}"' in build_text]
    if len(present) == len(TASK_NAMES):
        print("  tasks    already in packing/build.gradle.kts")
    elif present:
        print("  tasks    packing/build.gradle.kts already has some kit tasks; not changed.")
        print("           Add the missing ones from gradle/packing-tasks.kts by hand.")
    else:
        lines = TASKS_FILE.read_text(encoding="utf-8").splitlines()
        snippet = "\n".join(
            line for line in lines if not line.startswith("// Paste at the end")
        ).strip()
        with build_file.open("w", encoding="utf-8", newline="\n") as f:
            f.write(build_text.rstrip() + "\n\n" + snippet + "\n")
        print("  added    5 Gradle tasks to packing/build.gradle.kts")

    print()
    print("Done. Next: run the Gradle tasks from your SwiftFUP folder (README.md, Quick start, step 3).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
