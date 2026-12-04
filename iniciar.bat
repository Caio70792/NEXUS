@echo off
cd /d "%~dp0"

if not exist ".env" (
  copy ".env.example" ".env" >nul
)

findstr /R /C:"^DISCORD_TOKEN=$" ".env" >nul
if not errorlevel 1 (
  echo Configure o token do Discord no arquivo .env.
  notepad ".env"
  pause
  exit /b
)

findstr /R /C:"^AI_API_KEY=$" ".env" >nul
if not errorlevel 1 (
  echo Configure a chave do Groq no arquivo .env.
  notepad ".env"
  pause
  exit /b
)

python main.py
pause
