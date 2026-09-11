$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

python -m pip install -r requirements-build.txt
python -m unittest -q test_popcorn.py
python release_smoke.py
python -m PyInstaller --noconfirm --clean --onefile --windowed `
    --name PopcornBattleRoyale `
    --collect-all pygame `
    popcorn.py

Write-Host "Build created at dist\PopcornBattleRoyale.exe"
