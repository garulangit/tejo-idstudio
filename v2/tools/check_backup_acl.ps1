# Uji integrasi di VM GitHub sekali pakai, tidak didistribusikan bersama aplikasi.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
if ($env:TEJO_RUNNER -ne 'github-hosted' -or $env:GITHUB_ACTIONS -ne 'true') {
    throw 'Hanya untuk runner Windows sekali pakai'
}

Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Principal;
using Microsoft.Win32.SafeHandles;

public static class TejoAclCheck {
    [DllImport("advapi32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern bool LogonUser(string user, string domain, string password,
        int type, int provider, out SafeAccessTokenHandle token);

    public static void Check(string name, string password, string control, string[] files) {
        SafeAccessTokenHandle token;
        if (!LogonUser(name, ".", password, 2, 0, out token))
            throw new Win32Exception(Marshal.GetLastWin32Error());
        using (token) {
            WindowsIdentity.RunImpersonated(token, () => {
                if (File.ReadAllText(control).Trim() != "kontrol")
                    throw new Exception("Kontrol di folder induk tidak terbaca");
                foreach (string path in files) {
                    try { using (File.OpenRead(path)) {} }
                    catch (UnauthorizedAccessException) { continue; }
                    throw new Exception("Akun kedua dapat membaca " + path);
                }
            });
        }
    }
}
'@

$name = "TejoQA" + [guid]::NewGuid().ToString('N').Substring(0, 10)
$base = Join-Path $env:RUNNER_TEMP $name
$password = [guid]::NewGuid().ToString('N') + 'qX!7'
$account = New-LocalUser -Name $name -Password (ConvertTo-SecureString $password -AsPlainText -Force)
try {
    $users = Get-LocalGroup -SID 'S-1-5-32-545'
    if ($account.SID.Value -notin (Get-LocalGroupMember -Group $users).SID.Value) {
        Add-LocalGroupMember -Group $users -Member $account
    }
    New-Item -ItemType Directory -Path $base | Out-Null
    icacls $base /grant "*$($account.SID.Value):(OI)(CI)RX" | Out-Null
    $control = Join-Path $base 'kontrol.txt'
    Set-Content $control 'kontrol'
    @'
import sys
from contextlib import closing
from studio import Project, Worker
from test_ai import ON, MANUAL, D, sample

with closing(Project(sys.argv[1], "Uji ACL", True)) as p:
    w = Worker()
    w.p = p
    p.approve(D, sample(), MANUAL)
    w.call("aiSettings", {"values": ON})
    uid = p.owner(D[0])
    ref = dict(uid=uid, id=p.get(D[0])[1])
    w.call("aiAnalyze", ref)
    ref["token"] = p.state()["ai"][uid]["token"]
    for op in ("aiApply", "aiUndo"):
        result = w.call(op, dict(items=[ref], confirmed=True))["result"]
        assert result["count"] == 1
        ref = dict(uid=uid, id=p.get(D[0])[1])
    p.backup(sys.argv[1])
'@ | & .\.venv\Scripts\python.exe - $base
    $points = @(Get-ChildItem $base -Recurse -Directory -Filter 'Titik-Crop-*')
    if ($points.Count -ne 2) {throw 'Perlu dua titik pemulihan'}
    $files = @(Get-ChildItem $base -Recurse -File | Where-Object {
        $_.Name -in 'studio.sqlite','manifest.json' -or $_.Directory.Name -eq 'foto'
    })
    # 4 database (proyek, 2 titik crop, cadangan), 3 manifest dan 2 foto.
    if ($files.Count -ne 9) {throw "Jumlah berkas tidak sesuai: $($files.Count)"}
    [TejoAclCheck]::Check($name, $password, $control, $files.FullName)
    Write-Host "::notice::PASS akun kedua membaca kontrol induk, akses 9/9 berkas privat ditolak"
} finally {
    Remove-LocalUser -SID $account.SID
}
