# Keeps the PC awake while a video is drawn (node), a song is made (acemusic), a dance is made (python of ComfyUI) or a scene is filmed or a picture drawn
# (python of WanGP), a dancer is cut out, a video is read from here while it goes up, or files are stored on its drives (tar), and ends 15 minutes after the last one.
# Windows counts only mouse and keyboard as use, so without this it goes to sleep in the middle of a drawing.
# Run by the PC's scheduled task keep-awake-work, which renew_keep_awake_pc.ps1 starts before each job. A second copy ends at once.
Add-Type -Namespace Power -Name Hold -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint flags);'
# Before the name below exists: renew_keep_awake_pc.ps1 lets go of its own request as soon as it finds that name
[Power.Hold]::SetThreadExecutionState([uint32]2147483649) | Out-Null
$mutex = New-Object System.Threading.Mutex($false, 'Global\keep-awake-while-working')
if (-not $mutex.WaitOne(0)) { exit }
$lastWork = Get-Date
while (((Get-Date) - $lastWork).TotalMinutes -lt 15) {
    # 0x80000001 = lasting request (ES_CONTINUOUS) for the system only (ES_SYSTEM_REQUIRED): the screen may still turn off
    [Power.Hold]::SetThreadExecutionState([uint32]2147483649) | Out-Null
    # tar takes in the run folders and videos that another computer stores on the drives here
    $work = Get-Process node, acemusic, ffmpeg, tar -ErrorAction SilentlyContinue
    # dances come from ComfyUI's Python, filmed scenes and pictures from WanGP's
    if (-not $work) { $work = Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.Path -like 'D:\comfyui-dancing\*' -or $_.Path -like '*\Wan2GP\*' } }
    # an upload reads its video with read_file_part.py; the programs sent from the Mac are called <work>_pc.py
    if (-not $work) { $work = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'read_file_part\.py|_pc\.py' } }
    if ($work) { $lastWork = Get-Date }
    Start-Sleep -Seconds 30
}
[Power.Hold]::SetThreadExecutionState([uint32]2147483648) | Out-Null
