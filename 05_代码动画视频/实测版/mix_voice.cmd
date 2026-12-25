@echo off
setlocal
if exist "%USERPROFILE%\AppData\Local\ffmpeg\ffmpeg-master-latest-win64-gpl\bin\ffmpeg.exe" set "PATH=%USERPROFILE%\AppData\Local\ffmpeg\ffmpeg-master-latest-win64-gpl\bin;%PATH%"
set "EXE=%USERPROFILE%\AppData\Local\ai-motion-creation\venv\Scripts\python.exe"
if not exist "%EXE%" set "EXE=%USERPROFILE%\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\ai-motion-creation\venv\Scripts\python.exe"
if defined AIF02_PYTHON set "EXE=%AIF02_PYTHON"
if not exist "%EXE%" (echo Python environment missing. & pause & exit /b 1)
if "%~1"=="" (echo Drag a narration file onto mix_voice.cmd & pause & exit /b 1)
"%EXE%" -X utf8 "%~dp0mix_voice.py" "%~f1" --folder "%~dp0."
if errorlevel 1 pause
