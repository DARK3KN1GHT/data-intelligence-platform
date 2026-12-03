# Data Intelligence Platform — Versão 0.8.0

## Objetivo

Aprimorar a segurança e a preparação operacional da plataforma,
mantendo os recursos implementados nas versões anteriores.

## Funcionalidades

### 1. Segurança da API

A API utiliza dois ambientes:

- development: ambiente para testes e desenvolvimento local.
- production: exige uma chave de API configurada com pelo menos 32 caracteres.

As rotas protegidas utilizam o cabeçalho HTTP X-API-Key.

Uma chave configurada deve ser enviada em todas as requisições protegidas.

A ausência de uma configuração válida em produção impede
o acesso às funcionalidades protegidas.

### 2. Monitoramento HTTP

Cada requisição recebe um identificador exclusivo
por meio do cabeçalho X-Request-ID.

Os logs registram:

- Identificador da requisição.
- Método HTTP.
- Caminho acessado.
- Status da resposta.
- Tempo de execução em milissegundos.

### 3. Monitoramento do SQLite

Endpoint:

GET /api/v1/ready

Retorna status 200 quando o banco está disponível
e a tabela principal de execuções existe.

Retorna status 503 quando a verificação falha.

### 4. Documentação da API

A raiz da aplicação redireciona para:

/docs

O Swagger permite consultar os endpoints e seus contratos.

### 5. Docker Compose

Os serviços API e dashboard possuem healthchecks.

A API utiliza o modo production dentro do Docker Compose.

As portas são vinculadas ao localhost por padrão.

O diretório data permanece montado como volume para
preservar banco SQLite, arquivos e relatórios.

## Como executar localmente

Instale as dependências de desenvolvimento:

python -m pip install -e ".[dev]"

Inicie a API:

python -m uvicorn automacao_dados.api.app:app --reload

Documentação:

http://127.0.0.1:8000/docs

Inicie o dashboard em outro terminal:

python -m streamlit run src/automacao_dados/portal.py

Dashboard:

http://localhost:8501

## Configuração de produção

Antes de executar o Docker Compose, crie um arquivo .env
a partir do modelo .env.example.

Substitua o valor de DATA_INTELLIGENCE_API_KEY por
uma chave aleatória forte com pelo menos 32 caracteres.

Nunca publique o arquivo .env ou a chave de produção.

Para gerar uma chave com Python:

python -c "import secrets; print(secrets.token_urlsafe(32))"

Com Docker instalado e configurado:

docker compose config
docker compose up --build -d
docker compose ps

## Limitações de segurança

O dashboard Streamlit ainda não possui autenticação
própria de usuários.

O uso de X-API-Key não substitui autenticação individual,
autorização, HTTPS, proteção contra abuso ou isolamento de dados.

Esta versão é adequada para desenvolvimento e demonstrações
locais controladas. Não deve ser exposta diretamente à internet.

## Qualidade

A versão inclui testes automatizados para:

- Processamento de dados.
- Validação de arquivos.
- API REST.
- Segurança da API.
- Persistência no SQLite.
- Monitoramento HTTP.
- Verificação de prontidão.
- Relatórios e apresentação.

Comandos de validação:

python -m ruff check .
python -m ruff format --check .
python -m pytest -q
