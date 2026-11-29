# Compila YT Descargador para Windows:
#   dist\YT Descargador\YT Descargador.exe     (carpeta lista para usar)
#   release\YT-Descargador-portable.zip         (versión portable)
#   release\YT-Descargador-setup.exe            (instalador, si Inno Setup está instalado)
#
# Uso:  powershell -ExecutionPolicy Bypass -File build.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$py = ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    python -m venv .venv
}
& $py -m pip install -q --upgrade pip
& $py -m pip install -q -r requirements.txt pyinstaller pystray pillow
& $py -m pip install -q -U "yt-dlp[default,deno]"   # siempre la versión más reciente de yt-dlp

$version = (Select-String -Path app.py -Pattern '^VERSION = "(.+?)"').Matches[0].Groups[1].Value
Write-Host "==> Compilando YT Descargador $version"

# Binarios externos que se empaquetan dentro de la app
New-Item -ItemType Directory -Force build\bin | Out-Null
$ffmpeg = (& $py -c "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())").Trim()
Copy-Item $ffmpeg build\bin\ffmpeg.exe -Force
Copy-Item .venv\Scripts\deno.exe build\bin\deno.exe -Force

& $py icon.py assets\icon.ico

& $py -m PyInstaller --noconfirm --clean --windowed `
    --name "YT Descargador" `
    --icon assets\icon.ico `
    --add-data "templates;templates" `
    --add-binary "build\bin\ffmpeg.exe;bin" `
    --add-binary "build\bin\deno.exe;bin" `
    --collect-submodules yt_dlp `
    --collect-all yt_dlp_ejs `
    --hidden-import pystray._win32 `
    --exclude-module imageio_ffmpeg `
    app.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falló" }

New-Item -ItemType Directory -Force release | Out-Null
$zip = "release\YT-Descargador-portable.zip"
Remove-Item $zip -ErrorAction SilentlyContinue
Compress-Archive -Path "dist\YT Descargador" -DestinationPath $zip -CompressionLevel Optimal
Write-Host "==> Portable: $zip"

$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe", "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if ($iscc) {
    & $iscc /Q "/DMyAppVersion=$version" installer.iss
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup falló" }
    Write-Host "==> Instalador: release\YT-Descargador-setup.exe"
} else {
    Write-Host "(Inno Setup no está instalado: se omite el instalador)"
}
