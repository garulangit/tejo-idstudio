param([Parameter(Mandatory)] [string]$Target)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
if(!$env:CANON_EDSDK_ROOT -or !$env:CANON_RUNTIME){throw 'Tentukan CANON_EDSDK_ROOT dan CANON_RUNTIME dari SDK resmi x64'}
cmake -S $PSScriptRoot -B build/canon -A x64
cmake --build build/canon --config Release
New-Item $Target -ItemType Directory -Force | Out-Null
Copy-Item build/canon/Release/bridge.exe $Target
foreach($dll in @('EDSDK.dll','EdsImage.dll')){
 $file=Join-Path $env:CANON_RUNTIME $dll
 if(Test-Path $file){Copy-Item $file $Target}
}
if(!(Test-Path "$Target/EDSDK.dll")){throw 'EDSDK.dll tidak tersedia'}
(Get-Item "$Target/EDSDK.dll").VersionInfo.FileVersion
$tmp=New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid()))
'{"v":1,"requestId":"00000000-0000-4000-8000-000000000001","op":"probe","timeoutMs":5000}' | & "$Target/bridge.exe" $tmp.FullName
