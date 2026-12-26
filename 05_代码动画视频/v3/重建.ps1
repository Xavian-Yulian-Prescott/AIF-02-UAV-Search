param([switch]$OnlyCheck,[switch]$Rebind,[string]$PythonExe)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$interpreter = Join-Path $env:USERPROFILE 'AppData/Local/ai-motion-creation/venv/Scripts/python.exe'
$second = Join-Path $env:USERPROFILE 'AppData/Local/Packages/OpenAI.Codex_2p2nqsd0c76g0/LocalCache/Local/ai-motion-creation/venv/Scripts/python.exe'
function Test-MotionPython([string]$candidate) {
    if (-not (Test-Path -LiteralPath $candidate)) {return $false}
    try {
        & $candidate -X utf8 -c 'import sys' 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch {return $false}
}
if ($PythonExe) {
    $interpreter=(Resolve-Path -LiteralPath $PythonExe).Path
    if (-not (Test-MotionPython $interpreter)) {throw 'Cannot start -PythonExe.'}
} elseif (-not (Test-MotionPython $interpreter)) {
    $interpreter=$second
    if(-not (Test-MotionPython $interpreter)) {throw 'Cannot start either ai-motion-creation environment.'}
}
function Assert-MovieStep {
    if($LASTEXITCODE -ne 0){throw "A step in the local build returned $LASTEXITCODE"}
}
$modules = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'
if (Test-Path -LiteralPath $modules) {$env:NODE_PATH=$modules+';'+$env:NODE_PATH}
Get-Command node,ffmpeg,ffprobe | Select-Object Name,Source
& $interpreter -X utf8 -c 'import sys;print(sys.executable);import numpy,scipy,soundfile,PIL,cv2'
Assert-MovieStep
node -e "console.log(require('@napi-rs/canvas/package.json').version)"
Assert-MovieStep
foreach ($n in 1..16) {
    $clip=Join-Path $PSScriptRoot ('../v3_audio/vo/vo_{0:00}.wav' -f $n)
    if(-not (Test-Path -LiteralPath $clip)){throw "Missing $clip. See README.md for the release audio bundle."}
}
if(-not $OnlyCheck -and -not (Test-Path -LiteralPath '../v3_audio/bgm/flow_bgm_210s.wav')){throw 'Missing original score. See README.md.'}
if($Rebind){& $interpreter -X utf8 bind.py;Assert-MovieStep}
& $interpreter -X utf8 build_v3_timeline.py
Assert-MovieStep
& $interpreter -X utf8 -c 'from pathlib import Path;from build_v3_timeline import read,sha;d=read(Path("record.json"));assert not d["is_mock"] and all(sha(Path("assets")/k)==v for k,v in d["hashes"].items());print(d["run"])'
Assert-MovieStep
if ($OnlyCheck) {
    node render.cjs preview 0 308 "8.2,25,41,60,81,95.6,99.2,118,144,156,174.2,196,217,234,263,288,300,306.8"
    Assert-MovieStep
    exit 0
}
$out=Join-Path $PSScriptRoot ('local-output-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -Path $out -ItemType Directory | Out-Null
& $interpreter -X utf8 mix_voice.py
Assert-MovieStep
$times='0','61.5','125.5','198.5','280.5','308'
for ($i=0;$i -lt 5;$i++) {
    node render.cjs master $times[$i] $times[($i+1)]
    Assert-MovieStep
}
& $interpreter -X utf8 finish.py $out
Assert-MovieStep
& $interpreter -X utf8 check_cut.py $out
Assert-MovieStep
ffmpeg -v error -y -ss 1.9 -i 'parts/film.mp4' -frames:v 1 -q:v 2 (Join-Path $out '开场.jpg')
Assert-MovieStep
Copy-Item -LiteralPath '本机试看.html' -Destination $out
Write-Output $out
