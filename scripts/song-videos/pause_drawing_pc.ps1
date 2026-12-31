# Freezes the drawing of one video on the PC where it is, with the row that runs it, so that its graphics card is free for other work; -Resume lets it go on.
# It keeps its memory on the card while it is frozen. When the drawing does not survive the pause, its row draws the video again by itself.
# Usage, started by pause_drawing.sh: powershell -ExecutionPolicy Bypass -File pause_drawing_pc.ps1 -Video <song>-<effect>[-tall] [-Resume]
#   or -Card 5060 [-Resume] for every drawing on that graphics card. A drawing that already stands still is not paused again, and one -Resume always wakes it.
# It ends with PAUSED, STOOD STILL ALREADY or GOES ON.
param([string]$Video, [string]$Card, [switch]$Resume)
if (-not $Video -and -not $Card) { 'name a video or a card'; exit 1 }
Add-Type -Name Native -Namespace Pause -MemberDefinition '[DllImport("kernel32.dll")] public static extern IntPtr OpenThread(uint access, bool inherit, uint id); [DllImport("kernel32.dll")] public static extern uint SuspendThread(IntPtr handle); [DllImport("kernel32.dll")] public static extern uint ResumeThread(IntPtr handle); [DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr handle);'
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

# Windows counts the pauses of each thread, and SuspendThread and ResumeThread answer with the count before the call. Only that count is asked here:
# the state Windows shows for a thread says nothing sure, since a video writer that waits for its next picture never shows as suspended.
# A pause leaves every thread with one pause, whatever it had, and a resume takes all of them away. Answers with the number of threads changed, or -1.
$FAILED = [uint32]::MaxValue
function Set-ProcessPause([int]$ProcessId, [bool]$IsPause) {
  $changedThreads = 0
  # a thread born while the others are being paused is found in the second or third round
  for ($round = 0; $round -lt 3; $round++) {
    $process = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if (-not $process) { return $changedThreads }
    foreach ($thread in $process.Threads) {
      $handle = [Pause.Native]::OpenThread(2, $false, [uint32]$thread.Id)          # 2: the right to suspend and resume
      if ($handle -eq [IntPtr]::Zero) { continue }                                 # the thread ended since the list was read
      try {
        if ($IsPause) {
          $before = [Pause.Native]::SuspendThread($handle)
          if ($before -eq $FAILED) { return -1 }
          if ($before -eq 0) { $changedThreads++ } else { [void][Pause.Native]::ResumeThread($handle) }
        } else {
          do { $before = [Pause.Native]::ResumeThread($handle); if ($before -eq $FAILED) { return -1 }; if ($before -eq 1) { $changedThreads++ } } while ($before -gt 1)
        }
      } finally { [void][Pause.Native]::CloseHandle($handle) }
    }
  }
  return $changedThreads
}
$done = 0
$changed = 0
foreach ($one in $family) {
  $answer = Set-ProcessPause -ProcessId $one.ProcessId -IsPause (-not $Resume)
  if ($answer -ge 0) { $done++; $changed += $answer }
}
$word = if ($Resume) { 'GOES ON' } elseif ($changed -eq 0) { 'STOOD STILL ALREADY' } else { 'PAUSED' }
"${word}: $Video, $done of $($family.Count) processes"
