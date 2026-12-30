# Đăng ký lịch Bé Vui English trên máy Windows. Giờ máy nên để giờ Việt Nam.
# Không đăng YouTube. Mail chỉ gửi khi .env có MAIL_APP_PASSWORD.

$root = Split-Path -Parent $PSScriptRoot
$pythonw = Join-Path $root ".venv\Scripts\pythonw.exe"
if (-not (Test-Path $pythonw)) { $pythonw = "pythonw.exe" }

schtasks /Create /F /TN "BeVuiDaily" /SC DAILY /ST 07:00 /TR "`"$pythonw`" `"$root\bevui\chay_an.py`" --now"
schtasks /Create /F /TN "BeVuiMeasure" /SC DAILY /ST 22:00 /TR "`"$pythonw`" `"$root\bevui\chay_kenh.py`""
schtasks /Create /F /TN "BeVuiWeekly" /SC WEEKLY /D SUN /ST 19:00 /TR "`"$pythonw`" `"$root\bevui\chay_tuan.py`""

Write-Output "Đã đăng ký BeVuiDaily 07:00 dựng bài, BeVuiMeasure 22:00, BeVuiWeekly Chủ nhật 19:00. Máy này không đăng YouTube. Cloud đăng ngay khi kiểm định đạt."
