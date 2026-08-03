param(
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $projectRoot

function Resolve-PythonCommand {
    if ($env:FIGURECHECK_PYTHON) {
        return @{ Exe = $env:FIGURECHECK_PYTHON; Prefix = @() }
    }

    $venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
    if (Test-Path $venvPython) {
        try {
            & $venvPython --version *> $null
            if ($LASTEXITCODE -eq 0) {
                return @{ Exe = $venvPython; Prefix = @() }
            }
        } catch {
            # Continue to system Python when a moved or damaged virtual environment cannot start.
        }
    }

    $python = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($python) {
        return @{ Exe = $python.Source; Prefix = @() }
    }

    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        return @{ Exe = $launcher.Source; Prefix = @("-3") }
    }

    throw "Python 3 was not found. Install Python or set FIGURECHECK_PYTHON to python.exe."
}

$pythonCommand = Resolve-PythonCommand
$pythonExe = $pythonCommand.Exe
$pythonPrefix = $pythonCommand.Prefix
$venvSitePackages = Join-Path $projectRoot ".venv\Lib\site-packages"
$pythonPaths = @(Join-Path $projectRoot "src")
if (Test-Path $venvSitePackages) {
    $pythonPaths += $venvSitePackages
}
if ($env:PYTHONPATH) {
    $pythonPaths += $env:PYTHONPATH
}
$env:PYTHONPATH = $pythonPaths -join ";"

if (-not $SkipInstall) {
    & $pythonExe @pythonPrefix -m pip install -e ".[build]"
    if ($LASTEXITCODE -ne 0) {
        throw "Could not install FigureCheck build dependencies."
    }
}

$version = (& $pythonExe @pythonPrefix -c "from figurecheck import __version__; print(__version__)" ).Trim()
$buildTimestamp = (& $pythonExe @pythonPrefix -c "from figurecheck import __build_timestamp__; print(__build_timestamp__)" ).Trim()
if (-not $version -or -not $buildTimestamp) {
    throw "FigureCheck release metadata could not be read."
}

$versionParts = @($version.Split(".") | ForEach-Object { [int]$_ })
while ($versionParts.Count -lt 4) {
    $versionParts += 0
}
$versionTuple = ($versionParts[0..3] -join ", ")

$buildRoot = Join-Path $projectRoot "build\windows-release"
$distRoot = Join-Path $buildRoot "dist"
$workRoot = Join-Path $buildRoot "work"
$specRoot = Join-Path $buildRoot "spec"
$versionFile = Join-Path $buildRoot "version_info.txt"
$releaseName = "FigureCheck-v$version-windows"
$releaseDir = Join-Path $projectRoot "output\$releaseName"
$archivePath = Join-Path $projectRoot "output\$releaseName.zip"
$checksumPath = "$archivePath.sha256.txt"

foreach ($path in @($buildRoot, $releaseDir, $archivePath, $checksumPath)) {
    if (Test-Path -LiteralPath $path) {
        Remove-Item -LiteralPath $path -Recurse -Force
    }
}
New-Item -ItemType Directory -Path $buildRoot, $distRoot, $workRoot, $specRoot -Force | Out-Null

@"
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=($versionTuple),
    prodvers=($versionTuple),
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable(
        '040904B0',
        [StringStruct('CompanyName', 'Moyuru Nakamori'),
         StringStruct('FileDescription', 'FigureCheck scientific plotting application'),
         StringStruct('FileVersion', '$version'),
         StringStruct('InternalName', 'FigureCheck'),
         StringStruct('LegalCopyright', 'Copyright (c) 2026 Moyuru Nakamori'),
         StringStruct('OriginalFilename', 'FigureCheck.exe'),
         StringStruct('ProductName', 'FigureCheck'),
         StringStruct('ProductVersion', '$version')])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"@ | Set-Content -LiteralPath $versionFile -Encoding UTF8

$modelSource = Join-Path $projectRoot "src\figurecheck\ml\models"
$entryPoint = Join-Path $projectRoot "src\figurecheck\desktop\app.py"
$pyInstallerArgs = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onedir",
    "--windowed",
    "--noupx",
    "--name", "FigureCheck",
    "--paths", (Join-Path $projectRoot "src"),
    "--distpath", $distRoot,
    "--workpath", $workRoot,
    "--specpath", $specRoot,
    "--version-file", $versionFile,
    "--add-data", "$modelSource;figurecheck\ml\models",
    "--collect-all", "openpyxl",
    $entryPoint
)

Write-Host "Building FigureCheck v$version ($buildTimestamp)..."
& $pythonExe @pythonPrefix @pyInstallerArgs
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed to build FigureCheck."
}

$builtDir = Join-Path $distRoot "FigureCheck"
$builtExe = Join-Path $builtDir "FigureCheck.exe"
if (-not (Test-Path -LiteralPath $builtExe)) {
    throw "PyInstaller completed without producing FigureCheck.exe."
}

Copy-Item -LiteralPath $builtDir -Destination $releaseDir -Recurse
Copy-Item -LiteralPath (Join-Path $projectRoot "README.md") -Destination (Join-Path $releaseDir "README.md")

@"
FigureCheck v$version
Build timestamp: $buildTimestamp
Platform: Windows x64
Packaging: PyInstaller folder build
Code signing: Not signed by this build step

Run FigureCheck.exe to start the application.
Keep the entire folder together; the _internal directory contains required libraries.
"@ | Set-Content -LiteralPath (Join-Path $releaseDir "RELEASE-INFO.txt") -Encoding UTF8

Compress-Archive -LiteralPath $releaseDir -DestinationPath $archivePath -CompressionLevel Optimal
$hash = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  $releaseName.zip" | Set-Content -LiteralPath $checksumPath -Encoding ASCII

Write-Host ""
Write-Host "Release folder: $releaseDir"
Write-Host "Release archive: $archivePath"
Write-Host "SHA-256: $hash"
Write-Host "The release is unsigned until scripts\sign_windows.ps1 is run with a certificate."
