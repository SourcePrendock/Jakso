# ============================================================================
# JAKSO - Suite Completa de Reparación de Windows
# Ejecuta 6 pasos de reparación secuencial con progreso visual
# ============================================================================

$Host.UI.RawUI.WindowTitle = "Jakso - Reparación Completa de Windows"

# Colores
$defaultFG = "White"
$accentFG  = "Magenta"
$successFG = "Green"
$errorFG   = "Red"
$warnFG    = "Yellow"

# Tracking de resultados
$stepResults = @()

function Write-JaksoBanner {
    Write-Host ""
    Write-Host "  ╔══════════════════════════════════════════════════════════════╗" -ForegroundColor $accentFG
    Write-Host "  ║          JAKSO - Suite de Reparación de Windows             ║" -ForegroundColor $accentFG
    Write-Host "  ║          Reparación Integral del Sistema Operativo          ║" -ForegroundColor $accentFG
    Write-Host "  ╚══════════════════════════════════════════════════════════════╝" -ForegroundColor $accentFG
    Write-Host ""
    Write-Host "  Iniciado: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Gray
    Write-Host "  Equipo:   $env:COMPUTERNAME" -ForegroundColor Gray
    Write-Host ""
    Write-Host "  ────────────────────────────────────────────────────────────────" -ForegroundColor DarkGray
    Write-Host ""
}

function Write-StepHeader {
    param(
        [string]$StepNumber,
        [string]$TotalSteps,
        [int]$Percent,
        [string]$Title,
        [string]$Description
    )
    Write-Host ""
    Write-Host "  ► Paso $StepNumber/$TotalSteps ($Percent%) - $Title" -ForegroundColor $accentFG
    Write-Host "    $Description" -ForegroundColor Gray
    Write-Host "    ────────────────────────────────────────────────────" -ForegroundColor DarkGray
    Write-Progress -Activity "Jakso - Reparación de Windows" -Status "Paso $StepNumber de $TotalSteps : $Title" -PercentComplete $Percent
}

function Run-Step {
    param(
        [string]$StepNum,
        [string]$StepName,
        [scriptblock]$Command
    )
    $sw = [System.Diagnostics.Stopwatch]::StartNew()
    try {
        & $Command
        $exitCode = $LASTEXITCODE
        if ($null -eq $exitCode) { $exitCode = 0 }
    } catch {
        $exitCode = -1
        Write-Host "    [ERROR] $_" -ForegroundColor $errorFG
    }
    $sw.Stop()
    $duration = [math]::Round($sw.Elapsed.TotalSeconds, 1)

    $success = ($exitCode -eq 0)
    $icon = if ($success) { "✓" } else { "✗" }
    $color = if ($success) { $successFG } else { $errorFG }
    $statusText = if ($success) { "EXITOSO" } else { "ERROR (código: $exitCode)" }

    Write-Host ""
    Write-Host "    [$icon] Resultado: $statusText  |  Duración: ${duration}s" -ForegroundColor $color
    Write-Host ""

    $script:stepResults += [PSCustomObject]@{
        Step     = $StepNum
        Name     = $StepName
        Success  = $success
        ExitCode = $exitCode
        Duration = $duration
    }
}

# ============================================================================
# INICIO
# ============================================================================
Clear-Host
Write-JaksoBanner

# ------ PASO 1/6 ------
Write-StepHeader -StepNumber "1" -TotalSteps "6" -Percent 15 `
    -Title "Comprobación de salud de imagen" `
    -Description "DISM /Online /Cleanup-Image /CheckHealth"

Run-Step -StepNum "1" -StepName "DISM CheckHealth" -Command {
    DISM /Online /Cleanup-Image /CheckHealth
}

# ------ PASO 2/6 ------
Write-StepHeader -StepNumber "2" -TotalSteps "6" -Percent 30 `
    -Title "Escaneo profundo de imagen" `
    -Description "DISM /Online /Cleanup-Image /ScanHealth"

Run-Step -StepNum "2" -StepName "DISM ScanHealth" -Command {
    DISM /Online /Cleanup-Image /ScanHealth
}

# ------ PASO 3/6 ------
Write-StepHeader -StepNumber "3" -TotalSteps "6" -Percent 55 `
    -Title "Reparación de imagen base" `
    -Description "DISM /Online /Cleanup-Image /RestoreHealth"

Run-Step -StepNum "3" -StepName "DISM RestoreHealth" -Command {
    DISM /Online /Cleanup-Image /RestoreHealth
}

# ------ PASO 4/6 ------
Write-StepHeader -StepNumber "4" -TotalSteps "6" -Percent 75 `
    -Title "Reparación de archivos protegidos" `
    -Description "sfc /scannow"

Run-Step -StepNum "4" -StepName "SFC Scannow" -Command {
    sfc /scannow
}

# ------ PASO 5/6 ------
Write-StepHeader -StepNumber "5" -TotalSteps "6" -Percent 90 `
    -Title "Restablecimiento de pila de red y DNS" `
    -Description "netsh winsock reset / netsh int ip reset / ipconfig /flushdns"

Run-Step -StepNum "5" -StepName "Reset de Red y DNS" -Command {
    Write-Host "    → netsh winsock reset" -ForegroundColor Gray
    netsh winsock reset
    Write-Host "    → netsh int ip reset" -ForegroundColor Gray
    netsh int ip reset
    Write-Host "    → ipconfig /flushdns" -ForegroundColor Gray
    ipconfig /flushdns
}

# ------ PASO 6/6 ------
Write-StepHeader -StepNumber "6" -TotalSteps "6" -Percent 100 `
    -Title "Verificación de disco (solo lectura)" `
    -Description "chkdsk C: /scan"

Run-Step -StepNum "6" -StepName "CHKDSK Scan" -Command {
    chkdsk C: /scan
}

Write-Progress -Activity "Jakso - Reparación de Windows" -Completed

# ============================================================================
# RESUMEN FINAL
# ============================================================================
Write-Host ""
Write-Host "  ╔══════════════════════════════════════════════════════════════╗" -ForegroundColor $accentFG
Write-Host "  ║               RESUMEN DE REPARACIÓN JAKSO                  ║" -ForegroundColor $accentFG
Write-Host "  ╚══════════════════════════════════════════════════════════════╝" -ForegroundColor $accentFG
Write-Host ""
Write-Host "  Finalizado: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Gray
Write-Host ""

$allSuccess = $true
foreach ($r in $stepResults) {
    $icon = if ($r.Success) { "✓" } else { "✗" }
    $color = if ($r.Success) { $successFG } else { $errorFG }
    $status = if ($r.Success) { "OK" } else { "ERROR (código: $($r.ExitCode))" }
    if (-not $r.Success) { $allSuccess = $false }
    Write-Host "    [$icon] Paso $($r.Step): $($r.Name) - $status ($($r.Duration)s)" -ForegroundColor $color
}

Write-Host ""
Write-Host "  ────────────────────────────────────────────────────────────────" -ForegroundColor DarkGray

$needsRestart = $false
foreach ($r in $stepResults) {
    if ($r.Name -eq "Reset de Red y DNS" -and $r.Success) { $needsRestart = $true }
    if ($r.Name -eq "DISM RestoreHealth" -and $r.Success) { $needsRestart = $true }
    if ($r.Name -eq "SFC Scannow" -and $r.Success) { $needsRestart = $true }
}

if ($needsRestart) {
    Write-Host ""
    Write-Host "  ⚠  RECOMENDACIÓN: Se recomienda REINICIAR el equipo para aplicar" -ForegroundColor $warnFG
    Write-Host "     completamente los cambios realizados por las reparaciones." -ForegroundColor $warnFG
}

if ($allSuccess) {
    Write-Host ""
    Write-Host "  ✅ Todos los pasos de reparación finalizaron exitosamente." -ForegroundColor $successFG
} else {
    Write-Host ""
    Write-Host "  ⚠  Algunos pasos finalizaron con errores. Revisa el detalle arriba." -ForegroundColor $warnFG
}

Write-Host ""
Write-Host "  Esta ventana permanecerá abierta. Puedes cerrarla manualmente." -ForegroundColor Gray
Write-Host ""
