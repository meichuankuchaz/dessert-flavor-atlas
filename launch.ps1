$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Port = 28866
$Url = "http://127.0.0.1:$Port/"

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
try {
    $Host.UI.RawUI.WindowTitle = "Dessert Flavor Atlas ($Port)"
} catch {}

try {
    $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listener) {
        Write-Host "检测到甜品风味星球服务已在运行 ($Url)，正在打开浏览器..." -ForegroundColor Green
        Start-Process $Url
        exit 0
    }

    Write-Host "=================================================" -ForegroundColor Yellow
    Write-Host "  甜品风味星球 · 环球甜品风味可视分析系统" -ForegroundColor Yellow
    Write-Host "=================================================" -ForegroundColor Yellow
    Write-Host "正在启动本地服务 ($Url) ..." -ForegroundColor Cyan
    Write-Host "提示：请保持本窗口开启；关闭窗口即可停止服务。" -ForegroundColor DarkGray

    $openArgs = '/c ping -n 2 127.0.0.1 >nul && start "" ' + $Url
    Start-Process -WindowStyle Hidden -FilePath "cmd.exe" -ArgumentList $openArgs

    $ErrorActionPreference = "Continue"
    Set-Location $ProjectRoot
    python -m uvicorn backend.app:app --host 127.0.0.1 --port $Port
    if ($LASTEXITCODE -ne 0) {
        Write-Host "`n启动失败（退出码 $LASTEXITCODE），请查看上方报错信息。" -ForegroundColor Red
        Read-Host "按回车键退出"
        exit $LASTEXITCODE
    }
} catch {
    Write-Host "`n启动异常: $($_.Exception.Message)" -ForegroundColor Red
    Read-Host "按回车键退出"
    exit 1
}