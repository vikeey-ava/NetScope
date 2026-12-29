$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
& .\.venv\Scripts\python.exe -m PyInstaller --noconfirm --onedir --console --hide-console hide-early --name NetScope --paths src --specpath work --workpath work/build --distpath dist --icon ../src/netscope/netscope.ico --add-data "../src/netscope/netscope.ico;netscope" --log-level WARN main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }
