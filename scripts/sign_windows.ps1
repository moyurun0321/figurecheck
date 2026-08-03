param(
    [string]$AppPath = "",
    [string]$PfxPath = "",
    [string]$CertificateSubject = "",
    [string]$TimestampUrl = "http://timestamp.digicert.com"
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

if (-not $AppPath) {
    $initText = Get-Content -LiteralPath (Join-Path $projectRoot "src\figurecheck\__init__.py") -Raw
    if ($initText -notmatch '__version__\s*=\s*"([^"]+)"') {
        throw "Could not read the current FigureCheck version."
    }
    $AppPath = Join-Path $projectRoot "output\FigureCheck-v$($Matches[1])-windows"
} elseif (-not [System.IO.Path]::IsPathRooted($AppPath)) {
    $AppPath = Join-Path $projectRoot $AppPath
}

function Find-SignTool {
    $candidateRoots = @(
        "${env:ProgramFiles(x86)}\Windows Kits\10\bin",
        "${env:ProgramFiles}\Windows Kits\10\bin"
    )

    foreach ($root in $candidateRoots) {
        if (Test-Path $root) {
            $tools = Get-ChildItem -Path $root -Recurse -Filter signtool.exe -ErrorAction SilentlyContinue |
                Where-Object { $_.FullName -match "\\x64\\signtool\.exe$" } |
                Sort-Object FullName -Descending
            if ($tools) {
                return $tools[0].FullName
            }
        }
    }

    $command = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }

    throw "SignTool was not found. Install the Windows SDK, then rerun this script."
}

$resolvedAppPath = Resolve-Path -LiteralPath $AppPath
$signTool = Find-SignTool
$files = Get-ChildItem -Path $resolvedAppPath -Recurse -File |
    Where-Object { $_.Extension -in ".exe", ".dll", ".pyd" }

if (-not $files) {
    throw "No .exe, .dll, or .pyd files were found in $resolvedAppPath"
}

Write-Host "Using SignTool: $signTool"
Write-Host "Signing $($files.Count) file(s) in $resolvedAppPath"

foreach ($file in $files) {
    $args = @("sign", "/fd", "SHA256", "/tr", $TimestampUrl, "/td", "SHA256", "/d", "FigureCheck")

    if ($PfxPath) {
        $resolvedPfx = Resolve-Path -LiteralPath $PfxPath
        $args += @("/f", $resolvedPfx)
        if ($env:FIGURECHECK_PFX_PASSWORD) {
            $args += @("/p", $env:FIGURECHECK_PFX_PASSWORD)
        }
    } elseif ($CertificateSubject) {
        $args += @("/n", $CertificateSubject)
    } else {
        $args += @("/a")
    }

    $args += $file.FullName
    & $signTool @args
}

Write-Host "Verifying signatures..."
foreach ($file in $files) {
    & $signTool verify /pa /all $file.FullName
}

Write-Host "Signed FigureCheck successfully."

$archivePath = "$($resolvedAppPath.Path).zip"
$checksumPath = "$archivePath.sha256.txt"
Compress-Archive -LiteralPath $resolvedAppPath.Path -DestinationPath $archivePath -CompressionLevel Optimal -Force
$hash = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
"$hash  $([System.IO.Path]::GetFileName($archivePath))" |
    Set-Content -LiteralPath $checksumPath -Encoding ASCII
Write-Host "Refreshed signed archive: $archivePath"
Write-Host "SHA-256: $hash"
