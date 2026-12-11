@echo off
echo ========================================================
echo  Classroom Aircon & Energy Usage Monitor Log
echo  Utility Staff Portal (Sir Mike Monzon)
echo ========================================================
echo Starting Django Web Server at http://127.0.0.1:8000 ...
echo.
cd aircon
..\venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
pause
