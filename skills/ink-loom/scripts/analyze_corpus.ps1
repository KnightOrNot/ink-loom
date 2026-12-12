<#
.SYNOPSIS
    Analyze Chinese .txt reference novels for quantitative prose metrics and stratified sampling.
.DESCRIPTION
    Pure ASCII PowerShell 5.1+ script (safe without BOM). Auto-detects BOM, UTF-8, and GB18030.
#>
param(
    [string]$InputPath = "corpus",
    [string]$OutputJson = "",
    [string]$SamplesDir = "",
    [int]$SampleChars = 3500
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

function Read-TextAutoEncoding {
    param([string]$FilePath)
    $bytes = [System.IO.File]::ReadAllBytes($FilePath)
    if ($bytes.Length -eq 0) {
        return @{ Text = ""; Encoding = "empty" }
    }
    if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
        return @{
            Text = [System.Text.Encoding]::UTF8.GetString($bytes, 3, $bytes.Length - 3)
            Encoding = "utf8-bom"
        }
    }
    if ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFF -and $bytes[1] -eq 0xFE) {
        return @{
            Text = [System.Text.Encoding]::Unicode.GetString($bytes, 2, $bytes.Length - 2)
            Encoding = "utf16-le"
        }
    }
    if ($bytes.Length -ge 2 -and $bytes[0] -eq 0xFE -and $bytes[1] -eq 0xFF) {
        return @{
            Text = [System.Text.Encoding]::BigEndianUnicode.GetString($bytes, 2, $bytes.Length - 2)
            Encoding = "utf16-be"
        }
    }

    $utf8Strict = New-Object System.Text.UTF8Encoding($false, $true)
    try {
        $text = $utf8Strict.GetString($bytes)
        return @{ Text = $text; Encoding = "utf8" }
    }
    catch {
        $gb18030 = Get-Gb18030Encoding
        $text = $gb18030.GetString($bytes)
        return @{ Text = $text; Encoding = "gb18030" }
    }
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

function Get-Percentile {
    param([double[]]$SortedValues, [double]$P)
    if ($null -eq $SortedValues -or $SortedValues.Count -eq 0) { return 0.0 }
    if ($SortedValues.Count -eq 1) { return [math]::Round($SortedValues[0], 2) }
    $idx = ($SortedValues.Count - 1) * $P
    $lo = [int][math]::Floor($idx)
    $hi = [int][math]::Ceiling($idx)
    if ($lo -eq $hi) { return [math]::Round($SortedValues[$lo], 2) }
    $val = $SortedValues[$lo] + ($SortedValues[$hi] - $SortedValues[$lo]) * ($idx - $lo)
    return [math]::Round($val, 2)
}

function Get-DistributionStats {
    param([double[]]$Values)
    if ($null -eq $Values -or $Values.Count -eq 0) {
        return @{
            count = 0; min = 0; p25 = 0; median = 0; p75 = 0; p90 = 0; max = 0; mean = 0
        }
    }
    $sorted = @($Values | Sort-Object)
    $sum = 0.0
    foreach ($v in $sorted) { $sum += $v }
    return @{
        count  = $sorted.Count
        min    = [math]::Round($sorted[0], 2)
        p25    = Get-Percentile -SortedValues $sorted -P 0.25
        median = Get-Percentile -SortedValues $sorted -P 0.50
        p75    = Get-Percentile -SortedValues $sorted -P 0.75
        p90    = Get-Percentile -SortedValues $sorted -P 0.90
        max    = [math]::Round($sorted[$sorted.Count - 1], 2)
        mean   = [math]::Round($sum / $sorted.Count, 2)
    }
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

$DialoguePattern = '\u201c[^\u201d\r\n]*\u201d|\u300c[^\u300d\r\n]*\u300d|\u300e[^\u300f\r\n]*\u300f|"[^"\r\n]+"'
$SentenceSplitPattern = '[\u3002\uff01\uff1f!?]+[\u201d\u300d\u300f\u2019\)\uff09]*'

function Analyze-NovelText {
    param([string]$Text, [string]$BookName, [string]$EncodingName)

    $normalized = $Text -replace "`r`n", "`n" -replace "`r", "`n"
    $lines = $normalized -split "`n"

    $chapters = 0
    $paragraphs = New-Object System.Collections.Generic.List[string]
    $paraLengths = New-Object System.Collections.Generic.List[double]
    $sentenceLengths = New-Object System.Collections.Generic.List[double]

    $totalNonWsChars = 0
    $dialogueChars = 0
    $dialogueParaCount = 0

    $exclCount = 0
    $qCount = 0
    $dashCount = 0
    $ellipsisCount = 0

    foreach ($rawLine in $lines) {
        $line = $rawLine.Trim()
        if ([string]::IsNullOrEmpty($line)) { continue }
        if ($line -match '^([-*_]\s*){3,}$') { continue }
        if (Test-IsChapterHeading -Line $line) {
            $chapters++
            continue
        }

        $paragraphs.Add($line)
        $cleanLine = [regex]::Replace($line, '\s+', '')
        $lineLen = $cleanLine.Length
        if ($lineLen -eq 0) { continue }

        $totalNonWsChars += $lineLen
        $paraLengths.Add([double]$lineLen)

        $dMatches = [regex]::Matches($line, $DialoguePattern)
        if ($dMatches.Count -gt 0) {
            $dialogueParaCount++
            foreach ($m in $dMatches) {
                $dClean = [regex]::Replace($m.Value, '\s+', '')
                $dialogueChars += $dClean.Length
            }
        }

        $exclCount += ([regex]::Matches($line, '[\uff01!]')).Count
        $qCount += ([regex]::Matches($line, '[\uff1f?]')).Count
        $dashCount += ([regex]::Matches($line, '\u2014\u2014')).Count
        $ellipsisCount += ([regex]::Matches($line, '(\u2026\u2026|\.\.\.)')).Count

        $parts = [regex]::Split($line, $SentenceSplitPattern)
        foreach ($p in $parts) {
            $sClean = [regex]::Replace($p, '[\s"\u201c\u201d\u300c\u300d\u300e\u300f\u3002\uff0c,\uff1b;\uff1a:\u3001\uff08\uff09()]+', '')
            if ($sClean.Length -gt 0) {
                $sentenceLengths.Add([double]$sClean.Length)
            }
        }
    }

    $sentStats = Get-DistributionStats -Values $sentenceLengths.ToArray()
    $paraStats = Get-DistributionStats -Values $paraLengths.ToArray()

    $shortSent = 0
    $longSent = 0
    foreach ($sl in $sentenceLengths) {
        if ($sl -le 12) { $shortSent++ }
        if ($sl -ge 35) { $longSent++ }
    }
    $shortPara = 0
    $longPara = 0
    foreach ($pl in $paraLengths) {
        if ($pl -le 30) { $shortPara++ }
        if ($pl -ge 120) { $longPara++ }
    }

    $sentCount = [math]::Max(1, $sentenceLengths.Count)
    $paraCount = [math]::Max(1, $paraLengths.Count)
    $per1k = [math]::Max(0.001, $totalNonWsChars / 1000.0)

    return @{
        book_name = $BookName
        detected_encoding = $EncodingName
        detected_chapters = $chapters
        total_non_ws_chars = $totalNonWsChars
        paragraph_count = $paragraphs.Count
        sentence_count = $sentenceLengths.Count
        sentence_length = $sentStats
        paragraph_length = $paraStats
        short_sentence_ratio = [math]::Round($shortSent / $sentCount, 4)
        long_sentence_ratio = [math]::Round($longSent / $sentCount, 4)
        short_paragraph_ratio = [math]::Round($shortPara / $paraCount, 4)
        long_paragraph_ratio = [math]::Round($longPara / $paraCount, 4)
        dialogue_char_ratio = [math]::Round($dialogueChars / [math]::Max(1, $totalNonWsChars), 4)
        dialogue_paragraph_ratio = [math]::Round($dialogueParaCount / $paraCount, 4)
        punctuation_per_1k = @{
            exclamation = [math]::Round($exclCount / $per1k, 2)
            question    = [math]::Round($qCount / $per1k, 2)
            em_dash     = [math]::Round($dashCount / $per1k, 2)
            ellipsis    = [math]::Round($ellipsisCount / $per1k, 2)
        }
        _paragraphs = $paragraphs
    }
}

function Get-ExcerptAt {
    param([System.Collections.Generic.List[string]]$Paragraphs, [int]$StartIndex, [int]$MaxChars)
    if ($Paragraphs.Count -eq 0) { return "" }
    $sb = New-Object System.Text.StringBuilder
    $chars = 0
    for ($i = [math]::Max(0, $StartIndex); $i -lt $Paragraphs.Count; $i++) {
        $p = $Paragraphs[$i]
        [void]$sb.AppendLine($p)
        [void]$sb.AppendLine("")
        $chars += $p.Length
        if ($chars -ge $MaxChars) { break }
    }
    return $sb.ToString().Trim()
}

function Find-HighestDialogueIndex {
    param([System.Collections.Generic.List[string]]$Paragraphs, [int]$WindowSize = 25)
    if ($Paragraphs.Count -le $WindowSize) { return 0 }
    $bestIdx = 0
    $bestScore = -1
    for ($i = 0; $i -le ($Paragraphs.Count - $WindowSize); $i += 5) {
        $score = 0
        for ($j = 0; $j -lt $WindowSize; $j++) {
            if ($Paragraphs[$i + $j] -match $DialoguePattern) {
                $score++
            }
        }
        if ($score -gt $bestScore) {
            $bestScore = $score
            $bestIdx = $i
        }
    }
    return $bestIdx
}

function Write-SamplePack {
    param([hashtable]$Analysis, [string]$OutDir, [int]$MaxChars)
    $paras = $Analysis._paragraphs
    $total = $paras.Count
    if ($total -eq 0) { return }

    $idx20 = [int][math]::Floor($total * 0.20)
    $idx50 = [int][math]::Floor($total * 0.50)
    $idx80 = [int][math]::Floor($total * 0.80)
    $idxDlg = Find-HighestDialogueIndex -Paragraphs $paras -WindowSize 25

    $sb = New-Object System.Text.StringBuilder
    [void]$sb.AppendLine("# Sample Pack: $($Analysis.book_name)")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("- Encoding: ``$($Analysis.detected_encoding)`` | Non-WS Chars: $($Analysis.total_non_ws_chars) | Chapters: $($Analysis.detected_chapters)")
    [void]$sb.AppendLine("- Sentence Median: $($Analysis.sentence_length.median) (Short <=12: $([math]::Round($Analysis.short_sentence_ratio * 100, 1))%, Long >=35: $([math]::Round($Analysis.long_sentence_ratio * 100, 1))%)")
    [void]$sb.AppendLine("- Paragraph Median: $($Analysis.paragraph_length.median) | Dialogue Char Ratio: $([math]::Round($Analysis.dialogue_char_ratio * 100, 1))%")
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("## 1. Opening (0%)")
    [void]$sb.AppendLine((Get-ExcerptAt -Paragraphs $paras -StartIndex 0 -MaxChars $MaxChars))
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("## 2. Early-Mid (20%)")
    [void]$sb.AppendLine((Get-ExcerptAt -Paragraphs $paras -StartIndex $idx20 -MaxChars $MaxChars))
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("## 3. Midpoint (50%)")
    [void]$sb.AppendLine((Get-ExcerptAt -Paragraphs $paras -StartIndex $idx50 -MaxChars $MaxChars))
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("## 4. Peak Dialogue Window (Para #$idxDlg)")
    [void]$sb.AppendLine((Get-ExcerptAt -Paragraphs $paras -StartIndex $idxDlg -MaxChars $MaxChars))
    [void]$sb.AppendLine("")
    [void]$sb.AppendLine("## 5. Late Climax/Wrap (80%)")
    [void]$sb.AppendLine((Get-ExcerptAt -Paragraphs $paras -StartIndex $idx80 -MaxChars $MaxChars))

    $safeName = [regex]::Replace($Analysis.book_name, '[\\/:*?"<>|]', '_')
    $sampleFile = Join-Path $OutDir ($safeName + "_samples.md")
    Write-Utf8NoBom -FilePath $sampleFile -Content $sb.ToString()
}

# Collect target .txt files
$InputPath = Resolve-FullPath -Path $InputPath
if (-not [string]::IsNullOrEmpty($OutputJson)) {
    $OutputJson = Resolve-FullPath -Path $OutputJson
}
if (-not [string]::IsNullOrEmpty($SamplesDir)) {
    $SamplesDir = Resolve-FullPath -Path $SamplesDir
}

if (-not (Test-Path -LiteralPath $InputPath)) {
    Write-Error "InputPath not found: $InputPath"
    exit 1
}

$files = @()
$inputItem = Get-Item -LiteralPath $InputPath
if ($inputItem.PSIsContainer) {
    $inputRoot = $inputItem.FullName.TrimEnd('\', '/')
    $files = @(Get-ChildItem -LiteralPath $InputPath -Filter "*.txt" -File -Recurse | Sort-Object FullName)
} else {
    $inputRoot = $inputItem.DirectoryName
    $files = @($inputItem)
}

if ($files.Count -eq 0) {
    Write-Error "No .txt files found under: $InputPath"
    exit 1
}

$bookResults = New-Object System.Collections.Generic.List[hashtable]
foreach ($f in $files) {
    $readRes = Read-TextAutoEncoding -FilePath $f.FullName
    $relDir = $f.DirectoryName.Substring($inputRoot.Length).TrimStart('\', '/')
    $baseName = [System.IO.Path]::GetFileNameWithoutExtension($f.Name)
    $bookName = if ([string]::IsNullOrEmpty($relDir)) { $baseName } else { ($relDir -replace '[\\/]', '_') + '_' + $baseName }
    $res = Analyze-NovelText -Text $readRes.Text -BookName $bookName -EncodingName $readRes.Encoding
    if (-not [string]::IsNullOrEmpty($SamplesDir)) {
        Write-SamplePack -Analysis $res -OutDir $SamplesDir -MaxChars $SampleChars
    }
    $res.Remove("_paragraphs")
    $bookResults.Add($res)
}

# Aggregate recommended targets across corpus
$validBooks = @($bookResults | Where-Object { $_.sentence_count -gt 0 })
if ($validBooks.Count -eq 0) {
    $recommended = @{
        sentence_length_median_range = @(12, 22)
        paragraph_length_median_range = @(25, 65)
        short_sentence_ratio_min = 0.20
        long_sentence_ratio_max = 0.25
        dialogue_char_ratio_range = @(0.15, 0.55)
        exclamation_per_1k_max = 5.0
    }
} else {
    $sentMedians = @($validBooks | ForEach-Object { [double]$_.sentence_length.median })
    $paraMedians = @($validBooks | ForEach-Object { [double]$_.paragraph_length.median })
    $shortRatios = @($validBooks | ForEach-Object { [double]$_.short_sentence_ratio })
    $longRatios = @($validBooks | ForEach-Object { [double]$_.long_sentence_ratio })
    $dlgRatios = @($validBooks | ForEach-Object { [double]$_.dialogue_char_ratio })
    $exclRates = @($validBooks | ForEach-Object { [double]$_.punctuation_per_1k.exclamation })

    $avgSentMed = ($sentMedians | Measure-Object -Average).Average
    $avgParaMed = ($paraMedians | Measure-Object -Average).Average
    $avgShort = ($shortRatios | Measure-Object -Average).Average
    $avgLong = ($longRatios | Measure-Object -Average).Average
    $minDlg = ($dlgRatios | Measure-Object -Minimum).Minimum
    $maxDlg = ($dlgRatios | Measure-Object -Maximum).Maximum
    $maxExcl = ($exclRates | Measure-Object -Maximum).Maximum

    $sentMin = [math]::Max(6, [math]::Round($avgSentMed * 0.75, 1))
    $sentMax = [math]::Max([math]::Round($sentMin + 4, 1), [math]::Round($avgSentMed * 1.25, 1))
    $paraMin = [math]::Max(12, [math]::Round($avgParaMed * 0.70, 1))
    $paraMax = [math]::Max([math]::Round($paraMin + 8, 1), [math]::Round($avgParaMed * 1.35, 1))

    $recommended = @{
        sentence_length_median_range = @($sentMin, $sentMax)
        paragraph_length_median_range = @($paraMin, $paraMax)
        short_sentence_ratio_min = [math]::Round([math]::Max(0.03, $avgShort * 0.70), 3)
        long_sentence_ratio_max = [math]::Min(0.80, [math]::Round($avgLong * 1.40 + 0.05, 3))
        dialogue_char_ratio_range = @(
            [math]::Round([math]::Max(0.0, $minDlg * 0.70), 3),
            [math]::Min(0.90, [math]::Round($maxDlg * 1.30 + 0.05, 3))
        )
        exclamation_per_1k_max = [math]::Max(3.0, [math]::Round($maxExcl * 1.35 + 1.0, 1))
    }
}

$outputObj = @{
    profile = "extracted"
    generated_at = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ssK")
    source_books = @($bookResults | ForEach-Object { $_.book_name })
    recommended_targets = $recommended
    books = $bookResults
}

if (-not [string]::IsNullOrEmpty($OutputJson)) {
    $jsonText = $outputObj | ConvertTo-Json -Depth 8
    Write-Utf8NoBom -FilePath $OutputJson -Content $jsonText
}

Write-Output "=== Corpus Analysis Summary ==="
foreach ($b in $bookResults) {
    Write-Output ("Book: {0} | Enc: {1} | Ch: {2} | Chars: {3} | SentMed: {4} | ParaMed: {5} | DlgRatio: {6:P1} | Excl/1k: {7}" -f `
        $b.book_name, $b.detected_encoding, $b.detected_chapters, $b.total_non_ws_chars, `
        $b.sentence_length.median, $b.paragraph_length.median, $b.dialogue_char_ratio, $b.punctuation_per_1k.exclamation)
}
Write-Output ("Recommended Targets -> SentMed: {0}-{1} | ParaMed: {2}-{3} | MinShortSent: {4:P1} | MaxLongSent: {5:P1} | Dlg: {6:P1}-{7:P1} | MaxExcl/1k: {8}" -f `
    $recommended.sentence_length_median_range[0], $recommended.sentence_length_median_range[1], `
    $recommended.paragraph_length_median_range[0], $recommended.paragraph_length_median_range[1], `
    $recommended.short_sentence_ratio_min, $recommended.long_sentence_ratio_max, `
    $recommended.dialogue_char_ratio_range[0], $recommended.dialogue_char_ratio_range[1], `
    $recommended.exclamation_per_1k_max)
if (-not [string]::IsNullOrEmpty($OutputJson)) {
    Write-Output "Saved JSON: $OutputJson"
}
if (-not [string]::IsNullOrEmpty($SamplesDir)) {
    Write-Output "Saved Samples: $SamplesDir"
}
