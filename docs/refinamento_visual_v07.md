# Refinamento visual — Sprint 0.7.0

Esta atualização é parte da mesma sprint 0.7.0. Não publica uma nova versão.

## Mudanças

- Navegação simples: Visão geral, Processar dados, Histórico, Relatórios e Sobre.
- Filtros recolhidos na lateral e exibidos somente onde são pertinentes.
- Tabelas orientadas a usuários, com data, nome da base, formato, situação, linhas e faturamento.
- Identificadores UUID, caminhos e mensagens de erro ficam em **Inspecionar detalhes técnicos**.
- Relatórios exibem um nome legível como `Report Sales 23-11-2026_json.xlsx`.
- O nome amigável é aplicado apenas ao download; o arquivo armazenado permanece intacto.
- Os testes de apresentação cobrem nomes, formatos, datas, valores e a tabela.

## Validar

1. `python -m ruff check . --fix`
2. `python -m ruff format .`
3. `python -m ruff check .`
4. `python -m ruff format --check .`
5. `python -m pytest -q` (meta: 82 testes, 73 existentes + 9 novos)
6. `python -m streamlit run src/automacao_dados/portal.py`

## Observação de segurança

O portal continua destinado a execução local. A API exige chave somente quando configurada; antes de publicar externamente, é necessário controle de acesso para o site, autorização e revisão de segurança.