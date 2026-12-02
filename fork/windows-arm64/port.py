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

patch(
    "internal/host/runtime_windows.go",
    ('runtime.GOARCH != "amd64" || version.MajorVersion < 10 || version.BuildNumber < 19045',
     'runtime.GOARCH != "arm64" || version.MajorVersion < 10 || version.BuildNumber < 26100'),
    ("Cage 需要 64 位 Windows 10 22H2（19045）或 Windows 11", "Cage ARM64 需要 Windows 11 24H2 或更高版本"),
    ("nativeMachine != 0x8664", "nativeMachine != 0xAA64"),
    ("Cage Windows 版本需要 Intel 或 AMD 的 x64 处理器，暂不支持 Windows on ARM", "Cage ARM64 需要原生 ARM64 Windows"),
    ("qemu-system-x86_64.exe", "qemu-system-aarch64.exe"),
)
patch(
    "internal/guestos/inspect_win.go",
    ('if goarch != "amd64" {', 'if goarch != "amd64" && goarch != "arm64" {'),
    ('Windows 发行包面向 x64 处理器，暂不支持 Windows on ARM。', 'Debian 工作台需要 x64 或 ARM64 Windows。'),
    ("if build < windowsMinimumBuild {", '''if goarch == "arm64" && build < 26100 {
		r.WorkbenchSupport = "unsupported-host"
		r.Detail = "ARM64 Debian 工作台需要安装了 Windows Hypervisor Platform 更新的 Windows 11 24H2 或更高版本。"
		return r
	}
	if build < windowsMinimumBuild {'''),
)
patch("internal/guestos/inspect_win_test.go", ('windowsInspection("arm64", 26200, unused)', 'windowsInspection("arm64", 26000, unused)'))
for name in ("internal/vm/procname_windows.go", "internal/vm/stop_windows.go"):
    patch(name, ("qemu-system-x86_64.exe", "qemu-system-aarch64.exe"))

patch(
    "internal/appupdate/catalog/catalog.go",
    ('const Repository = "Lee-xeo/Claude-Cage"', 'const Repository = "pf-sjtu/Claude-Cage"'),
    ('goos == "windows" && goarch == "amd64"', 'goos == "windows" && goarch == "arm64"'),
    ("-windows-amd64-setup.exe", "-windows-arm64-setup.exe"),
)
patch(
    "internal/appupdate/platform_test.go",
    ('-windows-amd64-setup.exe', '-windows-arm64-setup.exe'),
    ('"windows", "amd64"', '"windows", "arm64"'),
    ('''if _, err := catalog.Select([]release{r}, "0.1.0", "windows", "arm64"); err == nil {''',
     '''if _, err := catalog.Select([]release{r}, "0.1.0", "windows", "amd64"); err == nil {'''),
)
patch(
    "desktop/windows/AppUpdater.cs",
    ("this.canUpgradeUnsigned = canUpgradeUnsigned ?? DefaultCanUpgradeUnsigned;", "this.canUpgradeUnsigned = canUpgradeUnsigned ?? (() => false);"),
    ("请从官方发布页下载安装包", "请从 pf-sjtu/Claude-Cage 的 Releases 下载安装包"),
)
