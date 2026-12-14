#!/usr/bin/env python3
"""Create an Android skeleton for another PS3 game from the Toukiden port.

Copies ``host/``, ``apk/`` and ``scripts/build_apk.sh`` from the directory
containing this script's ``scripts/`` folder into ``--out``, then renames the
game identifiers in the copy (never in the originals).  Files are read and
written as bytes, so line endings (LF/CRLF per file) are preserved.
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

# Labels printed at the end, in order.  The folder label is counted by the
# number of files moved out of the old package directory (its path string
# does not occur in any file), all others by textual replacements.
LABELS = [
    "com.toukiden.port",
    "Java_com_toukiden_port_",
    "apk/java/com/toukiden/port",
    "ToukidenActivity",
    '<string name="app_name">Toukiden</string>',
    "/sdcard/Toukiden",
    '(char*)"toukiden"',
    "toukiden.apk",
]

SLUG_RE = re.compile(r"[a-z0-9]+")
PACKAGE_RE = re.compile(r"[A-Za-z0-9_]+(\.[A-Za-z0-9_]+)*")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Create the Android skeleton for another PS3 game by "
                    "copying the Toukiden host/, apk/ and build_apk.sh into "
                    "--out and renaming the game identifiers in the copy.",
        epilog="Example: %(prog)s --name \"My Game\" --slug mygame "
               "--out mygame-dir")
    parser.add_argument("--name", required=True,
                        help='visible app name, e.g. "My Game" '
                             "(goes into the app_name string resource)")
    parser.add_argument("--slug", required=True,
                        help="lowercase [a-z0-9] identifier, e.g. mygame "
                             "(used in the default package, data dir, "
                             "argv[0] and the APK file name)")
    parser.add_argument("--package", default=None,
                        help="Android package name "
                             "(default: com.<slug>.port)")
    parser.add_argument("--data-dir", dest="data_dir", default=None,
                        help="on-device game data directory "
                             "(default: /sdcard/<slug>)")
    parser.add_argument("--out", required=True,
                        help="output directory created for the new game "
                             "(host/, apk/ and scripts/build_apk.sh are "
                             "copied into it)")
    args = parser.parse_args(argv)

    if not SLUG_RE.fullmatch(args.slug):
        parser.error("--slug must be lowercase [a-z0-9] only: %r" % args.slug)
    if not args.name.strip() or "\n" in args.name or "\r" in args.name:
        parser.error("--name must be a non-empty single line")
    if args.package is None:
        args.package = "com.%s.port" % args.slug
    elif not PACKAGE_RE.fullmatch(args.package):
        parser.error("--package must be dot-separated [A-Za-z0-9_] "
                     "segments: %r" % args.package)
    if args.data_dir is None:
        args.data_dir = "/sdcard/" + args.slug
    elif (not args.data_dir.strip() or "\n" in args.data_dir
            or "\r" in args.data_dir):
        parser.error("--data-dir must be a non-empty single line")
    args.out = Path(args.out)
    return args


def jni_prefix(package):
    """JNI name prefix for a package: '.' -> '_', '_' -> '_1' (JNI escaping)."""
    return "Java_" + package.replace("_", "_1").replace(".", "_") + "_"


def is_within(path, parent):
    return path == parent or parent in path.parents


def replace_in_tree(root, replacements, counts):
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        data = path.read_bytes()
        changed = data
        for label, old, new in replacements:
            n = changed.count(old)
            if n:
                counts[label] += n
                changed = changed.replace(old, new)
        if changed != data:
            path.write_bytes(changed)


def move_package_dir(java_root, package, counts):
    """Move apk/java/com/toukiden/port to the directory for `package`.

    Returns the new package directory; counts moved files under the
    folder label.
    """
    old_dir = java_root / "com" / "toukiden" / "port"
    new_dir = java_root.joinpath(*package.split("."))
    if not old_dir.is_dir():
        return new_dir
    files = [p for p in sorted(old_dir.rglob("*")) if p.is_file()]
    counts["apk/java/com/toukiden/port"] = len(files)
    if old_dir == new_dir:
        return new_dir
    new_dir.mkdir(parents=True, exist_ok=True)
    for path in files:
        dest = new_dir / path.relative_to(old_dir)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(dest))
    # Remove the now-empty old directories, up to (not including) apk/java.
    current = old_dir
    while current != java_root:
        try:
            current.rmdir()
        except OSError:
            break
        current = current.parent
    return new_dir


def main(argv=None):
    args = parse_args(argv)

    # The templates live next to this script: <toukiden-ps3>/scripts/<this file>.
    src_root = Path(__file__).resolve().parent.parent
    host_src = src_root / "host"
    apk_src = src_root / "apk"
    build_src = src_root / "scripts" / "build_apk.sh"
    for src in (host_src, apk_src, build_src):
        if not src.exists():
            print("error: template not found: %s" % src, file=sys.stderr)
            return 1

    out = args.out
    try:
        out_resolved = out.resolve()
    except OSError:
        out_resolved = out.absolute()
    # Never touch the originals: --out must not overlap a template source.
    for src in (host_src.resolve(), apk_src.resolve(), build_src.resolve()):
        if is_within(out_resolved, src) or is_within(src, out_resolved):
            print("error: --out %s overlaps the template %s"
                  % (out, src), file=sys.stderr)
            return 1
    if out.exists() and not out.is_dir():
        print("error: --out is not a directory: %s" % out, file=sys.stderr)
        return 1

    try:
        shutil.copytree(str(host_src), str(out / "host"), dirs_exist_ok=True)
        shutil.copytree(str(apk_src), str(out / "apk"), dirs_exist_ok=True)
        (out / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(build_src), str(out / "scripts" / "build_apk.sh"))
    except OSError as exc:
        print("error: copying template: %s" % exc, file=sys.stderr)
        return 1

    replacements = [
        ("com.toukiden.port",
         b"com.toukiden.port", args.package.encode("utf-8")),
        ("Java_com_toukiden_port_",
         b"Java_com_toukiden_port_", jni_prefix(args.package).encode("utf-8")),
        ("ToukidenActivity", b"ToukidenActivity", b"GameActivity"),
        ('<string name="app_name">Toukiden</string>',
         b'<string name="app_name">Toukiden</string>',
         b'<string name="app_name">' + args.name.encode("utf-8") + b"</string>"),
        ("/sdcard/Toukiden", b"/sdcard/Toukiden",
         args.data_dir.encode("utf-8")),
        ('(char*)"toukiden"', b'(char*)"toukiden"',
         b'(char*)"' + args.slug.encode("utf-8") + b'"'),
        ("toukiden.apk", b"toukiden.apk",
         (args.slug + ".apk").encode("utf-8")),
    ]
    counts = dict((label, 0) for label in LABELS)
    replace_in_tree(out, replacements, counts)

    new_pkg_dir = move_package_dir(out / "apk" / "java", args.package, counts)

    activity_old = new_pkg_dir / "ToukidenActivity.java"
    activity_new = new_pkg_dir / "GameActivity.java"
    activity_missing = not activity_old.is_file()
    if not activity_missing:
        activity_old.rename(activity_new)

    print("Replacement counts:")
    for label in LABELS:
        print("%s: %d" % (label, counts[label]))

    failed = [label for label in LABELS if counts[label] == 0]
    if activity_missing:
        failed.append("ToukidenActivity.java (file to rename to "
                      "GameActivity.java)")
    if failed:
        print("error: no replacements for: %s" % ", ".join(failed),
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
