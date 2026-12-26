<#
.SYNOPSIS
    Scan reference .txt novel(s) for public-domain traditional Chinese cultural motifs.
.DESCRIPTION
    Pure ASCII PowerShell 5.1+ script (safe without BOM).
    Auto-detects UTF-8 BOM / UTF-16 LE / UTF-16 BE / strict UTF-8 / GB18030,
    scans a single .txt file or directory recursively against knowledge_seeds.json,
    optionally diffs matches against an existing knowledge/ directory (-KnowledgeDir / -NewOnly),
    and outputs categorized term frequencies as Markdown/text or JSON.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$CorpusPath,
    [string]$SeedsPath = "",
    [string]$KnowledgeDir = "",
    [switch]$NewOnly,
    [int]$MinCount = 1,
    [int]$TopPerCategory = 40,
    [string]$OutputPath = "",
    [switch]$Json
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

function Read-TextAuto {
    param([string]$FilePath)
    $bytes = [System.IO.File]::ReadAllBytes($FilePath)
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
        return @{ Text = [System.Text.Encoding]::UTF8.GetString($bytes, 3, $bytes.Length - 3); Encoding = "utf8bom" }
    }
    if ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) {
        return @{ Text = [System.Text.Encoding]::Unicode.GetString($bytes, 2, $bytes.Length - 2); Encoding = "utf16le" }
    }
    if ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFE -and $bytes[1] -eq 0xFF) {
        return @{ Text = [System.Text.Encoding]::BigEndianUnicode.GetString($bytes, 2, $bytes.Length - 2); Encoding = "utf16be" }
    }
    $utf8Strict = New-Object System.Text.UTF8Encoding($false, $true)
    try {
        return @{ Text = $utf8Strict.GetString($bytes); Encoding = "utf8" }
    }
    catch {
        $gb = Get-Gb18030Encoding
        return @{ Text = $gb.GetString($bytes); Encoding = "gb18030" }
    }
}

function Read-Utf8NoBom {
    param([string]$FilePath)
    $bytes = [System.IO.File]::ReadAllBytes($FilePath)
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
        return [System.Text.Encoding]::UTF8.GetString($bytes, 3, $bytes.Length - 3)
    }
    return [System.Text.Encoding]::UTF8.GetString($bytes)
}

function Write-Utf8NoBom {
    param([string]$FilePath, [string]$Content)
    $full = Resolve-FullPath -Path $FilePath
    $parent = [System.IO.Path]::GetDirectoryName($full)
    if (-not [string]::IsNullOrEmpty($parent) -and -not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    $enc = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($full, $Content, $enc)
}

$CorpusPath = Resolve-FullPath -Path $CorpusPath
if (-not (Test-Path -LiteralPath $CorpusPath)) {
    Write-Error "CorpusPath not found: $CorpusPath"
    exit 1
}

if ([string]::IsNullOrEmpty($SeedsPath)) {
    $SeedsPath = Join-Path $PSScriptRoot "..\resources\knowledge_seeds.json"
}
$SeedsPath = Resolve-FullPath -Path $SeedsPath
if (-not (Test-Path -LiteralPath $SeedsPath -PathType Leaf)) {
    Write-Error "SeedsPath not found: $SeedsPath"
    exit 1
}

$hasKnowledgeDir = $false
$resolvedKnowledgeDir = ""
$knowledgeFileCount = 0
$existingIndexText = ""
if (-not [string]::IsNullOrEmpty($KnowledgeDir)) {
    $resolvedKnowledgeDir = Resolve-FullPath -Path $KnowledgeDir
    if (-not (Test-Path -LiteralPath $resolvedKnowledgeDir -PathType Container)) {
        Write-Error "KnowledgeDir not found: $resolvedKnowledgeDir"
        exit 1
    }
    $hasKnowledgeDir = $true
    $idxSb = New-Object System.Text.StringBuilder
    $kFiles = @(Get-ChildItem -LiteralPath $resolvedKnowledgeDir -Filter "*.md" -File | Where-Object { $_.Name -ine "INDEX.md" } | Sort-Object Name)
    $knowledgeFileCount = $kFiles.Count
    foreach ($kf in $kFiles) {
        $kRaw = Read-Utf8NoBom -FilePath $kf.FullName
        foreach ($hm in [regex]::Matches($kRaw, '(?m)^##\s+([^\r\n]+)')) {
            [void]$idxSb.AppendLine($hm.Groups[1].Value)
        }
        foreach ($bm in [regex]::Matches($kRaw, '\*\*([^*\r\n]{1,40})\*\*')) {
            [void]$idxSb.AppendLine($bm.Groups[1].Value)
        }
    }
    $existingIndexText = $idxSb.ToString()
}

$targetFiles = New-Object System.Collections.Generic.List[System.IO.FileInfo]
if (Test-Path -LiteralPath $CorpusPath -PathType Container) {
    $found = @(Get-ChildItem -LiteralPath $CorpusPath -Filter "*.txt" -File -Recurse | Sort-Object FullName)
    foreach ($f in $found) { $targetFiles.Add($f) }
} else {
    $targetFiles.Add((Get-Item -LiteralPath $CorpusPath))
}

if ($targetFiles.Count -eq 0) {
    Write-Error "No .txt files found in: $CorpusPath"
    exit 1
}

$seedsObj = (Read-Utf8NoBom -FilePath $SeedsPath) | ConvertFrom-Json
if ($null -eq $seedsObj.PSObject.Properties['categories']) {
    Write-Error "Invalid seeds file (missing categories): $SeedsPath"
    exit 1
}

$fileSummaries = New-Object System.Collections.Generic.List[hashtable]
$combinedSb = New-Object System.Text.StringBuilder
$totalChars = 0

foreach ($tf in $targetFiles) {
    $loaded = Read-TextAuto -FilePath $tf.FullName
    $textLen = $loaded.Text.Length
    $totalChars += $textLen
    $fileSummaries.Add(@{
        name     = $tf.Name
        encoding = $loaded.Encoding
        chars    = $textLen
    })
    [void]$combinedSb.AppendLine($loaded.Text)
}

$fullText = $combinedSb.ToString()
$catResults = New-Object System.Collections.Generic.List[hashtable]

foreach ($cat in $seedsObj.categories) {
    $termSet = New-Object System.Collections.Generic.HashSet[string]
    $hits = New-Object System.Collections.Generic.List[hashtable]
    $termsProp = $cat.PSObject.Properties['terms']
    if ($null -ne $termsProp -and $null -ne $termsProp.Value) {
        foreach ($rawTerm in @($termsProp.Value)) {
            $term = ([string]$rawTerm).Trim()
            if ([string]::IsNullOrEmpty($term)) { continue }
            if (-not $termSet.Add($term)) { continue }
            $count = ([regex]::Matches($fullText, [regex]::Escape($term))).Count
            if ($count -ge $MinCount) {
                $isExisting = ($hasKnowledgeDir -and $existingIndexText.Contains($term))
                $hits.Add(@{
                    term   = $term
                    count  = $count
                    exists = $isExisting
                })
            }
        }
    }
    $sortedAll = @($hits | Sort-Object @{ Expression = { $_.count }; Descending = $true }, @{ Expression = { $_.term }; Ascending = $true })
    $totalUnique = $sortedAll.Count
    $allNew = @($sortedAll | Where-Object { -not $_.exists })
    $allExisting = @($sortedAll | Where-Object { $_.exists })
    $newCount = $allNew.Count
    $existingCount = $allExisting.Count

    $displayAll = $sortedAll
    $displayNew = $allNew
    $displayExisting = $allExisting
    if ($TopPerCategory -gt 0) {
        if ($displayAll.Count -gt $TopPerCategory) { $displayAll = @($displayAll | Select-Object -First $TopPerCategory) }
        if ($displayNew.Count -gt $TopPerCategory) { $displayNew = @($displayNew | Select-Object -First $TopPerCategory) }
        if ($displayExisting.Count -gt $TopPerCategory) { $displayExisting = @($displayExisting | Select-Object -First $TopPerCategory) }
    }

    $catEntry = @{
        id       = [string]$cat.id
        file     = [string]$cat.file
        label    = [string]$cat.label
        matched  = $totalUnique
        terms    = $(if ($NewOnly -and $hasKnowledgeDir) { $displayNew } else { $displayAll })
    }
    if ($hasKnowledgeDir) {
        $catEntry["new_count"] = $newCount
        $catEntry["existing_count"] = $existingCount
        $catEntry["new_terms"] = $displayNew
        $catEntry["existing_terms"] = $displayExisting
    }
    $catResults.Add($catEntry)
}

$payload = @{
    corpus_path       = $CorpusPath
    seeds_path        = $SeedsPath
    knowledge_dir     = $resolvedKnowledgeDir
    knowledge_files   = $knowledgeFileCount
    new_only          = [bool]$NewOnly
    file_count        = $targetFiles.Count
    total_chars       = $totalChars
    min_count         = $MinCount
    top_per_category  = $TopPerCategory
    files             = $fileSummaries
    categories        = $catResults
}

if ($Json) {
    $outStr = $payload | ConvertTo-Json -Depth 8
} else {
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine("# Traditional Motif Scan Report")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("- Corpus: ``$CorpusPath`` ($($targetFiles.Count) file(s), $totalChars chars)")
    foreach ($fs in $fileSummaries) {
        [void]$sb.AppendLine("  - $($fs.name) [$($fs.encoding), $($fs.chars) chars]")
    }
    if ($hasKnowledgeDir) {
        [void]$sb.AppendLine("- KnowledgeDir: ``$resolvedKnowledgeDir`` ($knowledgeFileCount topic file(s), NewOnly: $([bool]$NewOnly))")
    }
    [void]$sb.AppendLine("- MinCount: $MinCount | TopPerCategory: $TopPerCategory")
    [void]$sb.AppendLine("")
    foreach ($cr in $catResults) {
        if ($hasKnowledgeDir) {
            [void]$sb.AppendLine("## $($cr.label) (``$($cr.file)``, matched: $($cr.matched) | new: $($cr.new_count) | existing: $($cr.existing_count))")
            if (@($cr.new_terms).Count -eq 0) {
                [void]$sb.AppendLine("- [NEW] (none)")
            } else {
                $newPairs = @($cr.new_terms | ForEach-Object { "$($_.term) ($($_.count))" })
                [void]$sb.AppendLine("- [NEW] " + ($newPairs -join ", "))
            }
            if ((-not $NewOnly) -and @($cr.existing_terms).Count -gt 0) {
                $exPairs = @($cr.existing_terms | ForEach-Object { "$($_.term) ($($_.count))" })
                [void]$sb.AppendLine("- [EXISTS] " + ($exPairs -join ", "))
            }
        } else {
            [void]$sb.AppendLine("## $($cr.label) (``$($cr.file)``, matched: $($cr.matched))")
            if (@($cr.terms).Count -eq 0) {
                [void]$sb.AppendLine("- (no matches >= $MinCount)")
            } else {
                $pairs = @($cr.terms | ForEach-Object { "$($_.term) ($($_.count))" })
                [void]$sb.AppendLine("- " + ($pairs -join ", "))
            }
        }
        [void]$sb.AppendLine("")
    }
    $outStr = $sb.ToString().TrimEnd()
}

if (-not [string]::IsNullOrEmpty($OutputPath)) {
    Write-Utf8NoBom -FilePath $OutputPath -Content ($outStr + "`r`n")
}

Write-Output $outStr
