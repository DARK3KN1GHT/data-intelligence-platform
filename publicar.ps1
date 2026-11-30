
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$Mensagem
)

$ErrorActionPreference = "Stop"

function Verificar {
    param([string]$Etapa)

    if ($LASTEXITCODE -ne 0) {
        throw "Falha na etapa: $Etapa"
    }
}

function Etapa {
    param([string]$Titulo)

    Write-Host "`n===== $Titulo =====" -ForegroundColor Cyan
}

Etapa "VERIFICANDO REPOSITORIO"

foreach ($programa in @("git", "python")) {
    if (-not (
        Get-Command $programa -ErrorAction SilentlyContinue
    )) {
        throw "Ferramenta nao encontrada: $programa"
    }
}

$raiz = (git rev-parse --show-toplevel).Trim()
Verificar "Localizacao do repositorio"

Set-Location $raiz

$remoto = (git remote get-url origin).Trim()
Verificar "Repositorio remoto"

if ($remoto -notmatch "^https://github\.com/") {
    throw "O remoto deve utilizar HTTPS do GitHub."
}

$urlRepositorio = $remoto -replace "\.git$", ""

Etapa "ATUALIZANDO REFERENCIAS"

git fetch origin
Verificar "Git fetch"

$branch = (git branch --show-current).Trim()
Verificar "Branch atual"

if (-not $branch) {
    throw "Nenhuma branch ativa."
}

if ($branch -eq "main") {
    $alteracoes = @(git status --porcelain)

    if ($alteracoes.Count -gt 0) {
        throw (
            "Existem alteracoes na main. " +
            "Crie uma branch antes de publicar."
        )
    }

    git pull --ff-only origin main
    Verificar "Atualizacao da main"

    $identificador = Get-Date -Format "yyyyMMdd-HHmmss"
    $branch = "feat/auto-$identificador"

    git switch -c $branch
    Verificar "Criacao da branch"
}
else {
    git merge-base --is-ancestor origin/main HEAD
    Verificar "Verificacao da base da branch"
}

Write-Host "Branch: $branch" -ForegroundColor Green

Etapa "VERIFICANDO QUALIDADE"

python -m ruff check .
Verificar "Ruff check"

python -m ruff format --check .
Verificar "Ruff format"

python -m pytest -q
Verificar "Pytest"

Etapa "PREPARANDO ALTERACOES"

git add -A
Verificar "Git add"

$arquivos = @(git diff --cached --name-only)
Verificar "Listagem de arquivos"

if ($arquivos.Count -eq 0) {
    Write-Host "Nenhuma alteracao para publicar." -ForegroundColor Yellow
    exit 0
}

foreach ($arquivo in $arquivos) {
    $nome = $arquivo -replace "\\", "/"

    if (
        $nome -match '(^|/)\.env($|\.)' -and
        $nome -notmatch '(^|/)\.env\.example$'
    ) {
        throw "Arquivo sensivel detectado: $nome"
    }

    if ($nome -match '\.(sqlite3?|db|pem|key)$') {
        throw "Arquivo sensivel detectado: $nome"
    }

    if (
        $nome -match '^data/(raw|processed|reports)/' -and
        $nome -notmatch '/\.gitkeep$'
    ) {
        throw "Dados locais nao devem ser publicados: $nome"
    }
}

git diff --cached --check
Verificar "Verificacao de alteracoes"

Etapa "CRIANDO COMMIT"

git commit -m $Mensagem
Verificar "Git commit"

Etapa "ENVIANDO AO GITHUB"

git push -u origin $branch
Verificar "Git push"

Etapa "ABRINDO PULL REQUEST"

$urlPR = "$urlRepositorio/compare/main...$branch" + "?expand=1"

try {
    Start-Process $urlPR

    Write-Host "Navegador aberto." -ForegroundColor Green
}
catch {
    Write-Host "Abra manualmente o link abaixo."
}

Write-Host "`nPUBLICACAO CONCLUIDA!" -ForegroundColor Green
Write-Host "Branch: $branch"
Write-Host "Commit e push realizados."
Write-Host "Pull Request: $urlPR"
Write-Host "Confira o CI antes de realizar o merge."
