# Puts a "ChatGPT Codex Usage" shortcut on the desktop (and, with -Startup, into autostart).
#   powershell -ExecutionPolicy Bypass -File scripts\install.ps1 [-Startup] [-Lang ru]
param([switch]$Startup, [string]$Lang = "")

$root = Split-Path -Parent $PSScriptRoot
$pythonw = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $pythonw) { Write-Error "pythonw.exe not found in PATH. Install Python 3.10+ from python.org."; exit 1 }
if (-not (Get-Command codex -ErrorAction SilentlyContinue)) {
    Write-Warning "Codex CLI not found in PATH. Install it: npm i -g @openai/codex, then run 'codex' once to sign in."
}

$arguments = "`"$root\Codex Usage.pyw`""
if ($Lang) { $arguments += " --lang $Lang" }
$shell = New-Object -ComObject WScript.Shell
$targets = @([Environment]::GetFolderPath("Desktop"))
if ($Startup) { $targets += [Environment]::GetFolderPath("Startup") }
foreach ($folder in $targets) {
    $link = $shell.CreateShortcut((Join-Path $folder "ChatGPT Codex Usage.lnk"))
    $link.TargetPath = $pythonw
    $link.Arguments = $arguments
    $link.WorkingDirectory = $root
    $link.IconLocation = "$root\assets\codex-usage.ico,0"
    $link.Description = "ChatGPT Codex Usage: Codex CLI limits, tokens and context"
    $link.Save()
    Write-Host "Shortcut: $folder\ChatGPT Codex Usage.lnk"
}
