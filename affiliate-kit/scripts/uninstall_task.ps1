# Chi go dung task do install_task.ps1 tao.
$name = 'AffiliateKit-RunDaily'
if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
  Unregister-ScheduledTask -TaskName $name -Confirm:$false
  Write-Host "Da go task $name."
} else {
  Write-Host "Khong co task $name."
}
