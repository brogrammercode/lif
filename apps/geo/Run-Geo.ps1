$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$geoArguments = $args
$commandWords = @()
for ($index = 0; $index -lt $geoArguments.Count -and $commandWords.Count -lt 2; $index++) {
    $argument = $geoArguments[$index]
    if ($argument -in @('--root', '--workspace', '--config', '--format')) {
        $index++
    } elseif ($argument -notlike '--*') {
        $commandWords += $argument
    }
}
$requireLocalRuntime = ($geoArguments -contains '--offline') -or
    ($commandWords.Count -ge 1 -and $commandWords[0] -eq 'plan') -or
    ($commandWords.Count -ge 2 -and $commandWords[0] -eq 'search' -and $commandWords[1] -eq 'plan')
$lock = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'runtime.lock.json') | ConvertFrom-Json
$localBase = Join-Path $PSScriptRoot '.runtime'
$runtime = Join-Path $localBase "cpython-$($lock.version)-$($lock.windows_x64.sha256.Substring(0, 12))"
$python = Join-Path $runtime 'python.exe'

function Get-GeoPythonVersion([string]$Executable) {
    if (-not (Test-Path -LiteralPath $Executable -PathType Leaf)) { return }
    try {
        $output = & $Executable -I -c 'import platform, ssl, msvcrt; print(platform.python_version())' 2>$null
        if ($LASTEXITCODE -eq 0 -and $output -eq $lock.version) { return $output }
    } catch { return }
}

try {
    $fallback = Get-ChildItem -LiteralPath $localBase -Directory -Filter 'cpython-*' -ErrorAction SilentlyContinue |
        Sort-Object Name -Descending | Where-Object { -not ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) } |
        Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName '.verified-runtime.json') -PathType Leaf } |
        ForEach-Object { Join-Path $_.FullName 'python.exe' } |
        Where-Object { (Get-GeoPythonVersion $_) -and $_ -ne $python } | Select-Object -First 1
    if ((Test-Path -LiteralPath $python) -and (Get-GeoPythonVersion $python) -ne $lock.version) {
        if ($fallback) {
            [Console]::Error.WriteLine('Pinned runtime failed its probe. Reusing the previous working workspace runtime.')
            $python = $fallback
        } else {
            throw 'Pinned workspace runtime failed its Python/SSL probe.'
        }
    }
    if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
        $installed = Get-Command python.exe -All -ErrorAction SilentlyContinue |
            Where-Object { $_.Source -notlike '*\Microsoft\WindowsApps\*' }
        foreach ($candidate in $installed) {
            if (Get-GeoPythonVersion $candidate.Source) {
                $python = $candidate.Source
                break
            }
        }
    }
    if (-not (Test-Path -LiteralPath $python -PathType Leaf) -and $fallback -and $requireLocalRuntime) {
        [Console]::Error.WriteLine('Reusing the previous verified workspace runtime offline.')
        $python = $fallback
    }
    if (-not (Test-Path -LiteralPath $python -PathType Leaf)) {
        if ($requireLocalRuntime) {
            throw "Pinned Python $($lock.version) is unavailable offline. Run the launcher once with network access to prepare the local runtime."
        }
        if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
            throw "The workspace bootstrap supports Windows x64. Use the pinned Python $($lock.version) for an installed interpreter."
        }
        $stage = Join-Path $localBase ('.pending-' + [guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Force -Path $stage | Out-Null
        try {
            $archive = Join-Path $stage 'python.zip'
            [Console]::Error.WriteLine("Preparing workspace Python $($lock.version)")
            Invoke-WebRequest -UseBasicParsing -Uri $lock.windows_x64.url -OutFile $archive -TimeoutSec 45
            $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $archive).Hash
            if ($hash -ne $lock.windows_x64.sha256) {
                throw 'Workspace Python archive failed SHA-256 verification.'
            }
            $candidateDirectory = Join-Path $stage 'runtime'
            Expand-Archive -LiteralPath $archive -DestinationPath $candidateDirectory
            $candidatePython = Join-Path $candidateDirectory 'python.exe'
            if ((Get-GeoPythonVersion $candidatePython) -ne $lock.version) {
                throw 'Workspace Python failed the runtime check.'
            }
            @{ version = $lock.version; archive_sha256 = $hash.ToLowerInvariant() } |
                ConvertTo-Json | Set-Content -LiteralPath (Join-Path $candidateDirectory '.verified-runtime.json')
            try {
                [IO.Directory]::Move($candidateDirectory, $runtime)
            } catch [IO.IOException] {
                if ((Get-GeoPythonVersion $python) -ne $lock.version) { throw }
            }
        } catch {
            if (-not $fallback) { throw }
            [Console]::Error.WriteLine("Runtime replacement failed. Reusing the previous workspace runtime. $($_.Exception.Message)")
            $python = $fallback
        } finally {
            $stagePath = [IO.Path]::GetFullPath($stage)
            $parent = [IO.Path]::GetFullPath($localBase)
            if ([IO.Path]::GetDirectoryName($stagePath) -eq $parent -and
                -not ((Get-Item -LiteralPath $stagePath).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                Remove-Item -LiteralPath $stagePath -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
    }
    # Windows PowerShell can surface redirected native stderr as ErrorRecords.
    # Preserve the Python exit code when normal progress is captured by an operator.
    $ErrorActionPreference = 'Continue'
    try {
        & $python -I (Join-Path $PSScriptRoot 'src/onegeo/__main__.py') @geoArguments
        $geoExit = $LASTEXITCODE
    } finally {
        $ErrorActionPreference = 'Stop'
    }
    exit $geoExit
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 5
}
