# Freezes the drawing of one video on the PC where it is, with the row that runs it, so that its graphics card is free for other work; -Resume lets it go on.
# It keeps its memory on the card while it is frozen. When the drawing does not survive the pause, its row draws the video again by itself.
# Usage, started by pause_drawing.sh: powershell -ExecutionPolicy Bypass -File pause_drawing_pc.ps1 -Video <song>-<effect>[-tall] [-Resume]
#   or -Card 5060 [-Resume] for every drawing on that graphics card. A drawing that already stands still is not paused again, and one -Resume always wakes it.
# It ends with PAUSED, STOOD STILL ALREADY or GOES ON.
param([string]$Video, [string]$Card, [switch]$Resume)
if (-not $Video -and -not $Card) { 'name a video or a card'; exit 1 }
Add-Type -Name Native -Namespace Pause -MemberDefinition '[DllImport("ntdll.dll")] public static extern int NtSuspendProcess(IntPtr handle); [DllImport("ntdll.dll")] public static extern int NtResumeProcess(IntPtr handle);'
$all = Get-CimInstance Win32_Process
$drawings = @($all | Where-Object { $_.Name -eq 'node.exe' -and $_.CommandLine -match '--output out\\' })
if ($Video) {
  $drawing = @($drawings | Where-Object { $_.CommandLine -match ('--output out\\' + [regex]::Escape($Video) + '\.mp4') })
  if (-not $drawing) { "nothing draws $Video"; exit 1 }
} else {
  $drawing = @($drawings | Where-Object { $_.CommandLine -match "RTX $Card" })
  # an idle card is no fault: there is nothing to pause
  if (-not $drawing) { "nothing draws on the RTX $Card"; exit 0 }
  $Video = ($drawing | ForEach-Object { [regex]::Match($_.CommandLine, '--output out\\(.+?)\.mp4').Groups[1].Value }) -join ' and '
}

# the drawing program first, then everything it started: the browser, its graphics process and the video writer
$family = @($drawing)
for ($place = 0; $place -lt $family.Count; $place++) { $family += @($all | Where-Object { $_.ParentProcessId -eq $family[$place].ProcessId -and $family.ProcessId -notcontains $_.ProcessId }) }
if ($Resume) { [array]::Reverse($family) }

# Windows counts the pauses of a process, so the state is read first: a second pause would need a second resume
function Test-IsFrozen([int]$ProcessId) {
  $process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
  if (-not $process) { return $false }
  $threads = @($process.Threads)
  $still = @($threads | Where-Object { $_.ThreadState -eq 'Wait' -and $_.WaitReason -eq 'Suspended' })
  return $still.Count * 2 -gt $threads.Count
}
$done = 0
$changed = 0
foreach ($one in $family) {
  $process = Get-Process -Id $one.ProcessId -ErrorAction SilentlyContinue
  if (-not $process) { continue }
  # 20 is far above any number of pauses laid on one drawing, and keeps the loop from running for ever on a process Windows does not wake
  for ($try = 0; $try -lt 20 -and (Test-IsFrozen $one.ProcessId) -eq [bool]$Resume; $try++) {
    $answer = if ($Resume) { [Pause.Native]::NtResumeProcess($process.Handle) } else { [Pause.Native]::NtSuspendProcess($process.Handle) }
    if ($answer -ne 0) { break }
    $changed++
  }
  if ((Test-IsFrozen $one.ProcessId) -ne [bool]$Resume) { $done++ }
}
$word = if ($Resume) { 'GOES ON' } elseif ($changed -eq 0) { 'STOOD STILL ALREADY' } else { 'PAUSED' }
"${word}: $Video, $done of $($family.Count) processes"
