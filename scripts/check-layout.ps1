$ErrorActionPreference = "Stop"
$required = @(
  "backend\app\main.py",
  "ai-agent\estatepilot_ai\api.py",
  "customer-web\package.json",
  "crm-web\package.json",
  "README.md",
  ".env.example"
)
foreach ($path in $required) {
  if (-not (Test-Path $path)) { throw "Missing integrated project file: $path" }
}
Write-Host "EstatePilot monorepo layout check passed."
