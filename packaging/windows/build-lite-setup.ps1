# SPDX-License-Identifier: GPL-3.0-or-later
# Build the installer from the published, verified Windows ZIP without rebuilding Rust.
[CmdletBinding()]
param(
    [string]$Compiler = 'ISCC.exe',
    [string]$Archive,
    [string]$OutputDir,
    [string]$BuildDir
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
if (-not $Archive) { $Archive = Join-Path $repo 'dist\YapfastLite-Windows-x64.zip' }
if (-not $OutputDir) { $OutputDir = Join-Path $repo 'dist' }
if (-not $BuildDir) { $BuildDir = Join-Path $repo 'target\lite-installer' }
$compilerPath = (Get-Command -Name $Compiler -CommandType Application -ErrorAction Stop | Select-Object -First 1).Source
$Archive = (Resolve-Path -LiteralPath $Archive).Path
$icon = Join-Path $repo 'assets\icons\app\yapfast.ico'
$version = '0.5.1-lite.1'
$exeHash = '4aa047b5457087b4361e84ac6c1d2c3ca5d31f589aa40097bcae450f1628764d'
$zipHash = 'c295fa3398c4aca960a35f9564d715d2c5669ae69179056e72edbfffa946a2d2'
$iconHash = 'd5a9f71c086d84b2046b58e85686824b5ecde43fd852908d40083798ac93d7fd'

function Assert-BuildFile([string]$Path, [string]$Expected) {
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Expected) {
        throw "Unexpected SHA-256 for $Path"
    }
}

Assert-BuildFile $Archive $zipHash
Assert-BuildFile $icon $iconHash
foreach ($folder in @($BuildDir, $OutputDir)) {
    if (-not (Test-Path -LiteralPath $folder)) { New-Item -ItemType Directory -Path $folder | Out-Null }
}
$BuildDir = (Resolve-Path -LiteralPath $BuildDir).Path
$OutputDir = (Resolve-Path -LiteralPath $OutputDir).Path
$payload = Join-Path $BuildDir 'YapfastLite'
if (-not (Test-Path -LiteralPath $payload)) {
    Expand-Archive -LiteralPath $Archive -DestinationPath $BuildDir
}

# A shared build directory is safe to reuse only if every member still matches.
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::OpenRead($Archive)
try {
    if ($zip.Entries.Count -ne 8) { throw 'Expected eight portable files.' }
    $hasher = [Security.Cryptography.SHA256]::Create()
    try {
        foreach ($member in $zip.Entries) {
            if ($member.FullName -notmatch '^YapfastLite/[\w.-]+$') { throw 'Unexpected ZIP member' }
            $stream = $member.Open()
            try { $ref = [BitConverter]::ToString($hasher.ComputeHash($stream)).Replace('-', '') }
            finally { $stream.Dispose() }
            Assert-BuildFile (Join-Path $payload $member.Name) $ref
        }
    } finally { $hasher.Dispose() }
} finally { $zip.Dispose() }
Assert-BuildFile (Join-Path $payload 'YapfastLite.exe') $exeHash
$meta = Get-Content -LiteralPath (Join-Path $payload 'BUILD.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if ($meta.version -ne $version -or $meta.exe_sha256 -ne $exeHash -or ($meta.features -join ',') -ne 'desktop,discord') {
    throw 'Unrecognized build metadata.'
}
Copy-Item -LiteralPath $icon -Destination (Join-Path $BuildDir 'yapfast.ico')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'lite-quick-start.txt') -Destination (Join-Path $BuildDir 'QuickStart.txt')

# The original icon includes a lossless 256 px PNG. Use it for both wizard themes.
$ico = [IO.File]::ReadAllBytes($icon)
$png = Join-Path $BuildDir 'logo.png'
$found = $false
for ($i = 0; $i -lt [BitConverter]::ToUInt16($ico, 4); $i++) {
    $at = 6 + $i * 16
    $len = [BitConverter]::ToInt32($ico, $at + 8)
    $pos = [BitConverter]::ToInt32($ico, $at + 12)
    if ($ico[$at] -eq 0 -and $ico[$at+1] -eq 0 -and $ico[$pos] -eq 137) {
        [IO.File]::WriteAllBytes($png, [byte[]]$ico[$pos..($pos+$len-1)])
        $found = $true
        break
    }
}
if (-not $found) { throw 'App icon has no suitable PNG entry.' }

# 4x wizard side panel with the same aspect ratio as Inno Setup's welcome page.
Add-Type -AssemblyName System.Drawing
$width = 656
$height = 1256
$canvas = [Drawing.Bitmap]::new($width, $height)
$g = [Drawing.Graphics]::FromImage($canvas)
$logo = [Drawing.Image]::FromFile($png)
function Get-PanelColor([string]$hex) { [Drawing.ColorTranslator]::FromHtml($hex) }
function Write-PanelLine([string]$text, [string]$family, [int]$size, [string]$color, [int]$y, [Drawing.FontStyle]$style) {
    $font = [Drawing.Font]::new($family, $size, $style, [Drawing.GraphicsUnit]::Pixel)
    $brush = [Drawing.SolidBrush]::new((Get-PanelColor $color))
    $fmt = [Drawing.StringFormat]::new()
    $fmt.Alignment = [Drawing.StringAlignment]::Center
    $fmt.LineAlignment = [Drawing.StringAlignment]::Center
    try { $g.DrawString($text, $font, $brush, [Drawing.RectangleF]::new(0, $y-90, $width, 180), $fmt) }
    finally { $fmt.Dispose(); $brush.Dispose(); $font.Dispose() }
}
try {
    $g.SmoothingMode = [Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $bg = [Drawing.Drawing2D.LinearGradientBrush]::new(
        [Drawing.Point]::new(0, 0), [Drawing.Point]::new(160, $height),
        (Get-PanelColor '#17192C'), (Get-PanelColor '#292558'))
    $bg.WrapMode = [Drawing.Drawing2D.WrapMode]::TileFlipXY
    $g.FillRectangle($bg, 0, 0, $width, $height)
    $bg.Dispose()
    foreach ($r in @(186, 246, 306, 366, 426)) {
        $ring = [Drawing.Pen]::new([Drawing.Color]::FromArgb(34, 169, 160, 255), 2.2)
        $g.DrawEllipse($ring, 328-$r, 370-$r, $r*2, $r*2)
        $ring.Dispose()
    }
    $glow = [Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(48, 112, 110, 240))
    $g.FillEllipse($glow, 142, 184, 372, 372)
    $glow.Dispose()
    $g.DrawImageUnscaled($logo, 200, 242)
    Write-PanelLine 'Yapfast' 'Segoe UI' 110 '#FFFFFF' 719 Bold
    Write-PanelLine 'Lite' 'Segoe UI' 97 '#FFC75C' 835 Bold
    $g.TranslateTransform(328, 1038)
    for ($n=-17; $n -le 17; $n++) {
        $level = 12 + 58 * [Math]::Pow([Math]::Cos($n * 0.41),2) * [Math]::Exp(-$n*$n/130.0)
        $pen = [Drawing.Pen]::new([Drawing.Color]::FromArgb((220-[Math]::Abs($n)*9),163,158,255), 8)
        $pen.StartCap = [Drawing.Drawing2D.LineCap]::Round
        $pen.EndCap = [Drawing.Drawing2D.LineCap]::Round
        $g.DrawLine($pen,[float]($n*16),[float](-$level),[float]($n*16),[float]$level)
        $pen.Dispose()
    }
    $g.ResetTransform()
    Write-PanelLine 'Windows  x64' 'Segoe UI' 42 '#D4D2FF' 1177 Regular
    $canvas.Save((Join-Path $BuildDir 'panel.png'), [Drawing.Imaging.ImageFormat]::Png)
} finally {
    $logo.Dispose()
    $g.Dispose()
    $canvas.Dispose()
}

$iss = Join-Path $PSScriptRoot 'yapfast-lite.iss'
& $compilerPath "--define=Payload=$payload" "--define=BuildArt=$BuildDir" "--output-dir=$OutputDir" $iss
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed with status $LASTEXITCODE." }
$result = Join-Path $OutputDir 'YapfastLite-Setup-x64.exe'
$hash = (Get-FileHash -LiteralPath $result -Algorithm SHA256).Hash.ToLowerInvariant()
[IO.File]::WriteAllText("$result.sha256", "$hash  YapfastLite-Setup-x64.exe" + [Environment]::NewLine, [Text.Encoding]::ASCII)
Write-Host "Setup SHA-256 $hash"
