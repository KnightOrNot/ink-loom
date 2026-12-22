<#
.SYNOPSIS
    Merge markdown chapters under a book directory into .txt (default) or styled .pdf.
.DESCRIPTION
    Pure ASCII PowerShell 5.1+ script (safe without BOM).
    Recursively scans chapters under chapters/ (supporting both chapters/volNN/chNNN.md
    and legacy flat chapters/chNNN.md in natural volume and chapter order).
    Defaults to -Format txt (utf8 / utf8bom / gb18030).
    When -Format pdf is specified, renders HTML + CSS templates to PDF using native
    Windows Microsoft Edge or Google Chrome headless (--print-to-pdf) with zero external deps.
#>
param(
    [string]$BookDir = "",
    [string]$OutputPath = "",
    [ValidateSet("txt", "pdf")]
    [string]$Format = "txt",
    [ValidateSet("utf8", "utf8bom", "gb18030")]
    [string]$Encoding = "utf8",
    [string]$PdfTemplate = "classic-book",
    [string]$Author = "",
    [string]$AuthorConfigPath = "ink-loom.local.json",
    [string]$BrowserPath = "",
    [switch]$NoCover,
    [switch]$NoToc,
    [switch]$KeepHtml,
    [switch]$ListTemplates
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

function Read-Utf8Text {
    param([string]$FilePath)
    $bytes = [System.IO.File]::ReadAllBytes($FilePath)
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
        return [System.Text.Encoding]::UTF8.GetString($bytes, 3, $bytes.Length - 3)
    }
    return [System.Text.Encoding]::UTF8.GetString($bytes)
}

function Write-Utf8NoBom {
    param([string]$FilePath, [string]$Content)
    $fullPath = Resolve-FullPath -Path $FilePath
    $dir = [System.IO.Path]::GetDirectoryName($fullPath)
    if (-not [string]::IsNullOrEmpty($dir) -and -not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
    $enc = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($fullPath, $Content, $enc)
}

function Get-JsonPropValue {
    param($Obj, [string]$PropName, $DefaultValue = $null)
    if ($null -eq $Obj) { return $DefaultValue }
    $p = $Obj.PSObject.Properties[$PropName]
    if ($null -ne $p -and $null -ne $p.Value) {
        return $p.Value
    }
    return $DefaultValue
}

function Read-TemplateMetadata {
    param([string]$TemplateDir, [string]$FallbackName, [string]$SourceLabel)
    $defaultToc = [regex]::Unescape('\u76ee\u5f55')
    $meta = @{
        name                   = $FallbackName
        display_name           = $FallbackName
        description            = ""
        page_size              = "Custom"
        recommended_for        = ""
        toc_title              = $defaultToc
        show_cover             = $true
        show_toc               = $true
        show_volume_headers    = $true
        page_break_per_chapter = $true
        source                 = $SourceLabel
        dir                    = $TemplateDir
        css_path               = (Join-Path $TemplateDir "style.css")
    }
    $jsonPath = Join-Path $TemplateDir "template.json"
    if (Test-Path -LiteralPath $jsonPath -PathType Leaf) {
        $rawJson = Read-Utf8Text -FilePath $jsonPath
        $obj = $rawJson | ConvertFrom-Json
        $meta.name = [string](Get-JsonPropValue -Obj $obj -PropName "name" -DefaultValue $FallbackName)
        $meta.display_name = [string](Get-JsonPropValue -Obj $obj -PropName "display_name" -DefaultValue $meta.name)
        $meta.description = [string](Get-JsonPropValue -Obj $obj -PropName "description" -DefaultValue "")
        $meta.page_size = [string](Get-JsonPropValue -Obj $obj -PropName "page_size" -DefaultValue "Custom")
        $meta.recommended_for = [string](Get-JsonPropValue -Obj $obj -PropName "recommended_for" -DefaultValue "")
        $meta.toc_title = [string](Get-JsonPropValue -Obj $obj -PropName "toc_title" -DefaultValue $defaultToc)
        $meta.show_cover = [bool](Get-JsonPropValue -Obj $obj -PropName "show_cover" -DefaultValue $true)
        $meta.show_toc = [bool](Get-JsonPropValue -Obj $obj -PropName "show_toc" -DefaultValue $true)
        $meta.show_volume_headers = [bool](Get-JsonPropValue -Obj $obj -PropName "show_volume_headers" -DefaultValue $true)
        $meta.page_break_per_chapter = [bool](Get-JsonPropValue -Obj $obj -PropName "page_break_per_chapter" -DefaultValue $true)
    }
    return $meta
}

function Get-AvailablePdfTemplates {
    $templates = New-Object System.Collections.Specialized.OrderedDictionary
    $builtinRoot = Resolve-FullPath -Path (Join-Path $PSScriptRoot "..\resources\pdf-templates")
    if (Test-Path -LiteralPath $builtinRoot -PathType Container) {
        $dirs = @(Get-ChildItem -LiteralPath $builtinRoot -Directory | Sort-Object Name)
        foreach ($d in $dirs) {
            $css = Join-Path $d.FullName "style.css"
            if (Test-Path -LiteralPath $css -PathType Leaf) {
                $templates[$d.Name] = Read-TemplateMetadata -TemplateDir $d.FullName -FallbackName $d.Name -SourceLabel "builtin"
            }
        }
    }

    $wsRoot = Resolve-FullPath -Path "templates/pdf"
    if (Test-Path -LiteralPath $wsRoot -PathType Container) {
        $dirs = @(Get-ChildItem -LiteralPath $wsRoot -Directory | Sort-Object Name)
        foreach ($d in $dirs) {
            $css = Join-Path $d.FullName "style.css"
            if (Test-Path -LiteralPath $css -PathType Leaf) {
                $templates[$d.Name] = Read-TemplateMetadata -TemplateDir $d.FullName -FallbackName $d.Name -SourceLabel "workspace"
            }
        }
    }

    return $templates
}

function Resolve-PdfTemplate {
    param([string]$TemplateSpec)
    $avail = Get-AvailablePdfTemplates
    if ($avail.Contains($TemplateSpec)) {
        return $avail[$TemplateSpec]
    }

    $candidate = Resolve-FullPath -Path $TemplateSpec
    if (Test-Path -LiteralPath $candidate -PathType Container) {
        $css = Join-Path $candidate "style.css"
        if (Test-Path -LiteralPath $css -PathType Leaf) {
            $dirName = [System.IO.Path]::GetFileName($candidate.TrimEnd('\', '/'))
            return Read-TemplateMetadata -TemplateDir $candidate -FallbackName $dirName -SourceLabel "custom-dir"
        }
    }
    if (Test-Path -LiteralPath $candidate -PathType Leaf) {
        $parentDir = [System.IO.Path]::GetDirectoryName($candidate)
        $baseName = [System.IO.Path]::GetFileNameWithoutExtension($candidate)
        $meta = Read-TemplateMetadata -TemplateDir $parentDir -FallbackName $baseName -SourceLabel "custom-css"
        $meta.css_path = $candidate
        return $meta
    }

    $validNames = @($avail.Keys) -join ", "
    Write-Error "PDF template not found: '$TemplateSpec'. Available templates: $validNames"
    exit 1
}

function Find-HeadlessBrowser {
    param([string]$ExplicitPath)
    if (-not [string]::IsNullOrEmpty($ExplicitPath)) {
        $resolved = Resolve-FullPath -Path $ExplicitPath
        if (-not (Test-Path -LiteralPath $resolved -PathType Leaf)) {
            Write-Error "BrowserPath not found: $resolved"
            exit 1
        }
        return $resolved
    }

    $candidates = New-Object System.Collections.Generic.List[string]
    $pf86 = [Environment]::GetEnvironmentVariable("ProgramFiles(x86)")
    $pf = [Environment]::GetEnvironmentVariable("ProgramFiles")
    $localApp = [Environment]::GetEnvironmentVariable("LocalAppData")

    if (-not [string]::IsNullOrEmpty($pf86)) {
        $candidates.Add((Join-Path $pf86 "Microsoft\Edge\Application\msedge.exe"))
    }
    if (-not [string]::IsNullOrEmpty($pf)) {
        $candidates.Add((Join-Path $pf "Microsoft\Edge\Application\msedge.exe"))
        $candidates.Add((Join-Path $pf "Google\Chrome\Application\chrome.exe"))
    }
    if (-not [string]::IsNullOrEmpty($pf86)) {
        $candidates.Add((Join-Path $pf86 "Google\Chrome\Application\chrome.exe"))
    }
    if (-not [string]::IsNullOrEmpty($localApp)) {
        $candidates.Add((Join-Path $localApp "Google\Chrome\Application\chrome.exe"))
    }

    foreach ($c in $candidates) {
        if (Test-Path -LiteralPath $c -PathType Leaf) {
            return $c
        }
    }

    foreach ($cmdName in @("msedge", "chrome", "chromium")) {
        $cmd = Get-Command $cmdName -ErrorAction SilentlyContinue
        if ($null -ne $cmd -and -not [string]::IsNullOrEmpty($cmd.Source)) {
            return $cmd.Source
        }
    }

    Write-Error "No Chromium browser (Microsoft Edge or Google Chrome) found for PDF export. Install Edge/Chrome or pass -BrowserPath."
    exit 1
}

function Convert-HtmlEncode {
    param([string]$Text)
    if ([string]::IsNullOrEmpty($Text)) { return "" }
    return [System.Net.WebUtility]::HtmlEncode($Text)
}

function Convert-InlineMarkdownToHtml {
    param([string]$Text)
    $s = Convert-HtmlEncode -Text $Text
    $s = [regex]::Replace($s, '~~(.+?)~~', '<del>$1</del>')
    $s = [regex]::Replace($s, '\*\*(.+?)\*\*', '<strong>$1</strong>')
    $s = [regex]::Replace($s, '__(.+?)__', '<strong>$1</strong>')
    $s = [regex]::Replace($s, '\*(.+?)\*', '<em>$1</em>')
    $s = [regex]::Replace($s, '(?<![A-Za-z0-9_])_(.+?)_(?![A-Za-z0-9_])', '<em>$1</em>')
    return $s
}

function Strip-InlineMarkdown {
    param([string]$Line)
    $s = [regex]::Replace($Line, '^\s*(?:>\s*)+', '')
    $s = [regex]::Replace($s, '~~(.+?)~~', '$1')
    $s = [regex]::Replace($s, '\*\*(.+?)\*\*', '$1')
    $s = [regex]::Replace($s, '\*(.+?)\*', '$1')
    $s = [regex]::Replace($s, '__(.+?)__', '$1')
    $s = [regex]::Replace($s, '(?<![A-Za-z0-9_])_(.+?)_(?![A-Za-z0-9_])', '$1')
    return $s.TrimEnd()
}

function Resolve-BookTitle {
    param([string]$BookDirPath, [string]$FallbackName)
    $biblePath = Join-Path $BookDirPath "00-bible.md"
    if (Test-Path -LiteralPath $biblePath -PathType Leaf) {
        $raw = Read-Utf8Text -FilePath $biblePath
        $lines = ($raw -replace "`r`n", "`n" -replace "`r", "`n") -split "`n"
        foreach ($ln in $lines) {
            $t = $ln.Trim()
            if ($t -match '^#+\s+(.+)$') {
                $heading = $Matches[1].Trim()
                if ($heading -match '\u300a([^\u300b]+)\u300b') {
                    return $Matches[1].Trim()
                }
                return $heading
            }
        }
    }
    return $FallbackName
}

function Resolve-OrSaveAuthor {
    param([string]$ExplicitAuthor, [string]$ConfigPath, [bool]$RequireAuthor)
    $fullCfgPath = Resolve-FullPath -Path $ConfigPath
    $resolved = ""

    if (-not [string]::IsNullOrWhiteSpace($ExplicitAuthor)) {
        $resolved = $ExplicitAuthor.Trim()
        $cfgHash = @{}
        if (Test-Path -LiteralPath $fullCfgPath -PathType Leaf) {
            try {
                $existingRaw = Read-Utf8Text -FilePath $fullCfgPath
                if (-not [string]::IsNullOrWhiteSpace($existingRaw)) {
                    $existingObj = $existingRaw | ConvertFrom-Json
                    if ($null -ne $existingObj) {
                        foreach ($prop in $existingObj.PSObject.Properties) {
                            $cfgHash[$prop.Name] = $prop.Value
                        }
                    }
                }
            }
            catch {}
        }
        $cfgHash["author"] = $resolved
        Write-Utf8NoBom -FilePath $fullCfgPath -Content ($cfgHash | ConvertTo-Json -Depth 4)
        return $resolved
    }

    if (Test-Path -LiteralPath $fullCfgPath -PathType Leaf) {
        $rawCfg = Read-Utf8Text -FilePath $fullCfgPath
        if (-not [string]::IsNullOrWhiteSpace($rawCfg)) {
            $cfgObj = $rawCfg | ConvertFrom-Json
            $aVal = Get-JsonPropValue -Obj $cfgObj -PropName "author" -DefaultValue ""
            if (-not [string]::IsNullOrWhiteSpace([string]$aVal)) {
                $resolved = ([string]$aVal).Trim()
            }
        }
    }

    if ($RequireAuthor -and [string]::IsNullOrWhiteSpace($resolved)) {
        Write-Error -Message "AUTHOR_REQUIRED: Author name is not configured in '$fullCfgPath'. Ask the user for their author name and re-run with -Author '<name>' (it will be saved automatically to '$fullCfgPath')." -ErrorAction Continue
        exit 2
    }

    return $resolved
}

function Get-ChapterSortKey {
    param([string]$FileFullName, [string]$ChaptersRootNorm)
    $relPath = $FileFullName.Substring($ChaptersRootNorm.Length).TrimStart('\', '/')
    $parts = @($relPath -split '[\\/]' | Where-Object { -not [string]::IsNullOrEmpty($_) })
    if ($parts.Count -le 1) {
        $stem = [System.IO.Path]::GetFileNameWithoutExtension($FileFullName)
        return "0/" + ([regex]::Replace($stem, '\d+', { param($m) $m.Value.PadLeft(8, '0') })).ToLowerInvariant()
    }
    $normParts = New-Object System.Collections.Generic.List[string]
    for ($pIdx = 0; $pIdx -lt $parts.Count; $pIdx++) {
        $seg = $parts[$pIdx]
        if ($pIdx -eq ($parts.Count - 1)) {
            $seg = [System.IO.Path]::GetFileNameWithoutExtension($seg)
        }
        $padded = [regex]::Replace($seg, '\d+', { param($m) $m.Value.PadLeft(8, '0') })
        $normParts.Add($padded.ToLowerInvariant())
    }
    return "1/" + ($normParts -join "/")
}

function Resolve-FallbackVolumeName {
    param([string]$FileFullName, [string]$ChaptersRootNorm)
    $relPath = $FileFullName.Substring($ChaptersRootNorm.Length).TrimStart('\', '/')
    $parts = @($relPath -split '[\\/]' | Where-Object { -not [string]::IsNullOrEmpty($_) })
    if ($parts.Count -le 1) {
        return ""
    }
    $topDir = $parts[0]
    if ($topDir -imatch '^vol0*(\d+)$') {
        return ([regex]::Unescape('\u7b2c') + $Matches[1] + [regex]::Unescape('\u5377'))
    }
    if ($topDir -imatch '^vol0*(\d+)[-_.\s]+(.+)$') {
        return ([regex]::Unescape('\u7b2c') + $Matches[1] + [regex]::Unescape('\u5377\u00b7') + $Matches[2].Trim())
    }
    return $topDir
}

function Parse-ChapterForPdf {
    param([string]$FilePath, [string]$DefaultName, [string]$FallbackVolume = "")
    $raw = Read-Utf8Text -FilePath $FilePath
    $norm = $raw -replace "`r`n", "`n" -replace "`r", "`n"
    $lines = $norm -split "`n"

    $meta = @{}
    $startIdx = 0
    if ($lines.Count -gt 1 -and $lines[0].Trim() -eq "---") {
        for ($k = 1; $k -lt $lines.Count; $k++) {
            if ($lines[$k].Trim() -eq "---") {
                for ($m = 1; $m -lt $k; $m++) {
                    if ($lines[$m] -match '^\s*([A-Za-z0-9_-]+)\s*:\s*(.+?)\s*$') {
                        $key = $Matches[1].ToLowerInvariant()
                        $val = $Matches[2].Trim()
                        if (($val.StartsWith('"') -and $val.EndsWith('"')) -or ($val.StartsWith("'") -and $val.EndsWith("'"))) {
                            if ($val.Length -ge 2) { $val = $val.Substring(1, $val.Length - 2) }
                        }
                        $meta[$key] = $val
                    }
                }
                $startIdx = $k + 1
                break
            }
        }
    }

    $chapterTitle = ""
    $bodySb = New-Object System.Text.StringBuilder
    $inQuote = $false
    $nonWsChars = 0

    for ($i = $startIdx; $i -lt $lines.Count; $i++) {
        $rawLine = $lines[$i]
        $trimmed = $rawLine.Trim()

        if ([string]::IsNullOrEmpty($trimmed)) {
            if ($inQuote) {
                [void]$bodySb.AppendLine("</blockquote>")
                $inQuote = $false
            }
            continue
        }

        if ($trimmed -match '^([-*_]\s*){3,}$') {
            if ($inQuote) {
                [void]$bodySb.AppendLine("</blockquote>")
                $inQuote = $false
            }
            [void]$bodySb.AppendLine('<div class="scene-break" aria-hidden="true"></div>')
            continue
        }

        if ($trimmed -match '^(#+)\s+(.+)$') {
            $hashes = $Matches[1]
            $hText = $Matches[2].Trim()
            if ([string]::IsNullOrEmpty($chapterTitle) -and $hashes.Length -le 2) {
                $chapterTitle = $hText
                $nonWsChars += ([regex]::Replace($hText, '\s+', '')).Length
                continue
            }
            if ($inQuote) {
                [void]$bodySb.AppendLine("</blockquote>")
                $inQuote = $false
            }
            $nonWsChars += ([regex]::Replace((Strip-InlineMarkdown -Line $hText), '\s+', '')).Length
            [void]$bodySb.AppendLine("<h2 class=`"section-heading`">$(Convert-InlineMarkdownToHtml -Text $hText)</h2>")
            continue
        }

        if ($trimmed -match '^\s*(?:>\s*)+(.+)$') {
            $qText = $Matches[1].Trim()
            if (-not $inQuote) {
                [void]$bodySb.AppendLine("<blockquote>")
                $inQuote = $true
            }
            $nonWsChars += ([regex]::Replace((Strip-InlineMarkdown -Line $qText), '\s+', '')).Length
            [void]$bodySb.AppendLine("<p>$(Convert-InlineMarkdownToHtml -Text $qText)</p>")
            continue
        }

        if ($inQuote) {
            [void]$bodySb.AppendLine("</blockquote>")
            $inQuote = $false
        }

        $nonWsChars += ([regex]::Replace((Strip-InlineMarkdown -Line $trimmed), '\s+', '')).Length
        [void]$bodySb.AppendLine("<p>$(Convert-InlineMarkdownToHtml -Text $trimmed)</p>")
    }

    if ($inQuote) {
        [void]$bodySb.AppendLine("</blockquote>")
    }

    if ([string]::IsNullOrEmpty($chapterTitle)) {
        if ($meta.ContainsKey("title") -and -not [string]::IsNullOrEmpty($meta["title"])) {
            $chapterTitle = $meta["title"]
        } else {
            $chapterTitle = $DefaultName
        }
    }

    $volumeName = if ($meta.ContainsKey("volume") -and -not [string]::IsNullOrWhiteSpace($meta["volume"])) {
        $meta["volume"]
    } elseif (-not [string]::IsNullOrWhiteSpace($FallbackVolume)) {
        $FallbackVolume
    } else {
        ""
    }

    return @{
        title     = $chapterTitle
        volume    = $volumeName
        volume_id = ""
        body_html = $bodySb.ToString()
        chars     = $nonWsChars
    }
}

if ($ListTemplates) {
    $avail = Get-AvailablePdfTemplates
    Write-Output "=== Available PDF Templates ==="
    foreach ($key in $avail.Keys) {
        $t = $avail[$key]
        Write-Output ("- {0} [{1}] | {2} | {3}" -f $t.name, $t.source, $t.page_size, $t.display_name)
        if (-not [string]::IsNullOrEmpty($t.description)) {
            Write-Output ("  {0}" -f $t.description)
        }
        if (-not [string]::IsNullOrEmpty($t.recommended_for)) {
            Write-Output ("  Recommended: {0}" -f $t.recommended_for)
        }
    }
    exit 0
}

if ([string]::IsNullOrEmpty($BookDir)) {
    Write-Error "BookDir is required unless -ListTemplates is specified."
    exit 1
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
$defaultExt = if ($Format -eq "pdf") { ".pdf" } else { ".txt" }

if ([string]::IsNullOrEmpty($OutputPath)) {
    $exportDir = Join-Path $BookDir "export"
    if (-not (Test-Path -LiteralPath $exportDir)) {
        New-Item -ItemType Directory -Path $exportDir -Force | Out-Null
    }
    $OutputPath = Join-Path $exportDir ($bookName + $defaultExt)
} else {
    $OutputPath = Resolve-FullPath -Path $OutputPath
    $outParent = [System.IO.Path]::GetDirectoryName($OutputPath)
    if (-not [string]::IsNullOrEmpty($outParent) -and -not (Test-Path -LiteralPath $outParent)) {
        New-Item -ItemType Directory -Path $outParent -Force | Out-Null
    }
}

$chaptersDirNorm = (Resolve-Path -LiteralPath $chaptersDir).Path.TrimEnd('\', '/')
$chapterFiles = @(
    Get-ChildItem -LiteralPath $chaptersDirNorm -Filter "*.md" -File -Recurse |
    Where-Object { $_.Name -ine "README.md" } |
    Sort-Object { Get-ChapterSortKey -FileFullName $_.FullName -ChaptersRootNorm $chaptersDirNorm }
)

if ($chapterFiles.Count -eq 0) {
    Write-Error "No .md chapters found in: $chaptersDir"
    exit 1
}

if ($Format -eq "txt") {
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
            $line = Strip-InlineMarkdown -Line $line
            $chapterLines.Add($line)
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

    Write-Output ("Exported: {0} | Format: txt | Chapters: {1} | Non-WS Chars: {2} | Encoding: {3}" -f `
        $OutputPath, $chapterFiles.Count, $totalNonWs, $Encoding)
    exit 0
}

# PDF export workflow
$tpl = Resolve-PdfTemplate -TemplateSpec $PdfTemplate
$showCover = $tpl.show_cover -and (-not $NoCover)
$showToc = $tpl.show_toc -and (-not $NoToc)
$showVolumes = [bool]$tpl.show_volume_headers
$pageBreakChapters = [bool]$tpl.page_break_per_chapter

$resolvedAuthor = Resolve-OrSaveAuthor -ExplicitAuthor $Author -ConfigPath $AuthorConfigPath -RequireAuthor $showCover
$browserExe = Find-HeadlessBrowser -ExplicitPath $BrowserPath
$bookTitle = Resolve-BookTitle -BookDirPath $BookDir -FallbackName $bookName

$parsedChapters = New-Object System.Collections.Generic.List[hashtable]
$totalNonWs = 0
foreach ($cf in $chapterFiles) {
    $fallbackVol = Resolve-FallbackVolumeName -FileFullName $cf.FullName -ChaptersRootNorm $chaptersDirNorm
    $chData = Parse-ChapterForPdf -FilePath $cf.FullName -DefaultName $cf.BaseName -FallbackVolume $fallbackVol
    $totalNonWs += $chData.chars
    $parsedChapters.Add($chData)
}

$volIdx = 0
$prevVol = ""
foreach ($ch in $parsedChapters) {
    if ($showVolumes -and -not [string]::IsNullOrEmpty($ch.volume) -and $ch.volume -ne $prevVol) {
        $volIdx++
        $ch["volume_id"] = "vol-$volIdx"
        $prevVol = $ch.volume
    }
}

$cssRaw = Read-Utf8Text -FilePath $tpl.css_path
$cssBookTitle = $bookTitle.Replace('\', '\\').Replace('"', '\"').Replace("`r", " ").Replace("`n", " ")
$cssContent = $cssRaw.Replace("{{BOOK_TITLE}}", $cssBookTitle)

$htmlSb = New-Object System.Text.StringBuilder
[void]$htmlSb.AppendLine('<!DOCTYPE html>')
[void]$htmlSb.AppendLine('<html lang="zh-CN">')
[void]$htmlSb.AppendLine('<head>')
[void]$htmlSb.AppendLine('<meta charset="utf-8">')
[void]$htmlSb.AppendLine("<title>$(Convert-HtmlEncode -Text $bookTitle)</title>")
[void]$htmlSb.AppendLine('<style>')
[void]$htmlSb.AppendLine($cssContent)
[void]$htmlSb.AppendLine('</style>')
[void]$htmlSb.AppendLine('</head>')

$bodyClass = if ($pageBreakChapters) { 'page-break-chapters' } else { '' }
[void]$htmlSb.AppendLine("<body class=`"$bodyClass`">")

if ($showCover) {
    [void]$htmlSb.AppendLine('<section class="cover-page">')
    [void]$htmlSb.AppendLine('  <div class="cover-inner">')
    [void]$htmlSb.AppendLine("    <h1 class=`"cover-title`">$(Convert-HtmlEncode -Text $bookTitle)</h1>")
    [void]$htmlSb.AppendLine("    <p class=`"cover-author`">$(Convert-HtmlEncode -Text $resolvedAuthor)</p>")
    [void]$htmlSb.AppendLine('  </div>')
    [void]$htmlSb.AppendLine('</section>')
}

if ($showToc) {
    [void]$htmlSb.AppendLine('<nav class="toc-page">')
    [void]$htmlSb.AppendLine("  <h2 class=`"toc-heading`">$(Convert-HtmlEncode -Text $tpl.toc_title)</h2>")
    [void]$htmlSb.AppendLine('  <ol class="toc-list">')
    for ($idx = 0; $idx -lt $parsedChapters.Count; $idx++) {
        $ch = $parsedChapters[$idx]
        $chId = "ch-$($idx + 1)"
        if ($showVolumes -and -not [string]::IsNullOrEmpty($ch.volume_id)) {
            [void]$htmlSb.AppendLine("    <li class=`"toc-volume`"><a href=`"#$($ch.volume_id)`">$(Convert-HtmlEncode -Text $ch.volume)</a></li>")
        }
        [void]$htmlSb.AppendLine("    <li class=`"toc-item`"><a href=`"#$chId`">$(Convert-HtmlEncode -Text $ch.title)</a></li>")
    }
    [void]$htmlSb.AppendLine('  </ol>')
    [void]$htmlSb.AppendLine('</nav>')
}

for ($idx = 0; $idx -lt $parsedChapters.Count; $idx++) {
    $ch = $parsedChapters[$idx]
    $chId = "ch-$($idx + 1)"
    $hasVolDivider = $showVolumes -and (-not [string]::IsNullOrEmpty($ch.volume_id))
    if ($hasVolDivider) {
        $volStyle = if ((-not $showCover) -and (-not $showToc) -and ($idx -eq 0)) { ' style="page-break-before: auto; break-before: auto;"' } else { '' }
        [void]$htmlSb.AppendLine("<section class=`"volume-page`" id=`"$($ch.volume_id)`"$volStyle>")
        [void]$htmlSb.AppendLine('  <div class="volume-inner">')
        [void]$htmlSb.AppendLine("    <h1 class=`"volume-title`">$(Convert-HtmlEncode -Text $ch.volume)</h1>")
        [void]$htmlSb.AppendLine('  </div>')
        [void]$htmlSb.AppendLine('</section>')
    }

    $chClasses = New-Object System.Collections.Generic.List[string]
    $chClasses.Add("chapter")
    if ($idx -eq 0) { $chClasses.Add("first-chapter") }
    if ($hasVolDivider) { $chClasses.Add("after-volume") }
    $chClassStr = $chClasses -join " "

    [void]$htmlSb.AppendLine("<article class=`"$chClassStr`" id=`"$chId`">")
    [void]$htmlSb.AppendLine("  <h1 class=`"chapter-title`">$(Convert-HtmlEncode -Text $ch.title)</h1>")
    [void]$htmlSb.AppendLine('  <div class="chapter-body">')
    [void]$htmlSb.AppendLine($ch.body_html)
    [void]$htmlSb.AppendLine('  </div>')
    [void]$htmlSb.AppendLine('</article>')
}

[void]$htmlSb.AppendLine('</body>')
[void]$htmlSb.AppendLine('</html>')

$tempWork = Join-Path ([System.IO.Path]::GetTempPath()) ("ink-loom-pdf-" + [System.Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tempWork -Force | Out-Null
$tempHtml = Join-Path $tempWork "book.html"
$tempPdf = Join-Path $tempWork "book.pdf"
$tempProfile = Join-Path $tempWork "browser-profile"
$stdoutLog = Join-Path $tempWork "stdout.log"
$stderrLog = Join-Path $tempWork "stderr.log"

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$htmlFinal = $htmlSb.ToString()
[System.IO.File]::WriteAllText($tempHtml, $htmlFinal, $utf8NoBom)

if ($KeepHtml) {
    $keepHtmlPath = [System.IO.Path]::ChangeExtension($OutputPath, ".html")
    [System.IO.File]::WriteAllText($keepHtmlPath, $htmlFinal, $utf8NoBom)
}

try {
    $fileUri = ([System.Uri]$tempHtml).AbsoluteUri
    $argsList = @(
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--disable-crash-reporter",
        "--allow-file-access-from-files",
        "--user-data-dir=`"$tempProfile`"",
        "--no-pdf-header-footer",
        "--print-to-pdf=`"$tempPdf`"",
        "`"$fileUri`""
    )

    $proc = Start-Process -FilePath $browserExe -ArgumentList $argsList -PassThru -NoNewWindow -RedirectStandardOutput $stdoutLog -RedirectStandardError $stderrLog
    $null = $proc.Handle
    $finished = $proc.WaitForExit(60000)

    if (-not $finished) {
        try { $proc.Kill() } catch {}
        Write-Error "Headless browser PDF rendering timed out after 60s. Note: sandboxed terminals may block Chromium headless; retry outside sandbox."
        exit 1
    }

    if (-not (Test-Path -LiteralPath $tempPdf -PathType Leaf)) {
        $errMsg = if (Test-Path -LiteralPath $stderrLog) { (Get-Content -LiteralPath $stderrLog -Raw) } else { "" }
        Write-Error "PDF generation failed (exit code $($proc.ExitCode)). $errMsg"
        exit 1
    }

    $pdfBytes = [System.IO.File]::ReadAllBytes($tempPdf)
    if ($pdfBytes.Length -lt 5 -or [System.Text.Encoding]::ASCII.GetString($pdfBytes, 0, 5) -ne "%PDF-") {
        Write-Error "Generated file is not a valid PDF."
        exit 1
    }

    [System.IO.File]::Copy($tempPdf, $OutputPath, $true)
}
finally {
    Remove-Item -LiteralPath $tempWork -Recurse -Force -ErrorAction SilentlyContinue
}

Write-Output ("Exported: {0} | Format: pdf | Template: {1} | Chapters: {2} | Non-WS Chars: {3}" -f `
    $OutputPath, $tpl.name, $parsedChapters.Count, $totalNonWs)
