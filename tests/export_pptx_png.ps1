# Export every slide of a PPTX to 1920x1080 PNG with Microsoft PowerPoint (Windows only).
# Usage: powershell -ExecutionPolicy Bypass -File tests\export_pptx_png.ps1 <pptx> <out_dir>
param([string]$Pptx, [string]$OutDir)
$Pptx = (Resolve-Path $Pptx).Path
New-Item -ItemType Directory -Force $OutDir | Out-Null
$OutDir = (Resolve-Path $OutDir).Path
$pp = New-Object -ComObject PowerPoint.Application
try {
  $pres = $pp.Presentations.Open($Pptx, $true, $false, $false)
  $i = 1
  foreach ($s in $pres.Slides) {
    $s.Export((Join-Path $OutDir "$i.png"), "PNG", 1920, 1080)
    $i++
  }
  $pres.Close()
  Write-Output "exported $($i - 1) slides to $OutDir"
} finally {
  $pp.Quit()
  [System.Runtime.Interopservices.Marshal]::ReleaseComObject($pp) | Out-Null
}
