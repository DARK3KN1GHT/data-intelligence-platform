# Data Intelligence Platform — Entrega 0.6.0

## O que há nesta entrega

- API REST com endpoints de integridade, processamento, histórico paginado, detalhes e relatório.
- Contratos Pydantic e documentação OpenAPI automática.
- Novo portal operacional em Streamlit/Altair.
- Dockerfile e Compose para executar API e painel no mesmo computador.
- Testes HTTP com isolamento de banco e arquivos via `tmp_path`.
- Banco SQLite e pipeline originais preservados.

## Executar no Windows

A partir da raiz do projeto, com `.venv` ativada:

```powershell
python -m pip install -e ".[dev]"
python -m ruff check . --fix
python -m ruff format .
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
```

Abra **dois terminais** diferentes para rodar os servidores:

**Terminal A — API**

```powershell
python -m uvicorn automacao_dados.api.app:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal B — novo dashboard**

```powershell
python -m streamlit run src/automacao_dados/portal.py
```

- Portal: <http://localhost:8501>
- Swagger/OpenAPI: <http://127.0.0.1:8000/docs>
- Saúde da API: <http://127.0.0.1:8000/api/v1/health>

## Endpoints

| Método | Endereço | Descrição |
| --- | --- | --- |
| GET | `/api/v1/health` | Estado do serviço |
| GET | `/api/v1/executions?limit=20&offset=0` | Histórico paginado |
| GET | `/api/v1/executions?status=FAILED` | Histórico filtrado |
| GET | `/api/v1/executions/{id}` | Uma execução |
| POST | `/api/v1/process` | Upload multipart/form-data, campo `file` |
| GET | `/api/v1/executions/{id}/report` | Download do Excel |

## Docker

Com Docker Desktop ativo, na raiz do repositório:

```powershell
docker compose up --build -d
docker compose ps
```

Para parar: `docker compose down`.

As portas são publicadas **somente no localhost**. A API **não possui autenticação**: não exponha a porta a redes públicas ou serviços de hospedagem sem implementar autenticação, autorização, limitação de requisições e revisão de segurança.

## Entrega no GitHub

1. Faça merge da sprint anterior e atualize `main`.
2. Crie a branch `feat/api-rest-v06`.
3. Copie os arquivos deste pacote para a raiz do projeto, preservando a estrutura.
4. Rode as verificações locais e confira API e dashboard.
5. Execute `./publicar.ps1 -Mensagem "feat: add REST API and operations console v0.6"`.
6. Crie o Pull Request e só faça merge após checks aprovados.

## Próximos passos para produção

Este projeto **não é um produto multiusuário pronto para produção**. Antes de implantação externa, implementar login, escopos de acesso, limitação de tráfego, isolamento de arquivos por usuário, paginação adequada a volumes altos, monitoramento, filas de execução e controle de retenção de dados.