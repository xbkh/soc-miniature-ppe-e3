@echo off
SETLOCAL
powershell.exe -ExecutionPolicy Bypass -NoProfile -File "%~dp0disable-ad-account.ps1"
