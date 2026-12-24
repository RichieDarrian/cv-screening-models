@echo off
setlocal
cd /d "%~dp0"
git rev-parse --is-inside-work-tree >nul 2>&1 || (echo This folder is not the repo root. Extract the zip into the repo root. & exit /b 1)
for /f %%b in ('git rev-parse --abbrev-ref HEAD') do set CUR=%%b
if not "%CUR%"=="main" (
  echo You are on branch %CUR%, not main. Extract this zip only while on the latest main:
  echo   1. git restore .
  echo   2. git switch main
  echo   3. git pull
  echo   4. extract commit26.zip again into this folder and run commit26.bat
  exit /b 1
)
git fetch origin || goto :fail
for /f %%h in ('git rev-parse HEAD') do set LOCAL=%%h
for /f %%h in ('git rev-parse origin/main') do set REMOTE=%%h
if not "%LOCAL%"=="%REMOTE%" (
  echo Your main is not the latest main on GitHub. Run: git restore .   then   git pull
  echo then extract commit26.zip again into this folder and run commit26.bat
  exit /b 1
)
set BRANCH=docs/project-management

git switch -c %BRANCH% || goto :fail
git add docs/project-management.md || goto :fail
git commit -m "Add the Gantt chart and the risk register from the report" || goto :fail
git push -u origin %BRANCH% || goto :fail

echo.
where gh >nul 2>&1
if errorlevel 1 goto :manual
gh auth status >nul 2>&1
if errorlevel 1 goto :manual
set /p REVIEWER=GitHub username of the reviewer (leave empty to skip):
set RFLAG=
if not "%REVIEWER%"=="" set RFLAG=--reviewer %REVIEWER%
gh pr create --base main --head %BRANCH% --title "Add the Gantt chart and the risk register" --body "Adds docs/project-management.md with the task list and owners of Tabel 3.13, the risk scales, the 15 risks with mitigation and owners, and the risk matrix. How to check: compare with subbab 3.5 of the report." %RFLAG% || goto :manual
echo Pull request created. After a teammate approves and merges:  git switch main  then  git pull
goto :end

:manual
echo GitHub CLI is not installed or not logged in, so the pull request was not opened automatically.
echo Open the repo on GitHub, click "Compare ^& pull request", pick a teammate as reviewer.
echo After the merge:  git switch main  then  git pull

:end
(goto) 2>nul & del "%~f0"
exit /b 0

:fail
echo.
echo Something went wrong. Nothing was pushed. Read the message above.
exit /b 1
