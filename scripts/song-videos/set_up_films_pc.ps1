# Sets up MiniMax H3 (films, dances with a guide clip, pictures) and BEN3 on a Windows machine that has none of them, all from public addresses.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File set_up_films_pc.ps1 <programs|models|check> [-Old] < nul
#   programs   WanGP with a Python environment of its own; -Old takes the PyTorch that still runs on a GTX 10 card
#   models     about 76 GB into C:\models, three files at a time; a download that broke off goes on where it stopped
#   check      names each file that is missing or has another size than its address says
# Both first parts may run side by side. Each ends with "<part> DONE" or stops with the error.
param([Parameter(Mandatory = $true)][ValidateSet("programs", "models", "check")][string]$Part, [switch]$Old)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$program = "C:\Users\Khale\Wan2GP"
$video = "C:\models\video\minimax-h3"
$image = "C:\models\image\wan2gp"
$wangp = "https://huggingface.co/DeepBeepMeep/MiniMax-H3/resolve/main"
$reader = "Qwen3-VL-32B-Instruct"

# In the order the tests need them: the parts all models share, the pictures, the films, the dances, the cut-out
$fileList = @(
  @("$wangp/$reader/qwen3vl-32B-MiniMax-H3-Q4_K_M.gguf", "$video\$reader\qwen3vl-32B-MiniMax-H3-Q4_K_M.gguf"),
  @("$wangp/minimax_h3_image/minimax_h3_image_vae_fp16.safetensors", "$image\minimax_h3_image\minimax_h3_image_vae_fp16.safetensors"),
  @("$wangp/MiniMax-H3-Image-pruned_rank8_int8_convrot.safetensors", "$image\MiniMax-H3-Image-pruned_rank8_int8_convrot.safetensors"),
  @("$wangp/minimax_h3/minimax_h3_video_vae_qkv_split_int8_convrot.safetensors", "$video\minimax_h3\minimax_h3_video_vae_qkv_split_int8_convrot.safetensors"),
  @("$wangp/MiniMax-H3-audio_vae_fp32.safetensors", "$video\MiniMax-H3-audio_vae_fp32.safetensors"),
  @("$wangp/loras/minimax_h3_lightx2v_fl2v_turbo_8step_alpha8_v1.1_768p_bf16.safetensors", "$program\loras\minimax_h3\minimax_h3_lightx2v_fl2v_turbo_8step_alpha8_v1.1_768p_bf16.safetensors"),
  @("$wangp/MiniMax-H3-FL2VA-pruned_rank8_int8_convrot.safetensors", "$video\MiniMax-H3-FL2VA-pruned_rank8_int8_convrot.safetensors"),
  @("https://huggingface.co/PramaLLC/BEN3/resolve/main/ben3.pth", "C:\models\cut-out\ben3\ben3.pth"),
  @("https://huggingface.co/PramaLLC/BEN3/resolve/main/ben3.py", "C:\models\cut-out\ben3\ben3.py"),
  @("$wangp/loras/minimax_h3_lightx2v_ref2v_turbo_8step_alpha8_v1.1_768p_bf16.safetensors", "$video\loras\minimax_h3_lightx2v_ref2v_turbo_8step_alpha8_v1.1_768p_bf16.safetensors"),
  @("https://huggingface.co/Alissonerdx/Minimax-H3-ComfyUI/resolve/main/loras/minimax_h3_motion_transfer_v2.0_ref2va_fro99.safetensors", "$program\loras\minimax_h3\minimax_h3_motion_transfer_v2.0_ref2va_fro99.safetensors"),
  @("https://huggingface.co/leejet/MiniMax-H3-GGUF/resolve/main/minimax_h3_ref2va_pruned-Q4_K_M.gguf", "$video\minimax_h3_ref2va_pruned-Q4_K_M.gguf")
)
foreach ($name in "TEXT_ENCODER_SOURCES.txt", "chat_template.json", "config.json", "preprocessor_config.json", "tokenizer_config.json", "vocab.json", "tokenizer.json") {
  $fileList = , @("$wangp/$reader/$name", "$video\$reader\$name") + $fileList
}

function Get-FarSize($address) {
  $said = curl.exe -s -L -I $address | Select-String "^content-length:\s*(\d+)"
  if (-not $said) { throw "no size for $address" }
  return [long]$said[-1].Matches[0].Groups[1].Value          # the last answer is the file's own, the ones before it only point further
}

if ($Part -eq "programs") {
  if (-not (Test-Path "$program\wgp.py")) {
    curl.exe -L -s -f -o C:\Users\Khale\wan2gp.zip https://github.com/deepbeepmeep/Wan2GP/archive/refs/heads/main.zip
    if ($LASTEXITCODE) { throw "WanGP was not downloaded" }
    tar.exe -xf C:\Users\Khale\wan2gp.zip -C C:\Users\Khale
    New-Item -ItemType Directory -Force $program | Out-Null
    robocopy C:\Users\Khale\Wan2GP-main $program /E /MOVE /NFL /NDL /NJH /NJS | Out-Null    # the models' part may have made the folder already
    Remove-Item C:\Users\Khale\wan2gp.zip
  }
  Set-Location $program
  python -m pip install --quiet --user uv
  $python = if ($Old) { "3.10" } else { "3.11" }
  if (-not (Test-Path .venv)) { cmd /c "python -m uv venv --python $python .venv 2>&1" }
  $env:VIRTUAL_ENV = "$program\.venv"
  # The builds for CUDA 12.8 and later hold no code for a GTX 10 card, the one for 12.6 does, whatever WanGP's README says
  $cuda = if ($Old) { "cu126" } else { "cu130" }
  $torch = "torch==2.10.0+$cuda torchvision==0.25.0+$cuda torchaudio==2.10.0+$cuda --index-url https://download.pytorch.org/whl/$cuda"
  cmd /c "python -m uv pip install -r requirements.txt 2>&1"
  if ($LASTEXITCODE) { throw "WanGP's packages were not installed" }
  cmd /c "python -m uv pip install $torch 2>&1"               # after the packages, which put another build in its place
  if ($LASTEXITCODE) { throw "PyTorch was not installed" }
  & .venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.cuda.get_device_name(0), torch.cuda.get_arch_list()); print((torch.ones(4, device='cuda') * 2).sum().item())"
  if ($LASTEXITCODE) { throw "PyTorch does not reach the card" }
}
if ($Part -eq "models") {
  foreach ($file in $fileList) { New-Item -ItemType Directory -Force (Split-Path $file[1]) | Out-Null }
  $waiting = [System.Collections.Queue]::new()
  foreach ($file in $fileList) { if (-not (Test-Path $file[1])) { $waiting.Enqueue($file) } }
  $running = @()
  while ($waiting.Count -or $running.Count) {
    while ($waiting.Count -and $running.Count -lt 3) {
      $file = $waiting.Dequeue()
      $process = Start-Process curl.exe -PassThru -WindowStyle Hidden -ArgumentList "-L -s -f -C - --retry 20 --retry-delay 5 --retry-all-errors -o `"$($file[1]).part`" $($file[0])"
      $null = $process.Handle                                # without it the exit code is lost once the process has ended
      $running += , @($process, $file)
    }
    Start-Sleep 1
    $still = @()
    foreach ($one in $running) {
      if (-not $one[0].HasExited) { $still += , $one; continue }
      if ($one[0].ExitCode) { throw "download failed with $($one[0].ExitCode): $($one[1][0])" }
      Move-Item "$($one[1][1]).part" $one[1][1]
      "$(Get-Date -Format HH:mm:ss) $(Split-Path $one[1][1] -Leaf)"
    }
    $running = $still
  }
}
if ($Part -eq "check") {
  foreach ($file in $fileList) {
    if (-not (Test-Path $file[1])) { "MISSING $($file[1])"; continue }
    $here = (Get-Item $file[1]).Length
    $there = Get-FarSize $file[0]
    if ($here -ne $there) { "OTHER SIZE $($file[1]): $here, its address says $there" }
  }
}
"$Part DONE"
