
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$Mensagem
)

$ErrorActionPreference = "Stop"

function Confirmar-Sucesso {
    param([string]$Etapa)

    if ($LASTEXITCODE -ne 0) {
        throw "Falha na etapa: $Etapa"
    }
}

function Mostrar-Etapa {
    param([string]$Titulo)

    Write-Host "`n===== $Titulo =====" -ForegroundColor Cyan
}

# 1. Verificar ferramentas

Mostrar-Etapa "VERIFICANDO FERRAMENTAS"

foreach ($programa in @("git", "python")) {
    if (-not (Get-Command $programa -ErrorAction SilentlyContinue)) {
        throw "Ferramenta nao encontrada: $programa"
    }
}

git rev-parse --is-inside-work-tree | Out-Null
Confirmar-Sucesso "Verificacao do repositorio"

$raiz = (git rev-parse --show-toplevel).Trim()
Confirmar-Sucesso "Localizacao do projeto"

Set-Location $raiz

$remote = (git remote get-url origin).Trim()
Confirmar-Sucesso "Repositorio remoto"

if ($remote -notmatch "^https://github\.com/") {
    throw "Este script requer um remoto HTTPS do GitHub."
}

$urlRepositorio = $remote -replace "\.git$", ""

Write-Host "Projeto: $raiz" -ForegroundColor Green
Write-Host "Remoto: $urlRepositorio"

# 2. Preparar branch

Mostrar-Etapa "PREPARANDO BRANCH"

$branch = (git branch --show-current).Trim()
Confirmar-Sucesso "Identificacao da branch"

if (-not $branch) {
    throw "Nenhuma branch ativa."
}

if ($branch -eq "main") {
    git fetch origin
    Confirmar-Sucesso "Git fetch"

    git pull --ff-only origin main
    Confirmar-Sucesso "Atualizacao da main"

    $identificador = Get-Date -Format "yyyyMMdd-HHmmss"
    $branch = "feat/auto-$identificador"

    git switch -c $branch
    Confirmar-Sucesso "Criacao da branch"
}

Write-Host "Branch: $branch" -ForegroundColor Green

# 3. Verificar qualidade

Mostrar-Etapa "ANALISE ESTATICA"

python -m ruff check .
Confirmar-Sucesso "Ruff check"

python -m ruff format --check .
Confirmar-Sucesso "Ruff format"

Mostrar-Etapa "TESTES AUTOMATIZADOS"

python -m pytest -q
Confirmar-Sucesso "Pytest"

# 4. Preparar arquivos

Mostrar-Etapa "PREPARANDO COMMIT"

git add -A
Confirmar-Sucesso "Git add"

$arquivos = @(git diff --cached --name-only)
Confirmar-Sucesso "Listagem de arquivos"

if ($arquivos.Count -eq 0) {
    Write-Host "Nenhuma alteracao para publicar." -ForegroundColor Yellow
    exit 0
}

# Verificacao preventiva de arquivos sensiveis

foreach ($arquivo in $arquivos) {
    $nome = $arquivo -replace "\\", "/"

    if (
        $nome -match '(^|/)\.env($|\.)' -and
        $nome -notmatch '(^|/)\.env\.example$'
    ) {
        throw "Publicacao bloqueada: $nome"
    }

    if ($nome -match '\.(sqlite3?|db|pem|key)$') {
        throw "Publicacao bloqueada: $nome"
    }

    if ($nome -match '^data/(raw|processed|reports)/' -and
        $nome -notmatch '/\.gitkeep$') {
        throw "Confira os dados antes de publicar: $nome"
    }
}

git diff --cached --check
Confirmar-Sucesso "Verificacao do Git"

Write-Host "Arquivos preparados:" -ForegroundColor Green
$arquivos | ForEach-Object { Write-Host "  $_" }

# 5. Criar commit

Mostrar-Etapa "CRIANDO COMMIT"

git commit -m $Mensagem
Confirmar-Sucesso "Git commit"

# 6. Publicar branch

Mostrar-Etapa "ENVIANDO AO GITHUB"

git push -u origin $branch
Confirmar-Sucesso "Git push"

# 7. Criar Pull Request

Mostrar-Etapa "PULL REQUEST"

$gh = Get-Command gh -ErrorAction SilentlyContinue

if (-not $gh) {
    $instalado = "C:\Program Files\GitHub CLI\gh.exe"

    if (Test-Path $instalado) {
        $gh = Get-Item $instalado
    }
}

$autenticado = $false

if ($gh) {
    & $gh.Source auth status *> $null

    if ($LASTEXITCODE -eq 0) {
        $autenticado = $true
    }
}

if ($autenticado) {
    Write-Host "GitHub CLI autenticado." -ForegroundColor Green

    $prUrl = & $gh.Source pr view $branch --json url --jq ".url" 2>$null

    if ($LASTEXITCODE -ne 0 -or -not $prUrl) {
        & $gh.Source pr create `
            --base main `
            --head $branch `
            --title $Mensagem `
            --body "Automated publication. Local Ruff and pytest checks passed."

        Confirmar-Sucesso "Criacao do Pull Request"

        $prUrl = & $gh.Source pr view $branch --json url --jq ".url"
        Confirmar-Sucesso "Consulta do Pull Request"
    }

    Write-Host "Pull Request: $prUrl" -ForegroundColor Green
}
else {
    Write-Host "GitHub CLI sem autenticacao." -ForegroundColor Yellow
    Write-Host "Abrindo criacao do PR no navegador."

    $urlPR = "$urlRepositorio/compare/main...$branch" + "?expand=1"

    Start-Process $urlPR

    Write-Host "URL: $urlPR"
}

Mostrar-Etapa "PUBLICACAO LOCAL CONCLUIDA"

Write-Host "Branch: $branch"
Write-Host "Commit e push concluidos." -ForegroundColor Green
Write-Host "Verifique o Pull Request e os checks no GitHub."
Write-Host "O merge ainda depende de aprovacao ou acao posterior."
