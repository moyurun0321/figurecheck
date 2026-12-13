param([switch]$PublishAssets)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path "$PSScriptRoot\..").Path
$compiler = "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$web = Join-Path $root "src\figurecheck\web\static"
$metadata = Get-Content -Raw "$root\src\figurecheck\__init__.py"
if ($metadata -notmatch '__version__ = "(\d+\.\d+\.\d+)"') { throw "Missing version" }
$version = $Matches[1]
if ($metadata -notmatch '__build_timestamp__ = "(\d{8}-\d{6})"') { throw "Missing build" }
$build = $Matches[1]
$out = Join-Path $root "output\online-$version"
New-Item -ItemType Directory -Path $out -Force | Out-Null
$exe = Join-Path $out "FigureCheck-v$version.exe"
$icon = Join-Path $out "FigureCheck.ico"

# Package the existing brand mark as a PNG-compressed Windows icon.
Add-Type -AssemblyName System.Drawing
$logo = [Drawing.Image]::FromFile("$web\favicon.png")
$bitmap = [Drawing.Bitmap]::new($logo, 256, 256)
$png = [IO.MemoryStream]::new()
$writer = [IO.BinaryWriter]::new([IO.File]::Create($icon))
try {
    $bitmap.Save($png, [Drawing.Imaging.ImageFormat]::Png)
    $writer.Write([byte[]](0,0,1,0,1,0,0,0,0,0,1,0,32,0))
    $writer.Write([int]$png.Length)
    $writer.Write([int]22)
    $writer.Write($png.ToArray())
} finally {
    $writer.Dispose()
    $png.Dispose()
    $bitmap.Dispose()
    $logo.Dispose()
}
$info = Join-Path $out 'Version.cs'
@"
using System.Reflection;
[assembly: AssemblyTitle("FigureCheck")]
[assembly: AssemblyProduct("FigureCheck")]
[assembly: AssemblyDescription("FigureCheck online workspace ($build)")]
[assembly: AssemblyVersion("$version.0")]
[assembly: AssemblyFileVersion("$version.0")]
"@ | Set-Content -LiteralPath $info -Encoding ASCII
& $compiler /nologo /target:winexe /platform:anycpu /optimize+ "/win32icon:$icon" "/out:$exe" /reference:System.Windows.Forms.dll "$PSScriptRoot\windows\FigureCheck.cs" $info
if ($LASTEXITCODE -ne 0) { throw "Windows compilation failed" }
$sha = (Get-FileHash -Algorithm SHA256 -LiteralPath $exe).Hash.ToLowerInvariant()
"$sha  FigureCheck-v$version.exe" | Set-Content -LiteralPath "$exe.sha256.txt" -Encoding ASCII
if ($PublishAssets) {
    $target = Join-Path $web 'windows'
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    Copy-Item -LiteralPath $exe -Destination "$target\FigureCheck.exe"
    [ordered]@{version=$version; build=$build; sha256=$sha} | ConvertTo-Json | Set-Content -LiteralPath "$target\release.json" -Encoding ASCII
}
Write-Output "$exe  SHA256: $sha"
