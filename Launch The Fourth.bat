@echo off
title THE FOURTH — Ritual Game
echo.
echo THE FOURTH
echo A graphical ritual experience for PC.
echo.
echo Checking for pygame...
python -c "import pygame; print('pygame OK')" >nul 2>&1
if errorlevel 1 (
    echo Installing pygame...
    pip install pygame --quiet
)
echo.
echo Starting the ritual...
python play_the_fourth.py
pause