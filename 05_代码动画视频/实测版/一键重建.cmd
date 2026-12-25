@echo off
setlocal
set "EXE=%USERPROFILE%\AppData\Local\ai-motion-creation\venv\Scripts\python.exe"
if not exist "%EXE%" set "EXE=%USERPROFILE%\AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\ai-motion-creation\venv\Scripts\python.exe"
if defined AIF02_PYTHON set "EXE=%AIF02_PYTHON"
if not exist "%EXE%" (echo Motion environment missing. & pause & exit /b 1)
if exist "%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\@napi-rs\canvas" set "NODE_PATH=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules"
if exist "%USERPROFILE%\AppData\Local\ffmpeg\ffmpeg-master-latest-win64-gpl\bin\ffmpeg.exe" set "PATH=%USERPROFILE%\AppData\Local\ffmpeg\ffmpeg-master-latest-win64-gpl\bin;%PATH%"
pushd "%~dp0"
if "%~1"=="" goto preflight
"%EXE%" -X utf8 -B bind.py "%~f1"
if errorlevel 1 goto failed
:preflight
"%EXE%" -X utf8 -B cut.py --mode qc
if errorlevel 1 goto failed
"%EXE%" -X utf8 -B cut.py
if errorlevel 1 goto failed
echo Render and verification completed.
popd
pause
exit /b 0
:failed
echo Render not approved. Review the input and diagnostics.
popd
pause
exit /b 1
