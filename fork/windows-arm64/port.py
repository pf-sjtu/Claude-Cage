"""Apply the Windows ARM64 port to a checked-out upstream release."""

import json
import re
from pathlib import Path
import shutil
import sys
from urllib.request import Request, urlopen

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

shutil.copyfile(
    Path(__file__).with_name("qemu-setjmpex.patch"),
    root / "patches/qemu/9999-arm64-mingw-setjmpex.patch",
)
patch("scripts/prepare-qemu-release.ps1", ("ucrt64", "clangarm64"), ("UCRT64", "CLANGARM64"))
patch(
    "scripts/build-windows.ps1",
    ("_output/windows-amd64/app", "_output/windows-arm64/app"),
    ("lima-guestagent.Linux-x86_64", "lima-guestagent.Linux-aarch64"),
    ("$env:GOARCH = 'amd64'", "$env:GOARCH = 'arm64'"),
    ("win-x64", "win-arm64"),
    ("OpenSSH-Win64", "OpenSSH-ARM64"),
    ("# Ship the x64 VM only", "# Ship the ARM64 VM only"),
    ("'^edk2-(?:aarch64|arm|loongarch64|riscv)-.*\.fd$'", "'^edk2-(?:arm|i386|x86_64|loongarch64|riscv)-.*\.fd$'"),
    ("qemu-system-x86_64.exe", "qemu-system-aarch64.exe"),
    ("'share/kvmvapic.bin'", "'share/edk2-aarch64-code.fd'"),
    ("MicrosoftEdgeWebView2RuntimeInstallerX64.exe", "MicrosoftEdgeWebView2RuntimeInstallerARM64.exe"),
    ("Built Windows x64 application", "Built Windows ARM64 application"),
)
patch(
    "scripts/package-windows.ps1",
    ("windows-amd64", "windows-arm64"),
    ("MicrosoftEdgeWebView2RuntimeInstallerX64.exe", "MicrosoftEdgeWebView2RuntimeInstallerARM64.exe"),
    ("if ($Release) {\n    $sourceExtension", "if ($QemuSourceArchive) {\n    $sourceExtension"),
)
patch(
    "packaging/windows/Cage.nsi",
    ("IsNativeAMD64", "IsNativeARM64"),
    ("qemu-system-x86_64.exe", "qemu-system-aarch64.exe"),
    ("MicrosoftEdgeWebView2RuntimeInstallerX64.exe", "MicrosoftEdgeWebView2RuntimeInstallerARM64.exe"),
    (r"$LOCALAPPDATA\Programs\Cage", r"$LOCALAPPDATA\Programs\CageARM64"),
    (r"\Uninstall\ClaudeCage", r"\Uninstall\ClaudeCageARM64"),
)
for name in ("scripts/build-windows.ps1", "scripts/package-windows.ps1", "packaging/windows/Cage.nsi"):
    patch(name, ("io.github.lee-xeo.claude-cage", "io.github.pf-sjtu.claude-cage-arm64"))

dependency_file = root / "packaging/windows/dependencies.json"
dependencies = json.loads(dependency_file.read_text(encoding="utf-8"))
dependencies["architecture"] = "arm64"
def arm64_release_asset(dependency, repository, name):
    version = dependency["version"]
    if not re.fullmatch(r"[v0-9][0-9A-Za-z.-]*", version):
        raise SystemExit(f"Invalid dependency release tag: {version!r}")
    endpoint = f"https://api.github.com/repos/{repository}/releases/tags/{version}"
    request = Request(endpoint, headers={"Accept": "application/vnd.github+json"})
    with urlopen(request, timeout=30) as response:
        release = json.load(response)
    download = f"https://github.com/{repository}/releases/download/{version}/{name}"
    for asset in release["assets"]:
        if asset["name"] != name or asset["browser_download_url"] != download:
            continue
        digest = re.fullmatch(r"sha256:([a-f0-9]{64})", asset.get("digest") or "")
        if asset["state"] == "uploaded" and digest:
            dependency.update(file=name, url=download, hash=digest[1], algorithm="SHA256")
            return
    raise SystemExit(f"No verified ARM64 release asset: {repository} {version} {name}")


mihomo = dependencies["mihomo"]
arm64_release_asset(mihomo, "MetaCubeX/mihomo", f'mihomo-windows-arm64-{mihomo["version"]}.zip')
arm64_release_asset(dependencies["openssh"], "PowerShell/Win32-OpenSSH", "OpenSSH-ARM64.zip")
# Microsoft WinGet manifest for EdgeWebView2Runtime 158.0.4370.33.
dependencies["webview2"].update(
    version="Evergreen 158.0.4370.33",
    file="MicrosoftEdgeWebView2RuntimeInstallerARM64.exe",
    url="https://msedge.sf.dl.delivery.mp.microsoft.com/filestreamingservice/files/316cbab7-6ae8-4e78-adc2-3ea328af117b/MicrosoftEdgeWebView2RuntimeInstallerARM64.exe",
    hash="466691372c76a980d1803f2360906835443d2a65438d0f7b2f0d4a66cb2375ad",
)
dependency_file.write_text(json.dumps(dependencies, indent=2) + "\n", encoding="utf-8")

# Keep launcher links and installer registration separate from upstream.
patch(
    "packaging/windows/Cage.nsi",
    (r"$DESKTOP\Cage.lnk", r"$DESKTOP\Cage ARM64.lnk"),
    (r"$SMPROGRAMS\Cage", r"$SMPROGRAMS\Cage ARM64"),
    ('"DisplayName" "Cage"', '"DisplayName" "Cage ARM64"'),
)
patch(
    "scripts/test-windows-install.ps1",
    (r"\Uninstall\ClaudeCage", r"\Uninstall\ClaudeCageARM64"),
    ("'DesktopDirectory')) 'Cage.lnk'", "'DesktopDirectory')) 'Cage ARM64.lnk'"),
    ("'Programs')) 'Cage'", "'Programs')) 'Cage ARM64'"),
    ("$qemu = Join-Path $target", "if (-not (Test-Path $savedKey)) { throw 'Installer did not register Cage ARM64.' }\n$qemu = Join-Path $target"),
)

patch(
    "desktop/windows/Program.cs",
    ("RuntimeInformation.OSArchitecture != Architecture.X64 || Environment.OSVersion.Version.Build < 19045",
     "RuntimeInformation.ProcessArchitecture != Architecture.Arm64 || RuntimeInformation.OSArchitecture != Architecture.Arm64 || Environment.OSVersion.Version.Build < 26100"),
    ('MessageBox.Show(InterfaceLanguage.Text("Cage 需要 Windows 10 22H2（19045）或 Windows 11，x64（Intel/AMD）系统。"), "Cage");',
     'if (SmokeOutput == null) MessageBox.Show(InterfaceLanguage.Text("Cage ARM64 需要原生 ARM64 Windows 11 24H2 或更高版本。"), "Cage");'),
)

patch(
    "scripts/test-windows-install.ps1",
    ("if (Test-Path -LiteralPath (Join-Path $target 'Cage.exe')) { throw 'Uninstall left Cage.exe behind.' }", "# NSIS can return from its launcher before its copied uninstaller finishes.\n$deadline = [DateTime]::UtcNow.AddMinutes(2)\nwhile ((Test-Path -LiteralPath $target) -and [DateTime]::UtcNow -lt $deadline) {\n    Start-Sleep -Seconds 2\n}\nif (Test-Path -LiteralPath (Join-Path $target 'Cage.exe')) { throw 'Uninstall left Cage.exe behind.' }"),
    ("if (Test-Path -LiteralPath $target) { throw 'Uninstall left packaged files or directories that would block installation into the same folder.' }", "if (Test-Path -LiteralPath $target) {\n    $remaining = @(Get-ChildItem -LiteralPath $target -Force | Select-Object -First 16 -ExpandProperty Name)\n    throw \"Uninstall left files or directories after the cleanup deadline: $($remaining -join ', ')\"\n}"),
)
