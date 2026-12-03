# Sprint 0.9.0 — Portabilidade e testes de integração

## Objetivo

Garantir que relatórios Excel antigos e novos sejam acessíveis
no Windows e no Docker, sem alterar os registros históricos do SQLite.

## Compatibilidade

Os registros legados podem conter caminhos Windows, como:

C:\projeto\data\reports\nome.xlsx

A plataforma localiza o nome final do arquivo dentro de
settings.reports_dir.

No Docker, essa pasta corresponde a:

/app/data/reports

O Excel precisa existir fisicamente na pasta data/reports.

## Segurança

Os caminhos antigos não são utilizados diretamente para abrir arquivos.
Somente relatórios .xlsx dentro da pasta autorizada são disponibilizados.

## Cobertura

- Caminhos absolutos do Windows.
- Caminhos absolutos Linux.
- Referências inválidas ou arquivos ausentes.
- Download de relatório legado pela API.
- Upload, processamento e download de um novo Excel.

## Validação

python -m ruff check .
python -m ruff format --check .
python -m pytest -q

docker compose up --build -d
docker compose ps

## Limitações

O dashboard Streamlit ainda não possui autenticação individual.

A plataforma não deve ser exposta diretamente à internet
sem controles adicionais de segurança.
