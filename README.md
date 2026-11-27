# ArmShop

Projeto acadêmico de uma loja virtual de artigos para artes marciais, desenvolvido
com Flask, SQLAlchemy, SQLite, HTML, Tailwind CSS e JavaScript.

## Requisitos

- Python 3.12 ou superior
- `venv` e `pip`

## Instalação e execução

Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python popular_banco.py
python run.py
```

Windows PowerShell:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python popular_banco.py
python run.py
```

Acesse `http://127.0.0.1:5000`.

## Funcionalidades

- Catálogo, busca, filtros e página de detalhes.
- Galeria com três imagens locais por produto.
- Carrinho com múltiplos itens, quantidades, tamanho e cor.
- Checkout com dados de entrega e pagamento demonstrativo.
- Validação de CPF, tipos e quantidades no front-end e back-end.
- Persistência de pedidos e itens em banco relacional SQLite.

## Endpoints principais

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | `/api/produtos/` | Lista produtos |
| GET | `/api/produtos/busca?q=termo` | Pesquisa produtos por nome |
| GET | `/api/produtos/<id>` | Exibe um produto |
| POST | `/api/produtos/` | Cadastra produto via `multipart/form-data` |
| POST | `/api/pedidos/` | Cria pedido autenticado |
| POST | `/api/pagamento/pix` | Gera PIX demonstrativo |

O cadastro de produto exige `nome`, `descricao`, `categoria`, `preco` e os
arquivos `imagem1`, `imagem2` e `imagem3`. As imagens são salvas em
`static/uploads/`; o banco armazena apenas os nomes dos arquivos.

## Observações

O pagamento e o PIX são exclusivamente demonstrativos. Não há cobrança real,
validação de cartão, cálculo de frete variável, estoque ou controle administrativo
de pedidos, conforme o escopo do trabalho.
