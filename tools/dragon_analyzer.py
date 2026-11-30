#!/usr/bin/env python3
import os
import re
import subprocess
from pathlib import Path
from datetime import datetime

ROOT = Path.home() / "DragonDroid-ROM"
IMAGE = ROOT / "working/system/system.raw"
RAMDISK = ROOT / "working/ramdisk"
OUT = ROOT / "output/DragonDroid-System-Report.txt"

OUT.parent.mkdir(parents=True, exist_ok=True)

def debugfs(command):
    try:
        p = subprocess.run(
            ["debugfs", "-R", command, str(IMAGE)],
            capture_output=True, text=True, timeout=60
        )
        return (p.stdout + p.stderr).strip()
    except Exception as e:
        return "ERROR: " + str(e)

def section(f, title, content):
    f.write("\n\n" + "=" * 72 + "\n")
    f.write(title + "\n")
    f.write("=" * 72 + "\n")
    f.write(content.strip() + "\n")

def read_ramdisk(name):
    p = RAMDISK / name
    try:
        return p.read_text(errors="replace")
    except Exception:
        return ""

if not IMAGE.exists():
    raise SystemExit("ERROR: system.raw not found: " + str(IMAGE))

with OUT.open("w", encoding="utf-8") as f:
    f.write("DRAGONDROID SYSTEM ANALYSIS REPORT\n")
    f.write("Generated: " + datetime.now().isoformat() + "\n")
    f.write("Image: " + str(IMAGE) + "\n")
    f.write("Image size: " + str(IMAGE.stat().st_size) + " bytes\n")

    props = debugfs("cat /build.prop")
    selected = []
    for line in props.splitlines():
        if re.match(
            r"^(ro\.build\.|ro\.product\.|ro\.board\.|ro\.arch|"
            r"ro\.hardware|ro\.sf\.lcd_density|ro\.zygote|"
            r"ro\.kernel\.qemu|ro\.opengles|ro\.treble|"
            r"ro\.secure|ro\.debuggable)",
            line
        ):
            selected.append(line)
    section(f, "SYSTEM BUILD PROPERTIES", "\n".join(selected))

    dirs = [
        "/lib/hw", "/lib64/hw",
        "/vendor/lib/hw", "/vendor/lib64/hw",
        "/lib/egl", "/lib64/egl",
        "/vendor/lib/egl", "/vendor/lib64/egl",
        "/etc/permissions", "/vendor/etc"
    ]
    for d in dirs:
        section(f, "DIRECTORY " + d, debugfs("ls -l " + d))

    important = [
        "/init.rc", "/init.goldfish.rc", "/init.ranchu.rc",
        "/init.samsungexynos8890.rc", "/init.environ.rc",
        "/fstab.ranchu", "/fstab.goldfish",
        "/fstab.samsungexynos8890"
    ]
    for name in important:
        data = read_ramdisk(name)
        if data:
            section(f, "RAMDISK " + name, data)

    default_prop = read_ramdisk("default.prop")
    section(f, "RAMDISK DEFAULT PROPERTIES", default_prop)

    matches = []
    for p in RAMDISK.glob("*.rc"):
        try:
            for n, line in enumerate(
                p.read_text(errors="replace").splitlines(), 1
            ):
                if re.search(
                    r"ro\.hardware|androidboot\.hardware|"
                    r"goldfish|ranchu|exynos|gralloc|hwcomposer",
                    line, re.I
                ):
                    matches.append(f"{p.name}:{n}: {line}")
        except Exception:
            pass
    section(f, "RAMDISK HARDWARE REFERENCES", "\n".join(matches))

    section(
        f, "SYSTEM HAL LOADER REFERENCES",
        debugfs("ls -l /lib") + "\n\n" + debugfs("ls -l /lib64")
    )

print("Report created:", OUT)
print("Report size:", OUT.stat().st_size, "bytes")
