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
  if(!$env:CANON_RUNTIME){throw 'Tentukan CANON_RUNTIME dari paket resmi EDSDK_64/Dll'}
  $runtime=Join-Path $Target 'runtime'
  New-Item $runtime -ItemType Directory -Force | Out-Null
  foreach($dll in @('EDSDK.dll','EdsImage.dll')){
    $file=Join-Path $env:CANON_RUNTIME $dll
    Copy-Item -LiteralPath $file -Destination $runtime
  }
  (Get-Item "$runtime/EDSDK.dll").VersionInfo.FileVersion
}
