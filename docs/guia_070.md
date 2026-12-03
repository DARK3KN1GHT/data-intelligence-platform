# Data Intelligence Platform — Sprint 0.7.0

## Principais entregas

- Autenticação por chave de API via cabeçalho `X-API-Key` quando configurada.
- `GET /api/v1/summary`: indicadores consolidados no SQLite.
- Cabeçalho `X-Request-ID` para rastrear requisições.
- Novo layout do portal com navegação lateral e telas específicas.
- Testes de autorização, sumarização e cabeçalhos HTTP.

## Execução local

```powershell
python -m pip install -e ".[dev]"
python -m pytest -q
python -m uvicorn automacao_dados.api.app:app --host 127.0.0.1 --port 8000 --reload
```

Em outro terminal:

```powershell
python -m streamlit run src/automacao_dados/portal.py
```

## Configurar chave no PowerShell

```powershell
$env:DATA_INTELLIGENCE_API_KEY = "escolha-uma-chave-longa-aleatoria"
python -m uvicorn automacao_dados.api.app:app --host 127.0.0.1 --port 8000
```

Nas chamadas protegidas, envie `X-API-Key: <sua chave>`.
`/api/v1/health` continua público. Para usar Docker Compose, crie um `.env`
baseado em `.env.example` e substitua a chave de exemplo.

## Limites e segurança

- Sem chave de ambiente, a API continua **aberta** para preservar o modo de
  desenvolvimento local e os testes já existentes.
- O Streamlit **não tem login** e acessa o pipeline/SQLite diretamente.
- Não exponha API nem Streamlit à internet. Para operação pública, ainda
  faltam identidade por usuário, autorização por recurso, HTTPS na borda,
  limites de requisição, retenção, sanitização de arquivos e infraestrutura.
- A chave de API é uma proteção inicial, não uma solução de autenticação
  multiusuário. Não a registre em logs, não a adicione ao Git e não a envie
  em mensagens públicas.

## Checklist antes do Pull Request

```powershell
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
git status
```

Só publique após testar a interface e os endpoints localmente.