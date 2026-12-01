param($src,$dst,$pdf)
$ErrorActionPreference = "Stop"
$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0
try {
  $d = $w.Documents.Open($src, $false, $false)
  $d.TrackRevisions = $false
  [void]$d.Fields.Update(); $d.Repaginate()
  foreach ($t in $d.TablesOfContents) { $t.Update() }
  foreach ($t in $d.TablesOfFigures) { $t.Update() }
  $d.Repaginate()
  foreach ($t in $d.TablesOfContents) { $t.UpdatePageNumbers() }
  foreach ($t in $d.TablesOfFigures) { $t.UpdatePageNumbers(); $t.Range.Font.Italic = 0; $t.Range.Font.Bold = 0 }
  "TOC: " + $d.TablesOfContents.Count + " TOF: " + $d.TablesOfFigures.Count + " | paginas: " + $d.ComputeStatistics(2) + " | revisiones: " + $d.Revisions.Count
  $d.SaveAs2($dst, 16)
  $d.ExportAsFixedFormat($pdf, 17)
  $d.Close(0)
} finally { $w.Quit() }
