#requires -Version 7.0
$ErrorActionPreference = 'Stop'
. (Join-Path (Get-Location) 'scripts/windows-common.ps1')
$repository = (Get-Location).Path
$version = Get-CageVersion $repository
$go = Get-BuildCommand @('go')
$dotnet = Get-BuildCommand @('dotnet')
$node = Get-BuildCommand @('node')
$npm = Get-BuildCommand @('npm.cmd', 'npm')
$stage = Join-Path $repository '_output/fork-host'
New-Item -ItemType Directory -Path $stage -Force | Out-Null
Invoke-BuildTool $npm @('--prefix','ui','ci','--no-audit','--no-fund')
Invoke-BuildTool $npm @('--prefix','ui','run','build')
$limaVersion = (Get-Content 'internal/limaembed/lima-version' -Raw).Trim()
$assets = Join-Path $repository 'internal/limaembed/assets'
$guest = Join-Path $assets 'lima-guestagent.Linux-aarch64'
$env:GOOS = 'linux'; $env:GOARCH = 'arm64'; $env:CGO_ENABLED = '0'
Invoke-BuildTool $go @('build', '-trimpath', '-ldflags', "-s -w -X github.com/lima-vm/lima/v2/pkg/version.Version=$limaVersion", '-o', $guest, 'github.com/lima-vm/lima/v2/cmd/lima-guestagent')
$inputStream = [IO.File]::OpenRead($guest)
$outputStream = [IO.File]::Create("$guest.gz")
try {
    $gzip = [IO.Compression.GZipStream]::new($outputStream, [IO.Compression.CompressionLevel]::SmallestSize, $true)
    try { $inputStream.CopyTo($gzip) } finally { $gzip.Dispose() }
} finally { $inputStream.Dispose(); $outputStream.Dispose() }
Remove-Item -LiteralPath $guest
New-Item -ItemType Directory -Path (Join-Path $assets 'templates') -Force | Out-Null
Copy-Item 'third_party/lima/templates/*' (Join-Path $assets 'templates') -Recurse -Force
$app = $stage
$resources = Join-Path $app 'resources'
New-Item -ItemType Directory -Path $resources -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $resources 'runtime') -Force | Out-Null
$tailnetAssets = Join-Path $repository 'internal/tailnetassets/assets'
New-Item -ItemType Directory -Path $tailnetAssets -Force | Out-Null
foreach ($tailnetArch in @('amd64','arm64')) {
    $env:GOOS = 'linux'; $env:GOARCH = $tailnetArch; $env:CGO_ENABLED = '0'
    $tailnetOutput = Join-Path $stage ('cage-tailnet-linux-'+$tailnetArch)
    Push-Location (Join-Path $repository 'tools/tailnet')
    try { Invoke-BuildTool $go @('build','-trimpath','-ldflags','-s -w','-o',$tailnetOutput,'.') } finally { Pop-Location }
    $source = [IO.File]::OpenRead($tailnetOutput)
    $target = [IO.File]::Create((Join-Path $tailnetAssets ('cage-tailnet-linux-'+$tailnetArch+'.gz')))
    try { $compressed = [IO.Compression.GZipStream]::new($target,[IO.Compression.CompressionMode]::Compress); try { $source.CopyTo($compressed) } finally { $compressed.Dispose() } } finally { $source.Dispose(); $target.Dispose() }
}
$env:GOARCH = 'arm64'
$env:GOOS = 'windows'
$tags = 'external_hcs,external_wsl2,yq_noxml,yq_nolua,yq_noini,yq_nohcl,yq_notoml,yq_noprops,yq_nocsv,yq_nouri,yq_nobase64,yq_nosh,yq_noshell'
$ldflags = "-s -w -X github.com/Lee-xeo/Claude-Cage/internal/version.Version=$version -X github.com/lima-vm/lima/v2/pkg/version.Version=$limaVersion"
Invoke-BuildTool $go @('build', '-trimpath', '-tags', $tags, '-ldflags', $ldflags, '-o', (Join-Path $resources 'cage.exe'), './cmd/cage')
$savedVerifyTemp = $env:TEMP; $savedVerifyTmp = $env:TMP
try {
    if ($env:CAGE_TEMP) {
        $verifyTemp = [IO.Path]::GetFullPath($env:CAGE_TEMP)
        New-Item -ItemType Directory -Path $verifyTemp -Force | Out-Null
        $env:TEMP = $verifyTemp; $env:TMP = $verifyTemp
    }
    Invoke-BuildTool (Join-Path $resources 'cage.exe') @('verify-vm-assets')
    Invoke-BuildTool (Join-Path $resources 'cage.exe') @('verify-web-assets')
} finally {
    $env:TEMP = $savedVerifyTemp; $env:TMP = $savedVerifyTmp
}
Invoke-BuildTool $dotnet @('publish', 'desktop/windows/Cage.Windows.csproj', '-c', 'Release', '-r', 'win-arm64', '--self-contained', 'true',
    '-p:EnableWindowsTargeting=true', '-p:PublishSingleFile=true', '-p:RestoreLockedMode=true', "-p:Version=$version", "-p:InformationalVersion=$version", '-o', $app)
Get-ChildItem -LiteralPath $app -File | Where-Object { $_.Extension -in @('.pdb', '.xml') } | Remove-Item -Force

$env:GOOS = ''
$env:GOARCH = ''
Invoke-BuildTool $go @('test','./internal/appupdate/...','./internal/guestos')
foreach ($exe in @('Cage.exe', 'resources/cage.exe')) {
    $stream = [IO.File]::OpenRead((Join-Path $stage $exe))
    try {
        $reader = [IO.BinaryReader]::new($stream)
        $stream.Position = 0x3c
        $stream.Position = $reader.ReadInt32()
        if ($reader.ReadUInt32() -ne 0x4550 -or $reader.ReadUInt16() -ne 0xaa64) {
            throw "$exe is not an ARM64 PE executable."
        }
    } finally { $stream.Dispose() }
}
