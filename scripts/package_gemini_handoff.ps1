# 打包「发给 Gemini」的 API/前端交接文档（与 docs/api/GEMINI_HANDOFF.md §3 一致）
# 用法：在仓库根目录执行：powershell -ExecutionPolicy Bypass -File scripts/package_gemini_handoff.ps1
# 产出：dist/gemini-handoff.zip

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ApiRoot = Join-Path $RepoRoot "docs\api"
$OutDir = Join-Path $RepoRoot "dist"
$Staging = Join-Path $OutDir "gemini-handoff-staging\gemini-handoff"
$ZipPath = Join-Path $OutDir "gemini-handoff.zip"

if (-not (Test-Path $ApiRoot)) { throw "Missing docs\api: $ApiRoot" }

New-Item -ItemType Directory -Force -Path (Join-Path $Staging "examples") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Staging "by-feature") | Out-Null

$Files = @(
    "openapi.yaml",
    "GEMINI_HANDOFF.md",
    "GEMINI_FRONTEND_PROMPT.md",
    "frontend-integration.zh-CN.md",
    "FEATURE_UNIT_PROMPT.md",
    "README.md"
)

foreach ($f in $Files) {
    $src = Join-Path $ApiRoot $f
    if (-not (Test-Path $src)) { throw "Missing: $src" }
    Copy-Item -LiteralPath $src -Destination (Join-Path $Staging $f)
}

Copy-Item -Path (Join-Path $ApiRoot "examples\*") -Destination (Join-Path $Staging "examples") -Recurse -Force
Copy-Item -Path (Join-Path $ApiRoot "by-feature\*") -Destination (Join-Path $Staging "by-feature") -Recurse -Force

$ReadmeTxt = @"
SpecAudit — Gemini 交接包（自动生成）
生成时间: $(Get-Date -Format "yyyy-MM-dd HH:mm:ss")

内含文件与 docs/api/GEMINI_HANDOFF.md §3「打包清单」一致：
- openapi.yaml, GEMINI_HANDOFF.md, GEMINI_FRONTEND_PROMPT.md, frontend-integration.zh-CN.md
- FEATURE_UNIT_PROMPT.md, README.md（docs/api 索引）
- examples/*.json, by-feature/*.md

请将本 zip 整体作为上下文，并优先执行 GEMINI_FRONTEND_PROMPT.md 中的「复制给 Gemini」段落（若做前端）。
若需计划书全文，请单独附带 workspace/docs/计划书.md（不在本包内）。
"@
Set-Content -Path (Join-Path $Staging "README_PACK.txt") -Value $ReadmeTxt -Encoding UTF8

if (Test-Path $ZipPath) { Remove-Item -LiteralPath $ZipPath -Force }
Compress-Archive -Path (Join-Path $OutDir "gemini-handoff-staging\gemini-handoff") -DestinationPath $ZipPath -CompressionLevel Optimal
Remove-Item -LiteralPath (Join-Path $OutDir "gemini-handoff-staging") -Recurse -Force

Write-Host "OK: $ZipPath"
