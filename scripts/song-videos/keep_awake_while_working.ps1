# Keeps the PC awake while a video is drawn (node), a song is made (acemusic), a dance is made (python of ComfyUI) or a scene is filmed or a picture drawn
# (python of WanGP), and ends 15 minutes after the last one.
# Windows counts only mouse and keyboard as use, so without this it goes to sleep in the middle of a drawing.
# Run by the PC's scheduled task keep-awake-work, which hold_pc_awake.sh starts from the Mac before each job. A second copy ends at once.
$mutex = New-Object System.Threading.Mutex($false, 'keep-awake-while-working')
if (-not $mutex.WaitOne(0)) { exit }
Add-Type -Namespace Power -Name Hold -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint flags);'
$lastWork = Get-Date
while (((Get-Date) - $lastWork).TotalMinutes -lt 15) {
    # 0x80000001 = lasting request (ES_CONTINUOUS) for the system only (ES_SYSTEM_REQUIRED): the screen may still turn off
    [Power.Hold]::SetThreadExecutionState([uint32]2147483649) | Out-Null
    $work = Get-Process node, acemusic, ffmpeg -ErrorAction SilentlyContinue
    # dances come from ComfyUI's Python, filmed scenes and pictures from WanGP's
    if (-not $work) { $work = Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like 'D:\comfyui-dancing\*' -or $_.Path -like '*\Wan2GP\*' } }
    if ($work) { $lastWork = Get-Date }
    Start-Sleep -Seconds 30
}
[Power.Hold]::SetThreadExecutionState([uint32]2147483648) | Out-Null
