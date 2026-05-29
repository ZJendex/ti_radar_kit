@echo off
setlocal

cd /d "%~dp0"

if /I "%~1"=="heatmap" goto heatmap
if /I "%~1"=="collect" goto collect

echo.
echo TI Radar Kit
echo 1. Streaming with realtime heatmap visualization
echo 2. Data collection only
echo.
set /p RADAR_MODE="Select option [1/2]: "

if "%RADAR_MODE%"=="1" goto heatmap
if "%RADAR_MODE%"=="2" goto collect

echo Invalid option.
exit /b 1

:heatmap
python "python\heatmap_viewer.py"
exit /b %ERRORLEVEL%

:collect
python "python\collect_data.py"
exit /b %ERRORLEVEL%
