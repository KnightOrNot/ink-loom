<#
.SYNOPSIS
    Quantitative style and AI-cliche linter for novel chapters.
.DESCRIPTION
    Pure ASCII PowerShell 5.1+ script (safe without BOM). Reads UTF-8 chapter .md/.txt,
    checks metrics against metrics.json targets, scans ai_cliches.json, and checks structural monotony.
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$ChapterPath,
    [string]$MetricsPath = "",
    [string]$ProfileDir = "",
    [string]$ClichesPath = "",
    [switch]$Json
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ([string]::IsNullOrEmpty($MetricsPath) -and -not [string]::IsNullOrEmpty($ProfileDir)) {
    $MetricsPath = Join-Path $ProfileDir "metrics.json"
}

if ([string]::IsNullOrEmpty($ClichesPath)) {
    $ClichesPath = Join-Path $PSScriptRoot "..\resources\ai_cliches.json"
}

if (-not (Test-Path -LiteralPath $ChapterPath)) {
    Write-Error "ChapterPath not found: $ChapterPath"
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

function Get-Percentile {
    param([double[]]$SortedValues, [double]$P)
    if ($null -eq $SortedValues -or $SortedValues.Count -eq 0) { return 0.0 }
    if ($SortedValues.Count -eq 1) { return [math]::Round($SortedValues[0], 2) }
    $idx = ($SortedValues.Count - 1) * $P
    $lo = [int][math]::Floor($idx)
    $hi = [int][math]::Ceiling($idx)
    if ($lo -eq $hi) { return [math]::Round($SortedValues[$lo], 2) }
    return [math]::Round($SortedValues[$lo] + ($SortedValues[$hi] - $SortedValues[$lo]) * ($idx - $lo), 2)
}

$rawText = Read-Utf8Text -FilePath $ChapterPath
$normText = $rawText -replace "`r`n", "`n" -replace "`r", "`n"
$allLines = $normText -split "`n"

# Track line numbers while stripping YAML frontmatter and markdown headings
$inFrontmatter = $false
$proseLines = New-Object System.Collections.Generic.List[hashtable]
for ($i = 0; $i -lt $allLines.Count; $i++) {
    $lineNum = $i + 1
    $trimmed = $allLines[$i].Trim()
    if ($i -eq 0 -and $trimmed -eq "---") {
        $inFrontmatter = $true
        continue
    }
    if ($inFrontmatter) {
        if ($trimmed -eq "---") { $inFrontmatter = $false }
        continue
    }
    if ([string]::IsNullOrEmpty($trimmed)) { continue }
    if ($trimmed -match '^#+\s+') { continue }
    if ($trimmed -match '^(?:\u7b2c[0-9\u96f6\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341\u767e\u5343\u4e07\u4e24]+[\u7ae0\u8282\u5377\u56de\u96c6\u5e55]|Chapter\s+\d+)\b') {
        continue
    }
    $proseLines.Add(@{ LineNum = $lineNum; Text = $trimmed })
}

$DialoguePattern = '[\u201c\u300c\u300e][^\u201d\u300d\u300f\r\n]*[\u201d\u300d\u300f]'
$SentenceSplitPattern = '[\u3002\uff01\uff1f!?]+[\u201d\u300d\u300f\u2019\)\uff09]*'

$paraLengths = New-Object System.Collections.Generic.List[double]
$sentenceLengths = New-Object System.Collections.Generic.List[double]
$totalChars = 0
$dialogueChars = 0
$exclCount = 0

foreach ($item in $proseLines) {
    $line = $item.Text
    $cleanLine = [regex]::Replace($line, '\s+', '')
    if ($cleanLine.Length -eq 0) { continue }
    $totalChars += $cleanLine.Length
    $paraLengths.Add([double]$cleanLine.Length)

    $dMatches = [regex]::Matches($line, $DialoguePattern)
    foreach ($m in $dMatches) {
        $dClean = [regex]::Replace($m.Value, '\s+', '')
        $dialogueChars += $dClean.Length
    }
    $exclCount += ([regex]::Matches($line, '[\uff01!]')).Count

    $parts = [regex]::Split($line, $SentenceSplitPattern)
    foreach ($p in $parts) {
        $sClean = [regex]::Replace($p, '[\s\u201c\u201d\u300c\u300d\u300e\u300f\u3002\uff0c,\uff1b;\uff1a:\u3001\uff08\uff09()]+', '')
        if ($sClean.Length -gt 0) {
            $sentenceLengths.Add([double]$sClean.Length)
        }
    }
}

$sortedSents = @($sentenceLengths.ToArray() | Sort-Object)
$sortedParas = @($paraLengths.ToArray() | Sort-Object)
$sentMedian = Get-Percentile -SortedValues $sortedSents -P 0.50
$paraMedian = Get-Percentile -SortedValues $sortedParas -P 0.50

$shortSents = @($sentenceLengths | Where-Object { $_ -le 12 }).Count
$longSents = @($sentenceLengths | Where-Object { $_ -ge 35 }).Count
$sentCount = [math]::Max(1, $sentenceLengths.Count)
$shortRatio = [math]::Round($shortSents / $sentCount, 4)
$longRatio = [math]::Round($longSents / $sentCount, 4)
$dlgRatio = [math]::Round($dialogueChars / [math]::Max(1, $totalChars), 4)
$exclPer1k = [math]::Round($exclCount / [math]::Max(0.001, $totalChars / 1000.0), 2)

# Check AI cliches
$clicheHits = New-Object System.Collections.Generic.List[hashtable]
$highIssues = 0
$medIssues = 0

if (Test-Path -LiteralPath $ClichesPath) {
    $clicheObj = (Read-Utf8Text -FilePath $ClichesPath) | ConvertFrom-Json
    foreach ($cat in $clicheObj.categories) {
        $matchesList = New-Object System.Collections.Generic.List[hashtable]
        foreach ($item in $proseLines) {
            foreach ($pat in $cat.patterns) {
                $ms = [regex]::Matches($item.Text, $pat)
                foreach ($m in $ms) {
                    $matchesList.Add(@{
                        line = $item.LineNum
                        match = $m.Value
                    })
                }
            }
        }
        if ($matchesList.Count -gt [int]$cat.max_allowed) {
            if ($cat.severity -eq "HIGH") { $highIssues++ } else { $medIssues++ }
            $clicheHits.Add(@{
                category = $cat.category
                label = $cat.label
                severity = $cat.severity
                count = $matchesList.Count
                max_allowed = [int]$cat.max_allowed
                hint = $cat.hint
                occurrences = $matchesList
            })
        }
    }
}

# Structural monotony checks
$structureWarnings = New-Object System.Collections.Generic.List[string]
$consecOpener = 1
$prevOpener = ""
foreach ($item in $proseLines) {
    $clean = [regex]::Replace($item.Text, '^[\s\u201c\u300c\u300e]+', '')
    $opener = if ($clean.Length -ge 2) { $clean.Substring(0, 2) } else { $clean }
    if ($opener -ne "" -and $opener -eq $prevOpener) {
        $consecOpener++
        if ($consecOpener -eq 3) {
            $medIssues++
            $structureWarnings.Add("Line $($item.LineNum): 3+ consecutive paragraphs start with '$opener'")
        }
    } else {
        $consecOpener = 1
        $prevOpener = $opener
    }
}

# Check consecutive uniform sentence lengths (5+ consecutive sentences within +/-3 chars)
$uniformStreak = 1
for ($i = 1; $i -lt $sentenceLengths.Count; $i++) {
    if ([math]::Abs($sentenceLengths[$i] - $sentenceLengths[$i - 1]) -le 3) {
        $uniformStreak++
        if ($uniformStreak -eq 5) {
            $medIssues++
            $structureWarnings.Add("Rhythm warning: 5+ consecutive sentences with near-identical length (around $([int]$sentenceLengths[$i]) chars)")
        }
    } else {
        $uniformStreak = 1
    }
}

# Metric target checks
$metricWarnings = New-Object System.Collections.Generic.List[string]
if (-not [string]::IsNullOrEmpty($MetricsPath) -and (Test-Path -LiteralPath $MetricsPath)) {
    $mObj = (Read-Utf8Text -FilePath $MetricsPath) | ConvertFrom-Json
    if ($null -ne $mObj.recommended_targets) {
        $t = $mObj.recommended_targets
        if ($sentMedian -lt $t.sentence_length_median_range[0] -or $sentMedian -gt $t.sentence_length_median_range[1]) {
            $medIssues++
            $metricWarnings.Add("Sentence median $sentMedian outside target [$($t.sentence_length_median_range[0]), $($t.sentence_length_median_range[1])]")
        }
        if ($paraMedian -lt $t.paragraph_length_median_range[0] -or $paraMedian -gt $t.paragraph_length_median_range[1]) {
            $medIssues++
            $metricWarnings.Add("Paragraph median $paraMedian outside target [$($t.paragraph_length_median_range[0]), $($t.paragraph_length_median_range[1])]")
        }
        if ($shortRatio -lt $t.short_sentence_ratio_min) {
            $medIssues++
            $metricWarnings.Add("Short sentence ratio $([math]::Round($shortRatio*100,1))% below min $([math]::Round($t.short_sentence_ratio_min*100,1))%")
        }
        if ($longRatio -gt $t.long_sentence_ratio_max) {
            $medIssues++
            $metricWarnings.Add("Long sentence ratio $([math]::Round($longRatio*100,1))% above max $([math]::Round($t.long_sentence_ratio_max*100,1))%")
        }
        if ($dlgRatio -lt $t.dialogue_char_ratio_range[0] -or $dlgRatio -gt $t.dialogue_char_ratio_range[1]) {
            $medIssues++
            $metricWarnings.Add("Dialogue ratio $([math]::Round($dlgRatio*100,1))% outside target [$([math]::Round($t.dialogue_char_ratio_range[0]*100,1))%, $([math]::Round($t.dialogue_char_ratio_range[1]*100,1))%]")
        }
        if ($exclPer1k -gt $t.exclamation_per_1k_max) {
            $medIssues++
            $metricWarnings.Add("Exclamation density $exclPer1k/1k above max $($t.exclamation_per_1k_max)/1k")
        }
    }
}

$verdict = "PASS"
if ($highIssues -gt 0 -or $medIssues -ge 3) {
    $verdict = "NEEDS_REVISION"
} elseif ($medIssues -gt 0) {
    $verdict = "WARN"
}

$result = @{
    chapter = $ChapterPath
    verdict = $verdict
    high_issues = $highIssues
    med_issues = $medIssues
    metrics = @{
        total_non_ws_chars = $totalChars
        paragraph_count = $paraLengths.Count
        sentence_count = $sentenceLengths.Count
        sentence_length_median = $sentMedian
        paragraph_length_median = $paraMedian
        short_sentence_ratio = $shortRatio
        long_sentence_ratio = $longRatio
        dialogue_char_ratio = $dlgRatio
        exclamation_per_1k = $exclPer1k
    }
    cliche_hits = $clicheHits
    metric_warnings = $metricWarnings
    structure_warnings = $structureWarnings
}

if ($Json) {
    Write-Output ($result | ConvertTo-Json -Depth 8)
    exit 0
}

Write-Output "VERDICT: $verdict (HIGH=$highIssues, MED=$medIssues)"
Write-Output ("Metrics -> Chars: {0} | SentMed: {1} | ParaMed: {2} | ShortSent: {3:P1} | LongSent: {4:P1} | Dlg: {5:P1} | Excl/1k: {6}" -f `
    $totalChars, $sentMedian, $paraMedian, $shortRatio, $longRatio, $dlgRatio, $exclPer1k)

if ($clicheHits.Count -gt 0) {
    Write-Output "`n[AI Cliche Violations]"
    foreach ($hit in $clicheHits) {
        $locs = @($hit.occurrences | ForEach-Object { "L$($_.line): $($_.match)" }) -join "; "
        Write-Output "  - [$($hit.severity)] $($hit.category) ($($hit.count)/$($hit.max_allowed)): $locs"
    }
}
if ($metricWarnings.Count -gt 0) {
    Write-Output "`n[Metric Drift Warnings]"
    foreach ($w in $metricWarnings) { Write-Output "  - $w" }
}
if ($structureWarnings.Count -gt 0) {
    Write-Output "`n[Structure & Rhythm Warnings]"
    foreach ($w in $structureWarnings) { Write-Output "  - $w" }
}
