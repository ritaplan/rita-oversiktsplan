param([Parameter(Mandatory = $true)][string]$In, [string]$Out = "")
# Öppnar ett Word-dokument i en egen, osynlig Word, uppdaterar innehållsförteckningen och sparar det, så att
# förteckningen får sidnummer och Word skriver var sidorna bryts (w:lastRenderedPageBreak, som webbkartan använder).
# Word stängs efteråt. Används för exemplet på planhandling:
#
#     python tools/skapa_exempel_planhandling.py
#     powershell -File tools/spara_i_word.ps1 -In exempel/Exempel_planhandling_Exempelstad.docx
$In = (Resolve-Path $In).Path
if (-not $Out) { $Out = $In }  # utan -Out sparas dokumentet där det ligger
if ($Out -ne $In) {
    Copy-Item $In $Out -Force
    $Out = (Resolve-Path $Out).Path
}
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($Out, $false, $false, $false)
    $doc.Repaginate()
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    $doc.Repaginate()
    $pages = $doc.ComputeStatistics(2)
    $doc.Saved = $false
    $doc.Save()
    $doc.Close([ref]0)
    "Sparade $Out ($pages sidor)"
} finally {
    $word.Quit([ref]0)
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
