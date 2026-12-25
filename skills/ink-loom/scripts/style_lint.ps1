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
    [string]$LocalClichesPath = "",
    [switch]$Json
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Resolve-FullPath {
    param([string]$Path)
    return $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path)
}

function Test-IsChapterHeading {
    param([string]$Line)
    $trimmed = $Line.Trim()
    if ([string]::IsNullOrEmpty($trimmed) -or $trimmed.Length -gt 45) { return $false }
    if ($trimmed -match '^#+\s+') { return $true }
    if ($trimmed -match '[\u3002\uff0c\uff1b]') { return $false }
    $pat = '^(?:={2,}\s*|\u2606\u3001\s*)?(?:\u7b2c[0-9\uff10-\uff19\u96f6\u3007\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341\u767e\u5343\u4e07\u4e24\u58f9\u8d30\u53c1\u8086\u4f0d\u9646\u67d2\u634c\u7396\u62fe]+(?:\u7ae0(?:$|[\s\u3000:\uff1a\u3001\-\u2014\.\u00b7\|]|[^\u3002\uff0c\uff1b]{1,20}$)|[\u8282\u5377\u56de\u96c6\u5e55](?:$|[\s\u3000:\uff1a\u3001\-\u2014\.\u00b7\|]))|Chapter\s+\d+(?:\b|$)|(?:\u6954\u5b50|\u5e8f\u7ae0|\u5e8f\u5e55|\u7ec8\u7ae0|\u5c3e\u58f0|\u756a\u5916)(?:$|[\s\u3000:\uff1a\u3001\-\u2014]))'
    return ($trimmed -match $pat)
}

function Strip-InlineMarkdown {
    param([string]$Line)
    $s = [regex]::Replace($Line, '^\s*(?:>\s*)+', '')
    $s = [regex]::Replace($s, '~~(.+?)~~', '$1')
    $s = [regex]::Replace($s, '\*\*(.+?)\*\*', '$1')
    $s = [regex]::Replace($s, '\*(.+?)\*', '$1')
    $s = [regex]::Replace($s, '__(.+?)__', '$1')
    $s = [regex]::Replace($s, '(?<![A-Za-z0-9_])_(.+?)_(?![A-Za-z0-9_])', '$1')
    return $s.Trim()
}

$ChapterPath = Resolve-FullPath -Path $ChapterPath
if (-not (Test-Path -LiteralPath $ChapterPath)) {
    Write-Error "ChapterPath not found: $ChapterPath"
    exit 1
}

if (-not [string]::IsNullOrEmpty($ProfileDir)) {
    $ProfileDir = Resolve-FullPath -Path $ProfileDir
    if (-not (Test-Path -LiteralPath $ProfileDir -PathType Container)) {
        Write-Error "ProfileDir not found: $ProfileDir"
        exit 1
    }
}

if ([string]::IsNullOrEmpty($MetricsPath) -and -not [string]::IsNullOrEmpty($ProfileDir)) {
    $MetricsPath = Join-Path $ProfileDir "metrics.json"
}

if (-not [string]::IsNullOrEmpty($MetricsPath)) {
    $MetricsPath = Resolve-FullPath -Path $MetricsPath
    if (-not (Test-Path -LiteralPath $MetricsPath -PathType Leaf)) {
        Write-Error "MetricsPath not found: $MetricsPath"
        exit 1
    }
}

if ([string]::IsNullOrEmpty($ClichesPath)) {
    $ClichesPath = Join-Path $PSScriptRoot "..\resources\ai_cliches.json"
}
$ClichesPath = Resolve-FullPath -Path $ClichesPath
if (-not (Test-Path -LiteralPath $ClichesPath -PathType Leaf)) {
    Write-Error "ClichesPath not found: $ClichesPath"
    exit 1
}

$resolvedLocalCliches = ""
if (-not [string]::IsNullOrEmpty($LocalClichesPath)) {
    $resolvedLocalCliches = Resolve-FullPath -Path $LocalClichesPath
    if (-not (Test-Path -LiteralPath $resolvedLocalCliches -PathType Leaf)) {
        Write-Error "LocalClichesPath not found: $resolvedLocalCliches"
        exit 1
    }
} else {
    $defaultLocalCliches = Resolve-FullPath -Path "ink-loom.cliches.local.json"
    if (Test-Path -LiteralPath $defaultLocalCliches -PathType Leaf) {
        $resolvedLocalCliches = $defaultLocalCliches
    }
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
    param([AllowEmptyCollection()][double[]]$SortedValues, [double]$P)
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

# Strip closed YAML frontmatter only when a closing --- exists
$startIdx = 0
if ($allLines.Count -gt 1 -and $allLines[0].Trim() -eq "---") {
    for ($k = 1; $k -lt $allLines.Count; $k++) {
        if ($allLines[$k].Trim() -eq "---") {
            $startIdx = $k + 1
            break
        }
    }
}

$proseLines = New-Object System.Collections.Generic.List[hashtable]
for ($i = $startIdx; $i -lt $allLines.Count; $i++) {
    $lineNum = $i + 1
    $trimmed = $allLines[$i].Trim()
    if ([string]::IsNullOrEmpty($trimmed)) { continue }
    if ($trimmed -match '^([-*_]\s*){3,}$') { continue }
    if (Test-IsChapterHeading -Line $trimmed) { continue }
    $cleaned = Strip-InlineMarkdown -Line $trimmed
    if ([string]::IsNullOrEmpty($cleaned)) { continue }
    $proseLines.Add(@{ LineNum = $lineNum; Text = $cleaned })
}

$DialoguePattern = '\u201c[^\u201d\r\n]*\u201d|\u300c[^\u300d\r\n]*\u300d|\u300e[^\u300f\r\n]*\u300f|"[^"\r\n]+"'
$SentenceSplitPattern = '[\u3002\uff01\uff1f!?]+[\u201d\u300d\u300f\u2019\)\uff09]*'

$paraLengths = New-Object System.Collections.Generic.List[double]
$sentenceLengths = New-Object System.Collections.Generic.List[double]
$sentenceLineNums = New-Object System.Collections.Generic.List[int]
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
        $sClean = [regex]::Replace($p, '[\s"\u201c\u201d\u300c\u300d\u300e\u300f\u3002\uff0c,\uff1b;\uff1a:\u3001\uff08\uff09()]+', '')
        if ($sClean.Length -gt 0) {
            $sentenceLengths.Add([double]$sClean.Length)
            $sentenceLineNums.Add($item.LineNum)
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

# Check AI cliches (deduplicating overlapping spans per line and category)
$clicheHits = New-Object System.Collections.Generic.List[hashtable]
$highIssues = 0
$medIssues = 0

$clicheObj = (Read-Utf8Text -FilePath $ClichesPath) | ConvertFrom-Json
$allCategories = New-Object System.Collections.Generic.List[object]
foreach ($c in $clicheObj.categories) {
    $allCategories.Add($c)
}
if (-not [string]::IsNullOrEmpty($resolvedLocalCliches)) {
    $localClicheObj = (Read-Utf8Text -FilePath $resolvedLocalCliches) | ConvertFrom-Json
    $localCatsProp = $localClicheObj.PSObject.Properties['categories']
    if ($null -ne $localCatsProp -and $null -ne $localCatsProp.Value) {
        foreach ($lc in $localCatsProp.Value) {
            $allCategories.Add($lc)
        }
    }
}

foreach ($cat in $allCategories) {
    $patsProp = $cat.PSObject.Properties['patterns']
    if ($null -eq $patsProp -or $null -eq $patsProp.Value) { continue }
    $catPatterns = @($patsProp.Value)
    if ($catPatterns.Count -eq 0) { continue }
    $matchesList = New-Object System.Collections.Generic.List[hashtable]
    foreach ($item in $proseLines) {
        $lineMatches = New-Object System.Collections.Generic.List[hashtable]
        foreach ($pat in $catPatterns) {
            if ([string]::IsNullOrWhiteSpace([string]$pat)) { continue }
            $ms = [regex]::Matches($item.Text, [string]$pat)
            foreach ($m in $ms) {
                $lineMatches.Add(@{
                    index = $m.Index
                    end = $m.Index + $m.Length
                    length = $m.Length
                    value = $m.Value
                })
            }
        }
        $accepted = New-Object System.Collections.Generic.List[hashtable]
        $ordered = @($lineMatches | Sort-Object @{ Expression = { $_.index }; Ascending = $true }, @{ Expression = { $_.length }; Descending = $true })
        foreach ($cand in $ordered) {
            $overlaps = $false
            foreach ($acc in $accepted) {
                if ($cand.index -lt $acc.end -and $cand.end -gt $acc.index) {
                    $overlaps = $true
                    break
                }
            }
            if (-not $overlaps) {
                $accepted.Add($cand)
                $matchesList.Add(@{
                    line = $item.LineNum
                    match = $cand.value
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

# Structural monotony checks
$structureWarnings = New-Object System.Collections.Generic.List[string]
if ($totalChars -eq 0) {
    $highIssues++
    $structureWarnings.Add("Chapter contains no prose content (0 non-whitespace chars)")
}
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

# Check consecutive uniform sentence lengths (5+ consecutive medium/long sentences within a 6-char span)
$i = 0
while ($i -le ($sentenceLengths.Count - 5)) {
    $winMin = $sentenceLengths[$i]
    $winMax = $sentenceLengths[$i]
    for ($j = 1; $j -lt 5; $j++) {
        $val = $sentenceLengths[$i + $j]
        if ($val -lt $winMin) { $winMin = $val }
        if ($val -gt $winMax) { $winMax = $val }
    }
    if (($winMax - $winMin) -le 6 -and $winMax -ge 15) {
        $medIssues++
        $startLine = $sentenceLineNums[$i]
        $endLine = $sentenceLineNums[$i + 4]
        $lineTag = if ($startLine -eq $endLine) { "Line $startLine" } else { "Lines L$startLine-L$endLine" }
        $structureWarnings.Add("$($lineTag): 5+ consecutive sentences with near-identical length (range $([int]$winMin)-$([int]$winMax) chars)")
        $i += 5
    } else {
        $i++
    }
}

# Check dense nested 'de' (\u7684) modifier stacks within a single unpunctuated clause
$clauseSplitPat = '[\u3002\uff0c\uff01\uff1f\uff1b\uff1a\u3001!?,;:\u201c\u201d\u300c\u300d\u300e\u300f"]+'
foreach ($item in $proseLines) {
    $clauses = [regex]::Split($item.Text, $clauseSplitPat)
    foreach ($cl in $clauses) {
        $clTrim = $cl.Trim()
        if ($clTrim.Length -lt 12) { continue }
        $deCount = ([regex]::Matches($clTrim, '\u7684')).Count
        if ($deCount -ge 3) {
            $medIssues++
            $preview = if ($clTrim.Length -gt 24) { $clTrim.Substring(0, 24) + "..." } else { $clTrim }
            $structureWarnings.Add("Line $($item.LineNum): Dense nested 'de' modifier stack ($deCount in one clause): $preview")
        }
    }
}

# Metric target checks
$metricWarnings = New-Object System.Collections.Generic.List[string]
if (-not [string]::IsNullOrEmpty($MetricsPath)) {
    $mObj = (Read-Utf8Text -FilePath $MetricsPath) | ConvertFrom-Json
    $targetsProp = $mObj.PSObject.Properties['recommended_targets']
    if ($null -eq $targetsProp -or $null -eq $targetsProp.Value) {
        Write-Error "Invalid metrics file (missing recommended_targets): $MetricsPath"
        exit 1
    }
    $t = $targetsProp.Value

    $pSentMed = $t.PSObject.Properties['sentence_length_median_range']
    if ($null -ne $pSentMed -and $null -ne $pSentMed.Value -and @($pSentMed.Value).Count -ge 2) {
        if ($sentMedian -lt $pSentMed.Value[0] -or $sentMedian -gt $pSentMed.Value[1]) {
            $medIssues++
            $metricWarnings.Add("Sentence median $sentMedian outside target [$($pSentMed.Value[0]), $($pSentMed.Value[1])]")
        }
    }

    $pParaMed = $t.PSObject.Properties['paragraph_length_median_range']
    if ($null -ne $pParaMed -and $null -ne $pParaMed.Value -and @($pParaMed.Value).Count -ge 2) {
        if ($paraMedian -lt $pParaMed.Value[0] -or $paraMedian -gt $pParaMed.Value[1]) {
            $medIssues++
            $metricWarnings.Add("Paragraph median $paraMedian outside target [$($pParaMed.Value[0]), $($pParaMed.Value[1])]")
        }
    }

    $pShortMin = $t.PSObject.Properties['short_sentence_ratio_min']
    if ($null -ne $pShortMin -and $null -ne $pShortMin.Value) {
        if ($shortRatio -lt $pShortMin.Value) {
            $medIssues++
            $metricWarnings.Add("Short sentence ratio $([math]::Round($shortRatio*100,1))% below min $([math]::Round($pShortMin.Value*100,1))%")
        }
    }

    $pLongMax = $t.PSObject.Properties['long_sentence_ratio_max']
    if ($null -ne $pLongMax -and $null -ne $pLongMax.Value) {
        if ($longRatio -gt $pLongMax.Value) {
            $medIssues++
            $metricWarnings.Add("Long sentence ratio $([math]::Round($longRatio*100,1))% above max $([math]::Round($pLongMax.Value*100,1))%")
        }
    }

    $pDlgRange = $t.PSObject.Properties['dialogue_char_ratio_range']
    if ($null -ne $pDlgRange -and $null -ne $pDlgRange.Value -and @($pDlgRange.Value).Count -ge 2) {
        if ($dlgRatio -lt $pDlgRange.Value[0] -or $dlgRatio -gt $pDlgRange.Value[1]) {
            $medIssues++
            $metricWarnings.Add("Dialogue ratio $([math]::Round($dlgRatio*100,1))% outside target [$([math]::Round($pDlgRange.Value[0]*100,1))%, $([math]::Round($pDlgRange.Value[1]*100,1))%]")
        }
    }

    $pExclMax = $t.PSObject.Properties['exclamation_per_1k_max']
    if ($null -ne $pExclMax -and $null -ne $pExclMax.Value) {
        if ($exclPer1k -gt $pExclMax.Value) {
            $medIssues++
            $metricWarnings.Add("Exclamation density $exclPer1k/1k above max $($pExclMax.Value)/1k")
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
    local_cliches_loaded = (-not [string]::IsNullOrEmpty($resolvedLocalCliches))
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
$localTag = if (-not [string]::IsNullOrEmpty($resolvedLocalCliches)) { " | LocalCliches: loaded" } else { "" }
Write-Output ("Metrics -> Chars: {0} | SentMed: {1} | ParaMed: {2} | ShortSent: {3:P1} | LongSent: {4:P1} | Dlg: {5:P1} | Excl/1k: {6}{7}" -f `
    $totalChars, $sentMedian, $paraMedian, $shortRatio, $longRatio, $dlgRatio, $exclPer1k, $localTag)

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
Write-Output "`nNote: Quantitative PASS only checks rhythm & cliches; complete the Editorial Audit Gate (fluency + spatio-temporal logic) before finalizing."
