param([Parameter(Mandatory)][string]$Target,[switch]$Canon)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if ($Canon -and $env:GITHUB_ACTIONS){throw 'SDK hanya untuk build lokal'}
cmake -S $PSScriptRoot -B build/canon -A x64 -DTJ_TEST_DLL=ON
cmake --build build/canon --config Release --parallel 2
& ./build/canon/Release/test_ptp.exe
New-Item $Target -ItemType Directory -Force | Out-Null
Copy-Item build/canon/Release/bridge.exe $Target
if($Canon){
  $runtime=Join-Path $Target 'runtime'
  if($env:CANON_SDK_ZIP){
    python sdk_package.py $env:CANON_SDK_ZIP $runtime
  } elseif ($env:CANON_RUNTIME) {
    python sdk_package.py $env:CANON_RUNTIME $runtime --folder
  } else {throw 'Tentukan CANON_SDK_ZIP atau CANON_RUNTIME resmi'}
  (Get-Item "$runtime/EDSDK.dll").VersionInfo.FileVersion
}
