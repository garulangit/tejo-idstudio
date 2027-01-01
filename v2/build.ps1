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
python -m PyInstaller --noconfirm --clean --onedir --name worker --add-data "ai:ai" --add-data "renderer/Templates:renderer/Templates" --add-data "renderer/mapping.json:renderer" --add-data "formats:formats" --add-data "canon-lock.json:." --collect-binaries pymupdf --collect-submodules pymupdf studio.py
# Worker hanya membaca gambar. Jangan bawa backend video eksternal OpenCV.
Get-ChildItem dist/worker/_internal/cv2 -Filter 'opencv_videoio_ffmpeg*.dll' -Recurse | Remove-Item
npm run package:win
$dir='release/win-unpacked'
& ./native/install.ps1 -Target "$PWD/$dir/resources/worker/canon" -Canon:$Canon
$blocked=Get-ChildItem $dir -Recurse -Include EDSDK*,EdsImage*,test_runtime*,test_bridge*,test_ptp*,impact.ttf,*.sqlite*,*.db,*.lib,*.xlsx | Where-Object {$_.Name -notin @('Master-Karyawan.xlsx','Photo-Merge.xlsx')}
if($Canon){$blocked=$blocked | Where-Object { $_.FullName -notin @("$((Resolve-Path $dir).Path)\resources\worker\canon\runtime\EDSDK.dll","$((Resolve-Path $dir).Path)\resources\worker\canon\runtime\EdsImage.dll") }}
if ($blocked){throw "Konten tak diizinkan $($blocked.Name)"}
Copy-Item README.md,QA.md $dir
New-Item -ItemType Directory -Force -Path "$dir/contracts","$dir/ai" | Out-Null
Copy-Item contracts/auto-center.md "$dir/contracts"
Copy-Item ai/SUMBER.md "$dir/ai"
python tools/ai_notices.py $dir
$docs = New-Item -ItemType Directory -Force -Path "$dir/docs/2.6"
Copy-Item docs/2.5 "$dir/docs/2.5" -Recurse -Force
Copy-Item docs/2.6/LAPANGAN.md,docs/2.6/CATATAN-RILIS.md,docs/2.6/*.png $docs.FullName
if ($Canon){ "This software is based in part on the work of the Independent JPEG Group." | Set-Content "$dir/ACKNOWLEDGMENTS.txt" }
$zip='release/TJ-ID-Studio-v2.6-win-x64-portable.zip'
Compress-Archive -Path "$dir/*" -DestinationPath $zip -Force
$tmp=Join-Path ([IO.Path]::GetTempPath()) ("TJ smoke "+[guid]::NewGuid())
Expand-Archive $zip $tmp
python check_bridge.py "$tmp/resources/worker/canon/bridge.exe" build/canon/Release/test_runtime.dll build/canon/Release/test_bridge.exe
$exe=Get-Item "$tmp/Tejo Card Studio.exe"
if ($exe.VersionInfo.ProductName -ne 'Tejo Card Studio' -or $exe.VersionInfo.ProductVersion -notlike '2.6.0*'){throw 'Metadata EXE salah'}
Add-Type -AssemblyName System.Drawing
$icon=[System.Drawing.Icon]::ExtractAssociatedIcon($exe.FullName)
if (!$icon){throw 'Ikon EXE tidak ada'}
$bmp=$icon.ToBitmap()
$yellow=0
for($x=0;$x -lt $bmp.Width;$x++){
  for($y=0;$y -lt $bmp.Height;$y++){
    $pixel=$bmp.GetPixel($x,$y)
    if($pixel.R -gt 220 -and $pixel.G -gt 155 -and $pixel.B -lt 115){$yellow++}
  }
}
if (!$yellow){throw 'Ikon EXE tidak memuat aksen Tejo'}
$bmp.Save("$PWD/release/icon.png",[System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
$icon.Dispose()
$p=Start-Process -FilePath "$tmp/Tejo Card Studio.exe" -ArgumentList '--smoke' -PassThru -RedirectStandardOutput "$tmp/out.log" -RedirectStandardError "$tmp/err.log"
if(!$p.WaitForExit(120000)){$p.Kill();throw 'Timeout desktop'}
Get-Content "$tmp/out.log","$tmp/err.log"
if($p.ExitCode -ne 0){throw "Smoke gagal $($p.ExitCode)"}
foreach($scale in @("1","1.25","1.5")) {
  $test=Start-Process -FilePath $exe.FullName -ArgumentList @("--smoke","--force-device-scale-factor=$scale") -PassThru -RedirectStandardOutput "$tmp/out-$scale.log" -RedirectStandardError "$tmp/err-$scale.log"
  if(!$test.WaitForExit(120000)){$test.Kill();throw "Timeout skala $scale"}
  Get-Content "$tmp/out-$scale.log","$tmp/err-$scale.log"
  if($test.ExitCode -ne 0){throw "Smoke skala gagal $scale"}
}
Write-Host "::notice::PASS Electron Windows tema gelap/terang dan faktor skala 1, 1.25, 1.5"
$hash=(Get-FileHash $zip).Hash
$impact=Test-Path "$env:WINDIR/Fonts/impact.ttf"
if($env:GITHUB_ACTIONS){Write-Host "::notice::Portable SHA256 $hash Impact=$impact"}
"$hash  $(Split-Path $zip -Leaf)" | Set-Content release/SHA256SUMS.txt
"Windows x64 • smoke YuNet + UI + simulator + render + buka ulang PASS • Probe USB, protokol PTP sintetis dan ABI EDSDK sintetis PASS • runtime Canon $Canon • tanpa tanda tangan • uji fisik 2.6 NOT RUN • lihat docs/2.6/LAPANGAN.md • $hash" | Set-Content release/QA.txt
