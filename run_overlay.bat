@echo off
REM Duel Links Memento Overlay — jalankan overlay
REM Taruh file ini di folder yang sama dengan main.py
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
    echo Python tidak ditemukan. Install Python 3.10+ dari python.org,
    echo lalu jalankan: pip install -r requirements.txt
    pause
    exit /b 1
)
python -c "import PySide6" 2>nul
if errorlevel 1 (
    echo PySide6 belum terinstall. Menginstall...
    python -m pip install -r requirements.txt
    if errorlevel 1 (
        echo Gagal install PySide6. Cek koneksi internet lalu coba lagi.
        pause
        exit /b 1
    )
)
start "" pythonw main.py
