import os, sys, time, winrm
from datetime import datetime, timezone

def run(ip, cmd):
    s = winrm.Session(f'http://{ip}:5985/wsman', auth=(os.environ['LAB_USER'], os.environ['LAB_PASSWORD']), transport='ntlm')
    r = s.run_ps("$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; " + cmd)
    if r.status_code:
        raise RuntimeError(r.std_err.decode(errors='replace')[:600])
    return r.std_out.decode(errors='replace').strip()

SHOW = "$u=(Get-Date).ToUniversalTime(); 'utc=' + $u.ToString('s') + ' tz=' + (Get-TimeZone).Id + ' source=' + ((w32tm /query /source) -join ' ')"
for ip in ['192.168.56.30', '192.168.56.31']:
    if sys.argv[1] == 'fix':
        run(ip, "Set-TimeZone -Id 'UTC'; New-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\TimeZoneInformation' -Name RealTimeIsUniversal -Value 1 -PropertyType DWord -Force | Out-Null")
        now = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        try:
            run(ip, f"Set-Date -Date ([DateTimeOffset]::Parse('{now}').UtcDateTime) | Out-Null")
        except winrm.exceptions.WinRMTransportError:
            time.sleep(10)  # the clock jump drops the session
    if sys.argv[1] == 'reboot':
        run(ip, 'shutdown.exe /r /f /t 5')
    else:
        print(ip, run(ip, SHOW), '| hote', datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S'))
