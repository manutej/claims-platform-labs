@echo off
rem Windows entry point: defers to Git Bash. Usage: lab <command>
set "GITBASH=%ProgramFiles%\Git\bin\bash.exe"
if not exist "%GITBASH%" set "GITBASH=%ProgramFiles(x86)%\Git\bin\bash.exe"
if not exist "%GITBASH%" (
  echo lab: Git Bash not found. Install Git for Windows: https://git-scm.com/download/win
  exit /b 1
)
"%GITBASH%" "%~dp0lab" %*
exit /b %ERRORLEVEL%
