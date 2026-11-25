# AI-assisted (Claude), 2026-11-25, see ai_log.md (revised after the Stage 3 audit)
# Laptop fallback for the live forecasts (Stage 3). Runs the same command as the
# GitHub Actions job and logs to a separate local folder on D:.
#
# Connor sets this up himself (it is a standing Windows scheduled task):
#   $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
#   Register-ScheduledTask -TaskName "SquallNet-Live fallback" -Settings $settings `
#     -Trigger (New-ScheduledTaskTrigger -Once -At "00:25" -RepetitionInterval (New-TimeSpan -Minutes 15)) `
#     -Action (New-ScheduledTaskAction -Execute "powershell.exe" `
#        -Argument "-NoProfile -ExecutionPolicy Bypass -File `"D:\Connor's_Drive\squallnet-live\live\laptop_fallback.ps1`"")
# Remove it with: Unregister-ScheduledTask -TaskName "SquallNet-Live fallback"
#
# Merge rule (fixed in advance, applied by `squallnet.cli uptime --log-dir A B`):
# for each (issue, station) the EARLIEST written row from either source wins.
# Commit live\log_laptop\ to the live-data branch weekly so it is timestamped too.

$root = "D:\Connor's_Drive\squallnet-live"
$logDir = "$root\live\log_laptop"
New-Item -ItemType Directory -Force $logDir | Out-Null
$env:TEMP = "D:\claude\scratch"; $env:TMP = "D:\claude\scratch"
$env:PYTHONPATH = "$root\src"
Set-Location $root
# cmd /c does the redirection, so Python's log lines on stderr are not turned
# into PowerShell errors (Windows PowerShell 5.1 does that with *>>).
$py = "D:\claude\venvs\squallnet\Scripts\python.exe"
cmd /c "`"$py`" -m squallnet.cli live-run --model-dir `"$root\models\frozen`" --log-dir `"$logDir`" >> `"$logDir\fallback.txt`" 2>&1"
if ($LASTEXITCODE -ne 0) {
    Add-Content "$logDir\fallback.txt" "$(Get-Date -Format o) live-run exited with code $LASTEXITCODE"
}
