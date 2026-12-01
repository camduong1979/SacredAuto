$ErrorActionPreference = "Stop"
$bakDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$rootDir = Resolve-Path (Join-Path $bakDir "..\..")

Copy-Item (Join-Path $bakDir "HotKeySetClass.py") (Join-Path $rootDir "HotKeySetClass.py") -Force
Copy-Item (Join-Path $bakDir "sacred_config.json") (Join-Path $rootDir "sacred_config.json") -Force
Copy-Item (Join-Path $bakDir "sacred_simple.py") (Join-Path $rootDir "sacred_simple.py") -Force

Write-Host "[RESTORE] Da khoi phuc HotKeySetClass.py, sacred_config.json, sacred_simple.py ve trang thai ban dau!"
