param([switch]$Canon)
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$true
$env:PYTHONUTF8="1"
Set-Location $PSScriptRoot
python -m venv .venv
$env:Path="$PWD\.venv\Scripts;$env:Path"
python -m pip install -r requirements.lock pyinstaller==6.16.0
npm ci --no-audit --no-fund
python -B tools/check_kit.py
npm test
python -m PyInstaller --noconfirm --clean --onedir --name worker --add-data "renderer/Templates:renderer/Templates" --add-data "renderer/mapping.json:renderer" --add-data "formats:formats" --collect-binaries pymupdf --collect-submodules pymupdf studio.py
npm run package:win
$dir='release/win-unpacked'
& ./native/install.ps1 -Target "$PWD/$dir/resources/worker/canon" -Canon:$Canon
$blocked=Get-ChildItem $dir -Recurse -Include EDSDK*,EdsImage*,test_runtime*,test_ptp*,impact.ttf,*.sqlite*,*.db,*.lib,*.xlsx | Where-Object {$_.Name -notin @('Master-Karyawan.xlsx','Photo-Merge.xlsx')}
if (!$Canon -and $blocked){throw "Konten tak diizinkan $($blocked.Name)"}
Copy-Item README.md,QA.md $dir
$zip='release/TJ-ID-Studio-v2-win-x64-portable.zip'
Compress-Archive -Path "$dir/*" -DestinationPath $zip -Force
$tmp=Join-Path ([IO.Path]::GetTempPath()) ("TJ smoke "+[guid]::NewGuid())
Expand-Archive $zip $tmp
python check_bridge.py "$tmp/resources/worker/canon/bridge.exe" build/canon/Release/test_runtime.dll
$p=Start-Process -FilePath "$tmp/TJ ID Studio.exe" -ArgumentList '--smoke' -PassThru -RedirectStandardOutput "$tmp/out.log" -RedirectStandardError "$tmp/err.log"
if(!$p.WaitForExit(120000)){$p.Kill();throw 'Timeout desktop'}
Get-Content "$tmp/out.log","$tmp/err.log"
if($p.ExitCode -ne 0){throw "Smoke gagal $($p.ExitCode)"}
$hash=(Get-FileHash $zip).Hash
$impact=Test-Path "$env:WINDIR/Fonts/impact.ttf"
if($env:GITHUB_ACTIONS){Write-Host "::notice::Portable SHA256 $hash Impact=$impact"}
"$hash  $(Split-Path $zip -Leaf)" | Set-Content release/SHA256SUMS.txt
"Windows x64 • smoke UI + simulator + render + buka ulang PASS • Probe USB, protokol PTP sintetis dan ABI EDSDK sintetis PASS • runtime Canon $Canon • tanpa tanda tangan • R50 belum diuji • $hash" | Set-Content release/QA.txt
