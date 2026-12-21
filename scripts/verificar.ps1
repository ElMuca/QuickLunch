param(
    [string]$Python = 'python'
)

$ErrorActionPreference = 'Stop'
$nombreAnterior = $env:QUICKLUNCH_DB_NAME
$codificacionAnterior = $env:PYTHONIOENCODING
$registroActivo = $false
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    # Cada ejecución parte de una base nueva; no elimina ni reutiliza ninguna.
    $identificador = [Guid]::NewGuid().ToString('N').Substring(0, 8)
    $env:QUICKLUNCH_DB_NAME = 'quicklunch_verificacion_' + $identificador
    $env:PYTHONIOENCODING = 'utf-8'
    New-Item -ItemType Directory -Force 'docs/evidencias' | Out-Null
    Start-Transcript -Path "docs/evidencias/verificacion_$identificador.txt" | Out-Null
    $registroActivo = $true

    # En PowerShell 5.1 stderr nativo se representa como ErrorRecord.
    # Se conserva en el registro y se evalúa el código del proceso después.
    $ErrorActionPreference = 'Continue'
    & $Python scripts/preparar_verificacion.py 2>&1 |
        ForEach-Object { Write-Host "$_" }
    $codigo = $LASTEXITCODE
    $ErrorActionPreference = 'Stop'
    if ($codigo -ne 0) { throw 'No se pudo preparar la base nueva.' }

    $comandos = @(
        @('check'),
        @('makemigrations', '--check', '--dry-run'),
        @('migrate', '--noinput'),
        @('menu_demo'),
        @('test', 'pedidos', '--noinput'),
        @('shell', '-c', "exec(open('scripts/registrar_evidencias.py', encoding='utf-8-sig').read())")
    )
    foreach ($argumentos in $comandos) {
        Write-Output ('python manage.py ' + ($argumentos -join ' '))
        $ErrorActionPreference = 'Continue'
        & $Python manage.py @argumentos 2>&1 |
            ForEach-Object { Write-Host "$_" }
        $codigo = $LASTEXITCODE
        $ErrorActionPreference = 'Stop'
        if ($codigo -ne 0) {
            throw ('Falló el comando: ' + ($argumentos -join ' '))
        }
        Write-Output 'Código de salida: 0'
    }
    Write-Output "Verificación completa. Base conservada: $env:QUICKLUNCH_DB_NAME"
}
finally {
    if ($registroActivo) { Stop-Transcript | Out-Null }
    $env:QUICKLUNCH_DB_NAME = $nombreAnterior
    $env:PYTHONIOENCODING = $codificacionAnterior
    Pop-Location
}
