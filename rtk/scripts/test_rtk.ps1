# Test script for RTK (Rust Token Killer)
Write-Host "=== Testing RTK Installation ===" -ForegroundColor Cyan
rtk --version

Write-Host "`n=== Testing RTK Metrics (rtk gain) ===" -ForegroundColor Cyan
rtk gain

Write-Host "`n=== Testing RTK Cargo Check in gestao-loteamentos ===" -ForegroundColor Cyan
Push-Location "C:\Projetos\gestao-loteamentos"
try {
    rtk cargo check
} finally {
    Pop-Location
}

Write-Host "`n=== Updated Savings Dashboard ===" -ForegroundColor Green
rtk gain
