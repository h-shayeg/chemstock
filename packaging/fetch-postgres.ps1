# Downloads EDB's portable PostgreSQL for Windows and keeps only what the app
# needs: bin (server and tools, incl. pg_dump for backups), lib and share.
# Leaves out pgAdmin, documentation, headers and debug symbols.
#
#   ./packaging/fetch-postgres.ps1 -Version 17.12-4 -Destination packaging/build/postgres
#
# The version must be one EDB publishes as a binaries zip; see
# https://www.enterprisedb.com/download-postgresql-binaries
param(
    [Parameter(Mandatory = $true)][string]$Version,
    [Parameter(Mandatory = $true)][string]$Destination
)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"  # the progress bar slows downloads a lot

$name = "postgresql-$Version-windows-x64-binaries.zip"
$url = "https://get.enterprisedb.com/postgresql/$name"
$work = Join-Path ([IO.Path]::GetTempPath()) "chemstock-postgres"
if (Test-Path $work) { Remove-Item -Recurse -Force $work }
New-Item -ItemType Directory -Force $work | Out-Null
$zip = Join-Path $work $name

Write-Host "Downloading $url"
Invoke-WebRequest $url -OutFile $zip
Invoke-WebRequest "$url.sha256" -OutFile "$zip.sha256"

# EDB publishes a checksum next to every zip; refuse a file that does not match.
$expected = ((Get-Content "$zip.sha256" -Raw).Trim() -split '\s+')[0].ToLower()
$actual = (Get-FileHash $zip -Algorithm SHA256).Hash.ToLower()
if ($actual -ne $expected) { throw "Checksum mismatch for ${name}: expected $expected, got $actual" }
Write-Host "Checksum OK: $actual"

# Windows' own tar reads zip files and can extract just the folders we need.
& "$env:SystemRoot\System32\tar.exe" -xf $zip -C $work pgsql/bin pgsql/lib pgsql/share
if ($LASTEXITCODE -ne 0) { throw "Extracting $name failed" }
$pgsql = Join-Path $work "pgsql"

# Not needed at run time: debug symbols and import libraries for compilers.
Get-ChildItem $pgsql -Recurse -Include *.pdb | Remove-Item -Force
Get-ChildItem (Join-Path $pgsql "lib") -Filter *.lib | Remove-Item -Force

# PostgreSQL needs the Visual C++ runtime. Ship it next to the programs, so
# computers without the runtime installed still work.
$bin = Join-Path $pgsql "bin"
foreach ($dll in "vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll") {
    if (-not (Test-Path (Join-Path $bin $dll))) {
        Copy-Item (Join-Path "$env:SystemRoot\System32" $dll) $bin
        Write-Host "Added $dll"
    }
}

if (Test-Path $Destination) { Remove-Item -Recurse -Force $Destination }
New-Item -ItemType Directory -Force (Split-Path $Destination -Parent) | Out-Null
Move-Item $pgsql $Destination
& (Join-Path $Destination "bin\postgres.exe") --version
$size = (Get-ChildItem $Destination -Recurse | Measure-Object Length -Sum).Sum / 1MB
Write-Host ("PostgreSQL is in {0} ({1:N0} MB)" -f $Destination, $size)
