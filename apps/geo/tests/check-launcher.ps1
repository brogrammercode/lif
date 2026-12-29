# Windows x64 launcher acceptance in an isolated app and data root.
$ErrorActionPreference = 'Stop'
$engine = (Get-Process -Id $PID).Path
$source = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$sandbox = Join-Path ([IO.Path]::GetTempPath()) ('onegeo bootstrap ' + [guid]::NewGuid().ToString('N'))
$app = Join-Path $sandbox 'app with spaces'
New-Item -ItemType Directory -Path $app -Force | Out-Null
foreach ($name in @('Run-Geo.ps1','runtime.lock.json','src','config')) {
    Copy-Item -LiteralPath (Join-Path $source $name) -Destination $app -Recurse
}
New-Item -ItemType Directory -Path (Join-Path $app 'tests') | Out-Null
Copy-Item -LiteralPath (Join-Path $source 'tests/fixtures') -Destination (Join-Path $app 'tests') -Recurse
$launcher = Join-Path $app 'Run-Geo.ps1'
$logs = Join-Path $sandbox 'launcher-stderr.txt'

function Invoke-Launcher([string[]]$Arguments, [int]$ExpectedExit) {
    $ErrorActionPreference = 'Continue'
    $output = & $engine -NoProfile -File $launcher @Arguments 2> $logs
    if ($LASTEXITCODE -ne $ExpectedExit) {
        throw ("Expected exit {0}, got {1}. {2}" -f $ExpectedExit, $LASTEXITCODE, (Get-Content -Raw -LiteralPath $logs))
    }
    $output
}

Push-Location $sandbox
try {
    $null = Invoke-Launcher @('doctor','--offline') 5
    if ((Get-Content -Raw -LiteralPath $logs) -notmatch 'unavailable offline') {
        throw 'Missing offline prerequisite was not diagnosed.'
    }
    $start = @{
        FilePath = $engine
        ArgumentList = @('-NoProfile','-File',('"{0}"' -f $launcher),'doctor')
        PassThru = $true
        WindowStyle = 'Hidden'
        RedirectStandardOutput = Join-Path $sandbox 'interrupted-out.json'
        RedirectStandardError = Join-Path $sandbox 'interrupted-error.txt'
    }
    $child = Start-Process @start
    $deadline = [DateTime]::UtcNow.AddSeconds(10)
    $runtimeRoot = Join-Path $app '.runtime'
    do {
        Start-Sleep -Milliseconds 20
        $pending = Get-ChildItem -LiteralPath $runtimeRoot -Directory -Filter '.pending-*' -ErrorAction SilentlyContinue
        $child.Refresh()
    } until ($pending -or $child.HasExited -or [DateTime]::UtcNow -ge $deadline)
    if ($child.HasExited -or -not $pending) {
        if (-not $child.HasExited) { Stop-Process -Id $child.Id -Force }
        throw 'Could not observe an in-progress clean runtime bootstrap.'
    }
    Stop-Process -Id $child.Id -Force
    $child.WaitForExit()
    if (Get-ChildItem -LiteralPath $runtimeRoot -Directory -Filter 'cpython-*') {
        throw 'Interrupted bootstrap exposed an unverified runtime.'
    }
    $first = Measure-Command { $firstResult = Invoke-Launcher @('doctor') 0 }
    $warm = Measure-Command { $warmResult = Invoke-Launcher @('doctor','--offline') 0 }
    $firstRuntime = ($firstResult | ConvertFrom-Json).interpreter
    if (($warmResult | ConvertFrom-Json).interpreter -ne $firstRuntime) {
        throw 'Warm launch selected a different runtime.'
    }
    $lockPath = Join-Path $app 'runtime.lock.json'
    $lock = Get-Content -LiteralPath $lockPath -Raw | ConvertFrom-Json
    $lock.windows_x64.sha256 = '0' * 64
    $lock | ConvertTo-Json | Set-Content -LiteralPath $lockPath
    $fallback = Invoke-Launcher @('doctor') 0
    if (($fallback | ConvertFrom-Json).interpreter -ne $firstRuntime -or
        (Get-Content -Raw -LiteralPath $logs) -notmatch 'replacement failed') {
        throw 'Rejected replacement did not preserve and report the verified fallback.'
    }
    Copy-Item -LiteralPath (Join-Path $source 'runtime.lock.json') -Destination $lockPath -Force
    $blocked = Invoke-Launcher @() 4
    $again = Invoke-Launcher @() 4
    if (($blocked | ConvertFrom-Json).run_id -ne ($again | ConvertFrom-Json).run_id) {
        throw 'Default blocked Ward 01 invocation did not reuse its saved live job.'
    }
    $fixture = Invoke-Launcher @('run','--fixture','--offline','--root',(Join-Path $sandbox 'isolated data')) 0
    $bundle = ($fixture | ConvertFrom-Json).bundle
    $verified = Invoke-Launcher @('verify','--bundle',$bundle,'--offline') 0
    if (($verified | ConvertFrom-Json).files.'catalogue.csv'.rows -ne 2) {
        throw 'Offline launcher fixture did not produce a verified two-row catalogue.'
    }
    $alt = Join-Path $sandbox 'installed interpreter branch'
    New-Item -ItemType Directory -Path $alt | Out-Null
    foreach ($name in @('Run-Geo.ps1','runtime.lock.json','src','config','tests')) {
        Copy-Item -LiteralPath (Join-Path $app $name) -Destination $alt -Recurse
    }
    $oldPath = $env:PATH
    try {
        $env:PATH = (Split-Path -Parent $firstRuntime) + [IO.Path]::PathSeparator + $env:PATH
        $launcher = Join-Path $alt 'Run-Geo.ps1'
        $installed = Invoke-Launcher @('doctor','--offline') 0 | ConvertFrom-Json
        if ($installed.bootstrap -ne 'INSTALLED' -or $installed.interpreter -ne $firstRuntime) {
            throw 'Launcher failed to reuse the compatible interpreter on PATH.'
        }
        $junction = Join-Path $sandbox 'junction fixture'
        New-Item -ItemType Junction -Path $junction -Target $alt | Out-Null
        $null = Invoke-Launcher @('doctor','--root',$junction,'--offline') 2
    } finally {
        $env:PATH = $oldPath
    }
    [pscustomobject]@{
        outcome = 'LAUNCHER_CHECKS_PASSED'
        shell = $PSVersionTable.PSVersion.ToString()
        first_launch_ms = [int]$first.TotalMilliseconds
        warm_launch_ms = [int]$warm.TotalMilliseconds
        isolated_path = $sandbox
    } | ConvertTo-Json -Compress
} finally {
    Pop-Location
}
