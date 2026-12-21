param([ValidateSet('live','fixtures','manual')][string]$CameraMode='live')
$ErrorActionPreference='Stop'
$demoRoot=$PSScriptRoot
$python=Join-Path $demoRoot '.venv/Scripts/python.exe'
$env:PATH="$(Split-Path $python);$env:PATH"
$env:PERIMETER_CAMERA_MODE=$CameraMode
$webots=Join-Path ${env:ProgramFiles} 'Webots/msys64/mingw64/bin/webots.exe'
& $webots --mode=realtime (Join-Path $demoRoot 'worlds/unified_perimeter.wbt')
