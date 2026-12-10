$ErrorActionPreference = 'Stop'
$logFile = Join-Path $PSScriptRoot "..\..\active-responses.log"

function Write-Log($msg) {
    $line = "$(Get-Date -Format o) $msg"
    Add-Content -Path $logFile -Value $line
}

try {
    $raw = [Console]::In.ReadToEnd()
    $json = $raw | ConvertFrom-Json
    $cmd = $json.command
    $alert = $json.parameters.alert
    $user = $alert.data.win.eventdata.subjectUserName
    $ruleId = $alert.rule.id

    if ([string]::IsNullOrWhiteSpace($user)) {
        Write-Log "IGNORE : subjectUserName absent de l'alerte (regle $ruleId)"
        exit 0
    }
    if ($user -eq 'krbtgt' -or $user -like '*$') {
        Write-Log "IGNORE : compte protege ou compte machine ($user), pas de desactivation"
        exit 0
    }

    if ($cmd -eq 'add') {
        Disable-ADAccount -Identity $user
        Write-Log "CONFINEMENT : compte $user desactive (regle $ruleId, DCSync)"
    } elseif ($cmd -eq 'delete') {
        Enable-ADAccount -Identity $user
        Write-Log "FIN DE CONFINEMENT : compte $user reactive (regle $ruleId)"
    }
} catch {
    Write-Log "ERREUR : $_"
}
