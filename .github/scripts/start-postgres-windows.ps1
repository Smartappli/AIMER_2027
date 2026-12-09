# Start a private PostgreSQL 19 cluster on the disposable Windows runner.
$ErrorActionPreference = 'Stop'
$directory = Join-Path $env:RUNNER_TEMP 'aimer-pg19'
New-Item -ItemType Directory -Path $directory -ErrorAction Stop | Out-Null
$archive = Join-Path $directory 'postgres.zip'
$url = 'https://get.enterprisedb.com/postgresql/postgresql-19.0-1-windows-x64-binaries.zip'
$sha256 = 'bc397f1e58f018e364262074c2e9d960f6169e7436892dbe6e73313d1bb201ff'
curl.exe --fail --silent --show-error --location --retry 3 --retry-all-errors --output $archive $url
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL download failed' }
if ((Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash -ne $sha256) {
    throw 'Unexpected PostgreSQL archive checksum'
}
tar.exe -xf $archive -C $directory
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL extraction failed' }
$bin = Join-Path $directory 'pgsql/bin'
$data = Join-Path $directory 'data'
$log = Join-Path $directory 'postgres.log'
& "$bin/initdb.exe" -D $data -U postgres -A trust --encoding=UTF8 --locale=C
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL initialization failed' }
& "$bin/pg_ctl.exe" -D $data -l $log -o '-h 127.0.0.1 -p 55432' -w start
if ($LASTEXITCODE -ne 0) { throw 'PostgreSQL startup failed' }
'PGPORT=55432' | Out-File -FilePath $env:GITHUB_ENV -Encoding utf8 -Append
