# Starts keep_awake_while_working.ps1 anew on the PC, and keeps the PC awake itself until the new copy does. hold_pc_awake.sh runs it over SSH.
# A PC that nobody touched for a day goes to sleep within seconds once no program asks it to stay awake: ending the running copy first and starting
# the next one three seconds later put it to sleep in the middle of a film.
# It ends with RENEWED, or with STOPPED when the new copy did not start within 90 seconds.
Add-Type -Namespace Power -Name Hold -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint flags);'
[Power.Hold]::SetThreadExecutionState([uint32]2147483649) | Out-Null

function Test-CopyRuns {
    # A copy makes this name only after it has asked Windows to stay awake
    $found = $null
    $isThere = [System.Threading.Mutex]::TryOpenExisting('Global\keep-awake-while-working', [ref]$found)
    if ($found) { $found.Dispose() }
    return $isThere
}

$command = 'powershell -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File C:\Users\Khale\song-visualizer\keep_awake_while_working.ps1'
# 1. The running copy ends: an older text of it would go on and count fewer kinds of work
schtasks /end /tn keep-awake-work 2>$null | Out-Null
$deadline = (Get-Date).AddSeconds(20)
while ((Test-CopyRuns) -and (Get-Date) -lt $deadline) { Start-Sleep -Milliseconds 500 }

# 2. The new copy starts
schtasks /create /f /tn keep-awake-work /sc once /st 23:59 /tr $command 2>$null | Out-Null
schtasks /run /tn keep-awake-work | Out-Null
schtasks /change /tn keep-awake-work /disable | Out-Null

# 3. This request ends only once the new copy holds its own; a PC with busy disks needs up to a minute to start it
$deadline = (Get-Date).AddSeconds(90)
while (-not (Test-CopyRuns)) {
    if ((Get-Date) -gt $deadline) { 'STOPPED: the copy that keeps the PC awake did not start'; exit 1 }
    Start-Sleep -Milliseconds 500
}
'RENEWED'
