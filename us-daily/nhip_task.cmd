@echo off
cd /d "c:\Users\henry.hieu\Desktop\phim-ngan-ai"
for /f "usebackq delims=" %%i in (`"C:\Users\henry.hieu\AppData\Local\gh-cli\bin\gh.exe" auth token`) do set "GH_TOKEN=%%i"
set PYTHONUTF8=1
"C:\Users\henry.hieu\AppData\Local\Python\pythoncore-3.14-64\python.exe" -u "us-daily\nhip.py" ghi >> "output\us-daily\nhip-task.log" 2>&1
