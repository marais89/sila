# Windows x64, Python 3.12. Run from a trusted local checkout.
param([string]$Python = "python")
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    function Assert-SilaExit {
        if ($LASTEXITCODE -ne 0) { throw "Échec de la commande ($LASTEXITCODE)" }
    }
    if (!(Test-Path .venv/Scripts/python.exe)) {
        & $Python -m venv .venv
        Assert-SilaExit
    }
    & .venv/Scripts/python.exe -m pip install --only-binary=:all: -r requirements.txt
    Assert-SilaExit
    if (!(Test-Path .runtime/private)) {
        New-Item -ItemType Directory .runtime/private -Force | Out-Null
    }
    $sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    & "$env:SystemRoot\System32\icacls.exe" .runtime/private /inheritance:r /grant:r "*${sid}:(OI)(CI)F" "*S-1-5-18:(OI)(CI)F"
    Assert-SilaExit
    if (!(Test-Path .runtime/pgsql/bin/pg_ctl.exe)) {
        $url = 'https://get.enterprisedb.com/postgresql/postgresql-18.7-4-windows-x64-binaries.zip'
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile .runtime/pg.zip
        if ((Get-FileHash .runtime/pg.zip).Hash -ne 'c9bf7cec5fc3943bd89a3212db22d23394b1b14fa021432395bd1cbd05e77347') { throw 'Archive PostgreSQL invalide' }
        & .venv/Scripts/python.exe -c "import zipfile; z=zipfile.ZipFile('.runtime/pg.zip'); z.extractall('.runtime',[p for p in z.namelist() if p.startswith(('pgsql/bin/','pgsql/share/','pgsql/lib/'))])"
        Assert-SilaExit
    }
    & .venv/Scripts/python.exe local.py init
    Assert-SilaExit
} finally {
    Pop-Location
}
