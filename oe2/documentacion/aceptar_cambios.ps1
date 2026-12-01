param($src,$dst)
$w = New-Object -ComObject Word.Application; $w.Visible=$false; $w.DisplayAlerts=0
try {
  $d=$w.Documents.Open($src,$false,$false)
  $d.TrackRevisions=$false
  $d.Revisions.AcceptAll()
  $d.SaveAs2($dst,16)
  $d.Close(0)
} finally { $w.Quit() }
