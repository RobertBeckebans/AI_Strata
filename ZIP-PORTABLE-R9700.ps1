param(
    [string]$RuntimeFolder = (Join-Path $PSScriptRoot 'deploy'),
    [string]$OutputFolder = (Join-Path $PSScriptRoot 'dist'),
    [string]$SevenZip = 'C:\Program Files\7-Zip-Zstandard\7z.exe'
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path -LiteralPath $SevenZip -PathType Leaf)) {
    throw 'Install 7-Zip-Zstandard or supply -SevenZip with a compatible 7z.exe path.'
}
$runtimeRoot = (Resolve-Path -LiteralPath $RuntimeFolder).Path
$manifestPath = Join-Path $runtimeRoot 'manifest.json'
$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
if ($manifest.schema_version -ne 1) { throw 'Unsupported or missing runtime manifest.' }
$runtimeParent = Split-Path -Parent $runtimeRoot
$runtimeName = Split-Path -Leaf $runtimeRoot
$runtimePrefix = $runtimeRoot.TrimEnd('\') + '\'
$entries = @()
foreach ($entry in $manifest.files) {
    $itemPath = [IO.Path]::GetFullPath((Join-Path $runtimeRoot $entry.path))
    if (-not $itemPath.StartsWith($runtimePrefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Manifest path escaped the runtime folder: $($entry.path)"
    }
    $item = Get-Item -LiteralPath $itemPath
    if ($item.Length -ne $entry.bytes) { throw "File size changed; rebuild the manifest: $($entry.path)" }
    $entries += "$runtimeName/$($entry.path)"
}
# Only manifested payload enters the archive; live profiles, logs and caches stay local.
$entries += "$runtimeName/manifest.json"
New-Item -ItemType Directory -Force -Path $OutputFolder | Out-Null
$archiveRoot = (Resolve-Path -LiteralPath $OutputFolder).Path
$archivePath = Join-Path $archiveRoot ('Strata-R9700-GSQ-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.zstd.zip')
$partialPath = $archivePath + '.partial'
if ((Test-Path -LiteralPath $archivePath) -or (Test-Path -LiteralPath $partialPath)) {
    throw 'The target archive already exists.'
}
$listPath = Join-Path $archiveRoot 'runtime-files.txt'
[IO.File]::WriteAllLines($listPath, [string[]]$entries, [Text.UTF8Encoding]::new($false))
Push-Location $runtimeParent
try {
    & $SevenZip a -tzip -mm=ZSTD -mx=3 -mmt=8 -scsUTF-8 -bsp0 $partialPath "@$listPath"
    if ($LASTEXITCODE -ne 0) { throw "Archive creation failed with exit code $LASTEXITCODE" }
    & $SevenZip t -bsp0 $partialPath
    if ($LASTEXITCODE -ne 0) { throw "Archive verification failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}
Move-Item -LiteralPath $partialPath -Destination $archivePath
$archiveHash = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
[IO.File]::WriteAllText(($archivePath + '.sha256'), "$archiveHash  $([IO.Path]::GetFileName($archivePath))`n", [Text.UTF8Encoding]::new($false))
Write-Output "Verified ZIP/Zstandard archive: $archivePath"
Write-Output "SHA256: $archiveHash"
