<#
.SYNOPSIS
    Merge markdown chapters under a book directory into a clean plain-text .txt novel.
.DESCRIPTION
    Pure ASCII PowerShell 5.1+ script (safe without BOM). Uses natural numeric chapter sorting,
    strips YAML frontmatter and inline markdown emphasis, and supports utf8 / utf8bom / gb18030 output.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$BookDir,
    [string]$OutputPath = "",
    [ValidateSet("utf8", "utf8bom", "gb18030")]
    [string]$Encoding = "utf8"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Resolve-FullPath {
    param([string]$Path)
    return $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path)
}

function Get-Gb18030Encoding {
    if ($PSVersionTable.PSVersion.Major -ge 6) {
        [System.Text.Encoding]::RegisterProvider([System.Text.CodePagesEncodingProvider]::Instance)
    }
    return [System.Text.Encoding]::GetEncoding(54936)
}

$BookDir = Resolve-FullPath -Path $BookDir
if (-not (Test-Path -LiteralPath $BookDir)) {
    Write-Error "BookDir not found: $BookDir"
    exit 1
}

$chaptersDir = Join-Path $BookDir "chapters"
if (-not (Test-Path -LiteralPath $chaptersDir)) {
    Write-Error "chapters/ directory not found inside: $BookDir"
    exit 1
}

$bookName = [System.IO.Path]::GetFileName((Resolve-Path -LiteralPath $BookDir).Path.TrimEnd('\', '/'))
if ([string]::IsNullOrEmpty($OutputPath)) {
    $exportDir = Join-Path $BookDir "export"
    if (-not (Test-Path -LiteralPath $exportDir)) {
        New-Item -ItemType Directory -Path $exportDir -Force | Out-Null
    }
    $OutputPath = Join-Path $exportDir ($bookName + ".txt")
} else {
    $OutputPath = Resolve-FullPath -Path $OutputPath
    $outParent = [System.IO.Path]::GetDirectoryName($OutputPath)
    if (-not [string]::IsNullOrEmpty($outParent) -and -not (Test-Path -LiteralPath $outParent)) {
        New-Item -ItemType Directory -Path $outParent -Force | Out-Null
    }
}

$chapterFiles = @(Get-ChildItem -LiteralPath $chaptersDir -Filter "*.md" -File | Sort-Object {
    [regex]::Replace($_.BaseName, '\d+', { param($m) $m.Value.PadLeft(8, '0') })
})

if ($chapterFiles.Count -eq 0) {
    Write-Error "No .md chapters found in: $chaptersDir"
    exit 1
}

function Read-Utf8Text {
    param([string]$FilePath)
    $bytes = [System.IO.File]::ReadAllBytes($FilePath)
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
        return [System.Text.Encoding]::UTF8.GetString($bytes, 3, $bytes.Length - 3)
    }
    return [System.Text.Encoding]::UTF8.GetString($bytes)
}

$sb = New-Object System.Text.StringBuilder
$totalNonWs = 0

foreach ($cf in $chapterFiles) {
    $raw = Read-Utf8Text -FilePath $cf.FullName
    $norm = $raw -replace "`r`n", "`n" -replace "`r", "`n"
    $lines = $norm -split "`n"

    $startIdx = 0
    if ($lines.Count -gt 1 -and $lines[0].Trim() -eq "---") {
        for ($k = 1; $k -lt $lines.Count; $k++) {
            if ($lines[$k].Trim() -eq "---") {
                $startIdx = $k + 1
                break
            }
        }
    }

    $chapterLines = New-Object System.Collections.Generic.List[string]
    for ($i = $startIdx; $i -lt $lines.Count; $i++) {
        $line = $lines[$i]
        $trimmed = $line.Trim()
        if ($trimmed -match '^([-*_]\s*){3,}$') {
            $chapterLines.Add("***")
            continue
        }
        if ($trimmed -match '^#+\s+(.+)$') {
            $line = $Matches[1].Trim()
        }
        # Strip blockquote marker and inline markdown formatting (**bold**, *italic*, __bold__, _italic_, ~~strike~~)
        $line = [regex]::Replace($line, '^\s*(?:>\s*)+', '')
        $line = [regex]::Replace($line, '~~(.+?)~~', '$1')
        $line = [regex]::Replace($line, '\*\*(.+?)\*\*', '$1')
        $line = [regex]::Replace($line, '\*(.+?)\*', '$1')
        $line = [regex]::Replace($line, '__(.+?)__', '$1')
        $line = [regex]::Replace($line, '(?<![A-Za-z0-9_])_(.+?)_(?![A-Za-z0-9_])', '$1')
        $chapterLines.Add($line.TrimEnd())
    }

    $chapterText = ($chapterLines -join "`r`n").Trim()
    $cleanChars = [regex]::Replace($chapterText, '\s+', '').Length
    $totalNonWs += $cleanChars

    [void]$sb.Append($chapterText)
    [void]$sb.Append("`r`n`r`n`r`n")
}

$outEnc = switch ($Encoding) {
    "utf8"    { New-Object System.Text.UTF8Encoding($false) }
    "utf8bom" { New-Object System.Text.UTF8Encoding($true) }
    "gb18030" { Get-Gb18030Encoding }
}

[System.IO.File]::WriteAllText($OutputPath, $sb.ToString().TrimEnd() + "`r`n", $outEnc)

Write-Output ("Exported: {0} | Chapters: {1} | Non-WS Chars: {2} | Encoding: {3}" -f `
    $OutputPath, $chapterFiles.Count, $totalNonWs, $Encoding)
