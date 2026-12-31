# Tao task chay run-daily theo cac moc trong settings.toml. Khong can quyen admin.
# Vi du: powershell -ExecutionPolicy Bypass -File scripts\install_task.ps1
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Join-Path $root '.venv\Scripts\python.exe'
$runner = Join-Path $root 'scripts\run_daily.cmd'
$name = 'AffiliateKit-RunDaily'
if (-not (Test-Path $python)) { throw "Khong tim thay $python" }
if ((Get-TimeZone).BaseUtcOffset.TotalHours -ne 7) { throw 'Hay dat mui gio Windows la UTC+7 truoc khi cai.' }
$config = Join-Path $root 'settings.local.toml'
if (-not (Test-Path $config)) { $config = Join-Path $root 'settings.toml' }
$code = "import sys,tomllib;print(' '.join(sorted({i['time'] for i in tomllib.load(open(sys.argv[1],'rb'))['schedule']})))"
$times = (& $python -c $code $config) -split ' '
if ($LASTEXITCODE -ne 0 -or -not $times) { throw 'Khong doc duoc lich.' }
$triggers = @($times | ForEach-Object { New-ScheduledTaskTrigger -Daily -At $_ })
$action = New-ScheduledTaskAction -Execute $runner -WorkingDirectory $root
# StartWhenAvailable chi goi lai mot lan; run-daily chi xu ly ngay hom nay.
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 2)
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName $name -Action $action -Trigger $triggers -Settings $settings -Principal $principal -Force | Out-Null
Write-Host "Da tao task $name voi $($times.Count) moc gio."
