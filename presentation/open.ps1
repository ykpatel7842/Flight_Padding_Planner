# Opens everything for the presentation. Run OPEN_PRESENTATION.cmd (double-click it), or:
#   powershell -ExecutionPolicy Bypass -File presentation\open.ps1
# 1. refreshes the copies in this folder from the originals (so they always match the logs)
# 2. starts the dashboard in its own window if it is not running, and opens it in the browser
# 3. opens the project in VS Code with the presentation files as tabs, in speaking order

$here = $PSScriptRoot
$root = Split-Path -Parent $here
Set-Location $root
$env:PYTHONPATH = "src"
$url = "http://localhost:8501"

# 1. refresh copies (originals stay in docs/, work/runs/ and the project root)
Copy-Item "docs\architecture.png" "$here\01_architecture.png" -Force
Copy-Item "decisions.md" "$here\04_decisions.md" -Force
# One file per run: the run log, then every step's output (raw input, load, analysis,
# recommendations, database, verify, reviewer report, dashboard screenshot, brief).
python scripts\build_presentation_runs.py

# 2. dashboard
function Test-Dashboard { try { (Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 3).StatusCode -eq 200 } catch { $false } }
if (-not (Test-Dashboard)) {
    Write-Host "Starting the dashboard in a new window (leave that window open)..."
    Start-Process powershell -WorkingDirectory $root -ArgumentList @(
        "-NoExit", "-Command",
        "`$env:PYTHONPATH='src'; streamlit run dashboard/app.py --server.address localhost --server.headless true")
    $up = $false
    for ($i = 0; $i -lt 60 -and -not $up; $i++) { Start-Sleep -Seconds 1; $up = Test-Dashboard }
    if (-not $up) { Write-Host "Dashboard did not answer after 60 s: check its window for errors." }
}
Start-Process $url

# The raw input, ready to open: File Explorer with the September BTS zip selected.
explorer.exe "/select,$root\data\raw\On_Time_Reporting_Carrier_On_Time_Performance_1987_present_2026_9.zip"

# 3. VS Code: project root (so the terminal can run fpp), tabs in speaking order.
# The last file opened is the active tab, so this list runs back to front.
$tabs = @(
    "presentation\00_SCRIPT.md",
    "presentation\04_decisions.md",
    "presentation\05_run_July-2026.md",
    "presentation\02_run_August-2026.md",
    "presentation\03_run_September-2026.md",
    "presentation\01_architecture.png"
)
code $root
Start-Sleep -Seconds 3
foreach ($t in $tabs) { code -r (Join-Path $root $t) }

Write-Host ""
Write-Host "READY. Dashboard: $url"
Write-Host "Live commands (open a NEW VS Code terminal with Ctrl+Shift+backtick):"
Write-Host "  python -m fpp verify --as-of 2026-09"
Write-Host "  python scripts/show_db.py 2026-09"
