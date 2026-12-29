param([ValidateSet("portable","installer","all","diagnose")][string]$Mode="all")
$ErrorActionPreference="Stop"
Set-Location (Join-Path $PSScriptRoot "..")
function Invoke-Checked {
    param([string]$File,[string[]]$Argv)
    if ($env:GITHUB_ACTIONS -eq "true") {
        $Label = "$([IO.Path]::GetFileName($File)) $($Argv[0]) $($Argv[1])"
        Write-Host "::notice title=Langkah::$Label"
        & $File @Argv 2>&1 | Tee-Object -Variable Lines | Out-Host
        $Code = $LASTEXITCODE
        if ($Code -ne 0) {
            $UiError = ($Lines | ForEach-Object { "$_" } | Where-Object { $_ -match 'E2E_FAILURE' -and $_ -notmatch '(?i)https?://|token|password|secret|signature=' } | Select-Object -First 1)
            if($UiError){ Write-Host "::error title=Playwright::$UiError" }
            $Details = ($Lines | ForEach-Object { "$_" } |
              Where-Object { $_ -match '(?i)error|failed|exception|assert|traceback|not found|app[\/].+py|tests[\/].+py' -and $_ -notmatch '(?i)https?://|token|password|secret|authorization|signature=' } |
              Select-Object -Last 12) -join ' / '
            $Details = $Details -replace '[%\r\n]', ' '
            Write-Host "::error title=Gagal::$Label ($Code) $($Details.Substring(0,[Math]::Min(2000,$Details.Length)))"
            throw "$File returned $Code"
        }
    } else {
        & $File @Argv
        if ($LASTEXITCODE -ne 0) { throw "$File returned $LASTEXITCODE" }
    }
}
$Root=(Get-Location).Path
$Python=if(Test-Path ".venv/Scripts/python.exe"){ Join-Path $Root ".venv/Scripts/python.exe" }else{"python"}
if($Mode -eq "diagnose"){
    Write-Host "Impact installed:" (Test-Path "$env:WINDIR/Fonts/impact.ttf")
    Write-Host "Application sources:" (Test-Path "app/main.py")
    Write-Host "Installer compiler:" ([bool](Get-Command ISCC.exe -ErrorAction SilentlyContinue))
    Invoke-Checked $Python @("tools/check_kit.py")
    if(Test-Path frontend/dist/index.html){Invoke-Checked $Python @("app/main.py","--diagnostics")}
    exit 0
}
foreach($File in @("app/main.py","frontend/index.html","frontend/package-lock.json","windows/TJ-ID-Studio.spec","tools/acceptance.py")){
    if(!(Test-Path $File)){throw "Belum dapat build. Codex perlu menyelesaikan $File sesuai MASTER_PROMPT.md"}
}
$Tag="1.1.0-rc."+(Get-Date -Format "yyyyMMddHHmmss")
$Out=Join-Path $Root "release/$Tag"
New-Item -ItemType Directory -Path $Out | Out-Null
Invoke-Checked $Python @("tools/check_kit.py")
Invoke-Checked $Python @("-m","ruff","check","app","tests","tools/acceptance.py","windows/guides.py")
Invoke-Checked "npm.cmd" @("--prefix","frontend","ci")
Invoke-Checked "npm.cmd" @("--prefix","frontend","test")
Invoke-Checked "npm.cmd" @("--prefix","frontend","run","build")
Push-Location frontend
try { Invoke-Checked "npx.cmd" @("--no-install","playwright","install","chromium") } finally { Pop-Location }
Invoke-Checked $Python @("app/main.py","--self-test")
Invoke-Checked $Python @("windows/guides.py")
Invoke-Checked $Python @("-m","PyInstaller","--clean","--noconfirm","--distpath","build/$Tag/dist","--workpath","build/$Tag/work","windows/TJ-ID-Studio.spec")
$Stage=Join-Path $Root "build/$Tag/dist/TJ-ID-Studio"
$Exe=Join-Path $Stage "TJ-ID-Studio.exe"
if(!(Test-Path $Exe)){throw "Executable missing"}
$Bad=Get-ChildItem -Path $Stage -File -Recurse | Where-Object { $_.Name -match '(?i)impact\.ttf|\.sqlite|_Filled\.pdf|Audit_KruID|Dummy_600|\.env$|\.cr3$' }
if($Bad){throw "Found excluded file(s) in release"}
Write-Host "::notice title=Langkah::Smoke EXE"
$Smoke=Start-Process -FilePath $Exe -ArgumentList '--self-test' -Wait -PassThru
if($Smoke.ExitCode -ne 0){Write-Host "::error::Smoke EXE gagal ($($Smoke.ExitCode))"; throw "Frozen application failed self-test"}
# acceptance.py includes the complete pytest and Playwright suites.
Invoke-Checked $Python @("tools/acceptance.py","--synthetic","600","--out","$Out/qa")
$Commit=(git rev-parse HEAD)
if($LASTEXITCODE -ne 0){throw "Tidak dapat menentukan commit"}
$Summary=Get-Content "$Out/qa/summary.json" -Raw -Encoding UTF8 | ConvertFrom-Json
if(($Summary.unique -join ",") -ne "120,255,600" -or $Summary.status -ne "PASS" -or $Summary.verified_photo_markers -ne 1200){throw "QA tidak lengkap"}
$Docs=Join-Path $Out "Panduan"
New-Item -ItemType Directory -Path $Docs | Out-Null
Copy-Item "build/guides/Panduan-*.pdf","sample-data/Master_Karyawan.xlsx","QA_REPORT.md","docs/Board-v11.md","$Out/qa/summary.json" $Docs
@("# TJ ID Studio $Tag","Commit $Commit","Self-test EXE lulus. Simulasi 600 kru, 1200 penanda, 3600 keluaran individual.","Lihat summary.json dan QA_REPORT.md. T10 sampai T12 serta produksi dengan Impact masih memerlukan bukti lapangan.") | Set-Content "$Docs/Test-Report.md" -Encoding UTF8
Copy-Item -Recurse $Docs "$Stage/Panduan"
Compress-Archive -Path $Docs -DestinationPath "$Out/TJ-ID-Studio-Panduan-$Tag.zip"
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
if($env:GITHUB_ACTIONS -eq 'true' -and $env:RUNNER_ENVIRONMENT -eq 'github-hosted' -and $Mode -eq 'all'){
    $Check=Join-Path $env:RUNNER_TEMP "TJ-check-$Tag"
    Expand-Archive -Path "$Out/TJ-ID-Studio-Portable-$Tag.zip" -DestinationPath "$Check/portable"
    function Test-Launcher([string]$Path) {
        $Run=Start-Process -FilePath $Path -ArgumentList '--self-test' -PassThru -Wait
        if ($Run.ExitCode -ne 0) { throw "Smoke launcher gagal" }
    }
    Test-Launcher "$Check/portable/TJ-ID-Studio/TJ-ID-Studio.exe"
    $Install=Join-Path $Check "installed"
    $Setup=Join-Path $Out "TJ-ID-Studio-Setup-$Tag.exe"
    foreach($Attempt in 1,2) {
        $Run=Start-Process -FilePath $Setup -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',('/DIR="'+$Install+'"')) -Wait -PassThru
        if($Run.ExitCode -ne 0){ throw "Instalasi gagal" }
        Test-Launcher "$Install/TJ-ID-Studio.exe"
    }
    $Remove=Start-Process -FilePath "$Install/unins000.exe" -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART') -Wait -PassThru
    if($Remove.ExitCode -ne 0 -or (Test-Path "$Install/TJ-ID-Studio.exe")){ throw "Uninstall gagal" }
    "Smoke portable, instalasi, instal ulang dan uninstall di runner lulus untuk $Commit." >> $env:GITHUB_STEP_SUMMARY
}
"Commit $Commit" | Set-Content "$Out/qa/source.txt"
Get-ChildItem $Out -File | ForEach-Object { (Get-FileHash $_.FullName -Algorithm SHA256).Hash+"  "+$_.Name } | Set-Content "$Out/SHA256SUMS.txt" -Encoding ASCII
Write-Host "Candidate only. Test on the target PC before release. $Out"
