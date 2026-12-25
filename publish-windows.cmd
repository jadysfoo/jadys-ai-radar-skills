@echo off
setlocal
cd /d "%~dp0"
set "GH_HOST=github.com"
set "TARGET=jadysfoo/jadys-ai-radar-skills"
where gh >nul 2>&1 || (echo Install GitHub CLI from https://cli.github.com/ and restart the terminal. & goto fail)
where git >nul 2>&1 || (echo Install Git from https://git-scm.com/ and restart the terminal. & goto fail)
if exist .git (echo Please use a fresh extracted folder. No changes made. & goto fail)
if not exist .github\workflows\radar.yml goto fail
if not exist data\seed.json goto fail
gh auth status --hostname github.com >nul 2>&1
if errorlevel 1 (
  gh auth login --web --hostname github.com --git-protocol https --scopes workflow
  if errorlevel 1 goto fail
)
for /f "delims=" %%a in ('gh api user --jq .login') do set "LOGINNAME=%%a"
if /i not "%LOGINNAME%"=="jadysfoo" (echo Wrong account. Use gh auth switch --user jadysfoo. & goto fail)
echo This creates the PUBLIC GitHub repository %TARGET%. Existing repositories will not be changed.
choice /c YN /m "Create the public repository"
if errorlevel 2 exit /b 1
git init -b main || goto fail
git add -- .github .gitignore .gitattributes publish-windows.cmd data radar skills tests ui index.html MUSE.md README.md LICENSE.upstream || goto fail
git -c user.name=jadysfoo -c user.email=223589834+jadysfoo@users.noreply.github.com commit -m "Launch AI Radar with personal Muse subscriptions" || goto fail
gh repo create %TARGET% --public --description "Jadys AI Radar - Open-source projects and skills for Muse" || goto fail
git remote add origin "https://github.com/%TARGET%.git" || goto fail
git -c credential.helper= -c "credential.helper=!gh auth git-credential" push -u origin main || goto fail
start "" "https://github.com/%TARGET%/actions"
echo Pushed. Verify the scheduled workflow in GitHub Actions.
pause
exit /b 0
:fail
echo Publication was not confirmed. See details above.
pause
exit /b 1
