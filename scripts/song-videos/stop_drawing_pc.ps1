# Stops the drawing of one video on the PC with the whole row that runs it, and frees the video to be drawn again.
# The row's command window tries a drawing three times, so stopping only the drawing program starts it anew: the window has to end with it.
# Usage, started by stop_drawing.sh: powershell -ExecutionPolicy Bypass -File stop_drawing_pc.ps1 -Video <song>-<effect>[-tall]
param([Parameter(Mandatory = $true)][string]$Video)
Set-Location C:\Users\Khale\song-visualizer
$all = Get-CimInstance Win32_Process
$drawing = $all | Where-Object { $_.Name -eq 'node.exe' -and $_.CommandLine -match ('--output out\\' + [regex]::Escape($Video) + '\.mp4') }
foreach ($one in $drawing) {
  $top = $one
  while ($parent = $all | Where-Object { $_.ProcessId -eq $top.ParentProcessId -and $_.Name -eq 'cmd.exe' }) { $top = $parent }
  "stopping $($top.Name) $($top.ProcessId): $($top.CommandLine)"
  taskkill /pid $top.ProcessId /t /f | Out-Null
}
if (-not $drawing) { "nothing draws $Video" }
Start-Sleep -Seconds 2
foreach ($old in "out\$Video.json", "queue-$Video.log", "queue-$Video-drawing.log", "claims\$Video") { if (Test-Path $old) { Remove-Item $old -Recurse } }
if (Test-Path "claims\$Video") { "STILL CLAIMED: $Video" } else { "FREE TO DRAW: $Video" }
