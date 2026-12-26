@echo off
rem Keep this launcher ASCII for cmd.exe on every Windows locale.
rem   convert.bat "D:\photos" -o "D:\out" --keep --json
rem   convert.bat --help
rem   convert.bat                     (no arguments = open the GUI)
setlocal DisableDelayedExpansion
set "EXE=%~dp0WebPForge.exe"
if not exist "%EXE%" (
    echo [ERROR] WebPForge.exe must be next to convert.bat. 1>&2
    exit /b 1
)
set "FIRST=%~1"
if "%FIRST%"=="" goto gui
if "%FIRST:~0,1%"=="-" goto options
"%EXE%" --cli -i %*
exit /b %errorlevel%

:options
"%EXE%" %*
exit /b %errorlevel%

:gui
"%EXE%"
exit /b %errorlevel%
