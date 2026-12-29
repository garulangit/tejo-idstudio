param([ValidateSet("portable","installer","all","diagnose")][string]$Mode="all")
$ErrorActionPreference="Stop"
Set-Location (Join-Path $PSScriptRoot "..")
function Invoke-Checked {
    param([string]$File,[string[]]$Argv)
    & $File @Argv
    if ($LASTEXITCODE -ne 0) { throw "$File returned $LASTEXITCODE" }
}
$Root=(Get-Location).Path
$Python=if(Test-Path ".venv/Scripts/python.exe"){ Join-Path $Root ".venv/Scripts/python.exe" }else{"python"}
if($Mode -eq "diagnose"){
    Write-Host "Impact installed:" (Test-Path "$env:WINDIR/Fonts/impact.ttf")
    Write-Host "Application sources:" (Test-Path "app/main.py")
    Write-Host "Installer compiler:" ([bool](Get-Command ISCC.exe -ErrorAction SilentlyContinue))
    Invoke-Checked $Python @("tools/check_kit.py")
    exit 0
}
foreach($File in @("app/main.py","frontend/index.html","frontend/package-lock.json","windows/TJ-ID-Studio.spec","tools/acceptance.py")){
    if(!(Test-Path $File)){throw "Belum dapat build. Codex perlu menyelesaikan $File sesuai MASTER_PROMPT.md"}
}
$Tag="1.0.0-rc."+(Get-Date -Format "yyyyMMddHHmmss")
$Out=Join-Path $Root "release/$Tag"
New-Item -ItemType Directory -Path $Out | Out-Null
Invoke-Checked $Python @("tools/check_kit.py")
Invoke-Checked $Python @("-m","pytest","tests","-q")
Invoke-Checked "npm.cmd" @("--prefix","frontend","ci")
Invoke-Checked "npm.cmd" @("--prefix","frontend","test")
Invoke-Checked "npm.cmd" @("--prefix","frontend","run","build")
Push-Location frontend
try { Invoke-Checked "npx.cmd" @("--no-install","playwright","install","chromium") } finally { Pop-Location }
Invoke-Checked "npm.cmd" @("--prefix","frontend","run","test:e2e")
Invoke-Checked $Python @("tools/acceptance.py","--synthetic","600","--out","$Out/qa")
Invoke-Checked $Python @("-m","PyInstaller","--clean","--noconfirm","--distpath","build/$Tag/dist","--workpath","build/$Tag/work","windows/TJ-ID-Studio.spec")
$Stage=Join-Path $Root "build/$Tag/dist/TJ-ID-Studio"
$Exe=Join-Path $Stage "TJ-ID-Studio.exe"
if(!(Test-Path $Exe)){throw "Executable missing"}
$Bad=Get-ChildItem -Path $Stage -File -Recurse | Where-Object { $_.Name -match '(?i)impact\.ttf|\.sqlite|_Filled\.pdf|Audit_KruID|Dummy_600|\.env$|\.cr3$' }
if($Bad){throw "Found excluded file(s) in release"}
$Smoke=Start-Process -FilePath $Exe -ArgumentList '--self-test' -Wait -PassThru
if($Smoke.ExitCode -ne 0){throw "Frozen application failed self-test"}
if($Mode -ne 'installer'){
    Compress-Archive -Path $Stage -DestinationPath "$Out/TJ-ID-Studio-Portable-$Tag.zip"
}
if($Mode -ne 'portable'){
    $Compiler=Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if($Compiler){ $ISCC=$Compiler.Source }else{ $ISCC=Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6/ISCC.exe" }
    if(!(Test-Path $ISCC)){throw 'Pasang Inno Setup 6 lalu ulangi.'}
    Invoke-Checked $ISCC @("/DStage=$Stage","/DOutputPath=$Out","/DBuildName=$Tag","windows/installer.iss")
    if(!(Test-Path "$Out/TJ-ID-Studio-Setup-$Tag.exe")){throw "Installer missing"}
}
Get-ChildItem $Out -File | ForEach-Object { (Get-FileHash $_.FullName -Algorithm SHA256).Hash+"  "+$_.Name } | Set-Content "$Out/SHA256SUMS.txt" -Encoding ASCII
Write-Host "Candidate only. Test on the target PC before release. $Out"
