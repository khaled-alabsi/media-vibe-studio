# Fetches what the drawing of a song's video needs onto a Windows machine that has none of it: Node.js, three.js, Playwright with its browser, and FFmpeg.
# Copy it there, then: powershell -NoProfile -ExecutionPolicy Bypass -File set_up_drawing_pc.ps1 < nul
# Everything lands in C:\Users\Khale\song-visualizer (node\, node_modules\, ffmpeg\) and the browser in the user's own Playwright folder. Parts that are there stay.
# The scenes, the page and the songs come from the Mac. Ends with SETUP DONE or stops with the error of the part that failed.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$folder = "C:\Users\Khale\song-visualizer"
New-Item -ItemType Directory -Force $folder, "$folder\out", "$folder\input" | Out-Null
Set-Location $folder

function Get-Zip($address, $target, $proof) {
  if (Test-Path "$target\$proof") { return }
  $zip = "$folder\fetched.zip"
  $unpacked = "$folder\fetched"
  curl.exe -L -s -f -o $zip $address
  if ($LASTEXITCODE) { throw "download failed: $address" }
  if (Test-Path $unpacked) { Remove-Item -Recurse -Force $unpacked }
  New-Item -ItemType Directory $unpacked | Out-Null
  tar.exe -xf $zip -C $unpacked
  if ($LASTEXITCODE) { throw "unpacking failed: $address" }
  if (Test-Path $target) { Remove-Item -Recurse -Force $target }
  Move-Item (Get-ChildItem $unpacked | Select-Object -First 1).FullName $target
  Remove-Item -Recurse -Force $zip, $unpacked
}

Get-Zip "https://nodejs.org/dist/v24.11.0/node-v24.11.0-win-x64.zip" "$folder\node" "node.exe"
Get-Zip "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip" "$folder\ffmpeg" "bin\ffmpeg.exe"
$env:PATH = "$folder\node;$env:PATH"
if (-not (Test-Path "$folder\package.json")) { cmd /c "npm init -y > nul" }
cmd /c "npm install --no-audit --no-fund three@0.187.0 playwright@1.65.0"
if ($LASTEXITCODE) { throw "npm install failed" }
cmd /c "npx playwright install chromium"
if ($LASTEXITCODE) { throw "the browser was not installed" }
& "$folder\ffmpeg\bin\ffmpeg.exe" -hide_banner -version | Select-Object -First 1
"SETUP DONE"
