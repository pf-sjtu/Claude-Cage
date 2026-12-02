"""Apply the Windows ARM64 port to a checked-out upstream release."""

from pathlib import Path
import sys

root = Path(sys.argv[1])


def patch(name, *replacements):
    path = root / name
    with path.open(encoding="utf-8", newline="") as source:
        contents = source.read()
    newline = "\r\n" if "\r\n" in contents else "\n"
    contents = contents.replace("\r\n", "\n")
    for old, new in replacements:
        if old not in contents:
            raise SystemExit(f"{name}: upstream changed; cannot find {old!r}")
        contents = contents.replace(old, new)
    with path.open("w", encoding="utf-8", newline="") as target:
        target.write(contents.replace("\n", newline))


patch("desktop/windows/Cage.Windows.csproj", ("win-x64", "win-arm64"))
patch("desktop/windows/packages.lock.json", ("/win-x64", "/win-arm64"))
patch(
    "scripts/build-client-windows.ps1",
    ("client-windows-amd64", "client-windows-arm64"),
    ("Client-windows-amd64", "Client-windows-arm64"),
    ("$env:GOARCH = 'amd64'", "$env:GOARCH = 'arm64'"),
    ("win-x64", "win-arm64"),
    ("Windows 10/11 x64", "Windows 11 ARM64"),
)
patch(
    "scripts/windows-common.ps1",
    ("qemu-system-x86_64.exe", "qemu-system-aarch64.exe"),
    ("UCRT64", "CLANGARM64"),
    ("/ucrt64/bin/", "/clangarm64/bin/"),
)
patch(
    "scripts/build-qemu-windows.ps1",
    ("qemu-system-x86_64.exe", "qemu-system-aarch64.exe"),
    ("ucrt64", "clangarm64"),
    ("UCRT64", "CLANGARM64"),
    ("gcc.exe", "clang.exe"),
    ("g++.exe", "clang++.exe"),
    ("'clangarm64/bin/as.exe', 'clangarm64/bin/ld.exe'", "'clangarm64/bin/ld.lld.exe'"),
    ("'clangarm64/bin/strip.exe', 'clangarm64/bin/objdump.exe'", "'clangarm64/bin/llvm-strip.exe', 'clangarm64/bin/llvm-objdump.exe'"),
)
patch(
    "scripts/build-qemu-windows.sh",
    ("ucrt64", "clangarm64"),
    ("UCRT64", "CLANGARM64"),
    ("gcc.exe -B$compiler_bin", "clang.exe"),
    ("g++.exe -B$compiler_bin", "clang++.exe"),
    ("x86_64-softmmu", "aarch64-softmmu"),
    ("qemu-system-x86_64.exe", "qemu-system-aarch64.exe"),
    ("/bin/strip", "/bin/llvm-strip"),
    ("/bin/objdump", "/bin/llvm-objdump"),
)
