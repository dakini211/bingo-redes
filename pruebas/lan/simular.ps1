$ErrorActionPreference = 'Stop'
$previousRun = $env:BINGO_RUN_DIR
Push-Location -LiteralPath $PSScriptRoot
try {
    $env:BINGO_RUN_DIR = 'partida-' + [guid]::NewGuid().ToString('N').Substring(0, 8)
    $project = 'bingo-' + $env:BINGO_RUN_DIR
    $out = New-Item -ItemType Directory -Path "../../build/lan/$env:BINGO_RUN_DIR" -Force
    $summary = Join-Path $out.FullName 'resumen.json'
    Write-Host "Evidencia en $($out.FullName)"
    docker build --quiet --tag bingo-redes-simulacion:local --file Dockerfile ../..
    if ($LASTEXITCODE) { throw 'Fallo al crear la imagen de Docker' }
    try {
        docker compose -p $project up --no-color --abort-on-container-failure
        if ($LASTEXITCODE -or !(Test-Path -LiteralPath $summary)) {
            throw 'La prueba no termino correctamente'
        }
        Get-Content -LiteralPath $summary -Encoding UTF8
    } finally {
        docker compose -p $project down --timeout 2
    }
} finally {
    $env:BINGO_RUN_DIR = $previousRun
    Pop-Location
}
