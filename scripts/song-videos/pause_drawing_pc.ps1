# Freezes the drawing of one video on the PC where it is, with the row that runs it, so that its graphics card is free for other work; -Resume lets it go on.
# It keeps its memory on the card while it is frozen. When the drawing does not survive the pause, its row draws the video again by itself.
# Usage, started by pause_drawing.sh: powershell -ExecutionPolicy Bypass -File pause_drawing_pc.ps1 -Video <song>-<effect>[-tall] [-Resume]
param([Parameter(Mandatory = $true)][string]$Video, [switch]$Resume)
Add-Type -Name Native -Namespace Pause -MemberDefinition '[DllImport("ntdll.dll")] public static extern int NtSuspendProcess(IntPtr handle); [DllImport("ntdll.dll")] public static extern int NtResumeProcess(IntPtr handle);'
$all = Get-CimInstance Win32_Process
$drawing = @($all | Where-Object { $_.Name -eq 'node.exe' -and $_.CommandLine -match ('--output out\\' + [regex]::Escape($Video) + '\.mp4') })
if (-not $drawing) { "nothing draws $Video"; exit 1 }

# the drawing program first, then everything it started: the browser, its graphics process and the video writer
$family = @($drawing)
for ($place = 0; $place -lt $family.Count; $place++) { $family += @($all | Where-Object { $_.ParentProcessId -eq $family[$place].ProcessId -and $family.ProcessId -notcontains $_.ProcessId }) }
if ($Resume) { [array]::Reverse($family) }
$done = 0
foreach ($one in $family) {
  $process = Get-Process -Id $one.ProcessId -ErrorAction SilentlyContinue
  if (-not $process) { continue }
  $answer = if ($Resume) { [Pause.Native]::NtResumeProcess($process.Handle) } else { [Pause.Native]::NtSuspendProcess($process.Handle) }
  if ($answer -eq 0) { $done++ }
}
"$(if ($Resume) { 'GOES ON' } else { 'PAUSED' }): $Video, $done of $($family.Count) processes"
