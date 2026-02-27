## How to run: 
cd C:\Codezone\DevPilot

# D'abord, active le venv
.\venv\Scripts\Activate.ps1

# Tue les anciens processus sur le port 8001 avant de relancer (évite les conflits)
Get-Process -Name "python3.13","python" -ErrorAction SilentlyContinue | Stop-Process -Force

# PUIS lance le serveur
python -m uvicorn main:app --reload --port 8001

## Endpoints utiles

# Vérifier l'état du serveur
Invoke-RestMethod -Uri "http://localhost:8001/health" -Method Get

# Voir ce qui est en cours / bloqué (affiche elapsed_seconds + pipeline_step)
Invoke-RestMethod -Uri "http://localhost:8001/queue" -Method Get

# Déclencher un work item
Invoke-RestMethod -Uri "http://localhost:8001/trigger/7993" -Method Post

# Forcer le re-déclenchement si bloqué (reset + re-queue en un coup)
Invoke-RestMethod -Uri "http://localhost:8001/trigger/7993?force=1" -Method Post

# Reset manuel si vraiment coincé
Invoke-RestMethod -Uri "http://localhost:8001/admin/reset" -Method Post


## If it's truly stuck and you want to restart it now:
# Reset the stuck state
Invoke-RestMethod -Uri "http://localhost:8000/admin/reset" -Method Post

# Then re-trigger
Invoke-RestMethod -Uri "http://localhost:8000/trigger/7993" -Method Post