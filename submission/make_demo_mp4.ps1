$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$pythonPackages = Join-Path $root '.presentation-build\python-packages'
$video = Join-Path $PSScriptRoot 'CreditPulse_ControlRoom_Demo.webm'
$audio = Join-Path $root '.presentation-build\voiceover.wav'
$output = Join-Path $PSScriptRoot 'CreditPulse_ControlRoom_Demo.mp4'
if (!(Test-Path -LiteralPath $video) -or !(Test-Path -LiteralPath $audio)) {
    throw 'Create the browser video and voiceover first.'
}
$ffmpeg = python -c "import sys; sys.path.insert(0, r'$pythonPackages'); import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"
if (!$ffmpeg) { throw 'Could not locate imageio-ffmpeg. Install submission/requirements-media.txt.' }
$probe = & $ffmpeg -i $video 2>&1
$durationMatch = [regex]::Match(($probe -join "`n"), 'Duration:\s*(\d+):(\d+):([\d.]+)')
if (!$durationMatch.Success) { throw 'Could not read the recorded video duration.' }
$durationSeconds = ([int]$durationMatch.Groups[1].Value * 3600) + ([int]$durationMatch.Groups[2].Value * 60) + [double]::Parse($durationMatch.Groups[3].Value, [Globalization.CultureInfo]::InvariantCulture)
$durationLimit = $durationSeconds.ToString('0.###', [Globalization.CultureInfo]::InvariantCulture)
& $ffmpeg -y -i $video -i $audio -filter_complex '[0:v]format=yuv420p[v];[1:a]apad=pad_dur=10[a]' `
    -map '[v]' -map '[a]' -t $durationLimit -c:v libx264 -preset medium -crf 22 -c:a aac -b:a 128k -movflags +faststart $output
if ($LASTEXITCODE -ne 0) { throw "ffmpeg failed with exit code $LASTEXITCODE" }
Write-Output $output
