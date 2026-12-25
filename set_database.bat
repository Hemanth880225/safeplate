@echo off
rem Copy the Neon connection string first, then double-click this file.
cd /d "%~dp0"
python scripts\set_database.py
pause
