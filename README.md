# ArmShop

Projeto acadêmico de uma loja virtual de artigos para artes marciais, desenvolvido
com Flask, SQLAlchemy, SQLite, HTML, Tailwind CSS e JavaScript.

## Requisitos

- Python 3.12 ou superior
- `venv` e `pip`

Para a documentação detalhada do projeto, incluindo rotas, modelo de dados,
segurança e resultados dos testes, consulte
[docs/documentacao_projeto.md](docs/documentacao_projeto.md).

## Instalação e execução

Linux/macOS:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
# Somente para uma instalação nova ou para apagar e repopular o banco:
python popular_banco.py
python run.py
```

Windows PowerShell:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
# Somente para uma instalação nova ou para apagar e repopular o banco:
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
- Back-office protegido para administrar produtos, pedidos e métricas.
- Produtos podem ficar esgotados sem sair do catálogo ou ser ocultados sem
  serem apagados do banco.
- Produtos podem ter opções configuráveis, como tamanho, cor de faixas ou cor
  de bandagens; as escolhas são registradas nos itens do pedido.

## Endpoints principais

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | `/api/produtos/` | Lista produtos |
| GET | `/api/produtos/busca?q=termo` | Pesquisa produtos por nome |
| GET | `/api/produtos/<id>` | Exibe um produto |
| POST | `/api/produtos/` | Cadastra produto via `multipart/form-data` |
| POST | `/api/pedidos/` | Cria pedido autenticado |
| POST | `/api/pagamento/pix` | Gera PIX demonstrativo |

O cadastro de produto exige `nome`, `descricao`, uma ou mais categorias,
`preco` e os arquivos `imagem1`, `imagem2` e `imagem3`. As imagens são salvas em
`static/uploads/`; o banco armazena apenas os nomes dos arquivos.

## Back-office

Acesse `/admin/login`. Crie ou atualize a conta administrativa no terminal:

```bash
flask --app run create-admin
```

O comando solicita usuário e senha, armazena somente o hash e não cria uma conta
padrão. O painel permite cadastrar/editar produtos, marcar como esgotados,
ocultar e reexibir produtos, pesquisar pedidos, alterar status com histórico,
imprimir etiquetas e consultar métricas mensais e anuais.

No formulário do produto, selecione uma ou mais categorias e digite o preço em
reais (por exemplo, `129,90` ou `1.299,90`). Adicione variáveis opcionais e seus
valores separados por vírgula (por exemplo, `Tamanho: P, M, G` e `Cor da faixa:
Azul, Roxa`). É possível cadastrar até 10 variáveis, cada uma com até 30
valores. A loja exige que o cliente selecione todos os valores configurados e o
pedido guarda as escolhas feitas.

Principais telas administrativas:

- `/admin/`: painel geral.
- `/admin/produtos`: listar, filtrar, cadastrar, editar, marcar como esgotado,
  ocultar e reexibir.
- `/admin/pedidos`: pesquisar por número, cliente, data e status.
- `/admin/pedidos/<id>`: itens, dados, atualização e histórico de status.
- `/admin/pedidos/<id>/etiqueta`: etiqueta pronta para impressão.
- `/admin/metricas`: resumo mensal ou anual.

O banco existente é atualizado automaticamente ao iniciar a aplicação. A
migração preserva produtos e pedidos. Não execute `python popular_banco.py`
para atualizar o esquema: esse script apaga e recria as tabelas e os produtos.

## Observações

O pagamento e o PIX são exclusivamente demonstrativos. Não há cobrança real,
validação de cartão, cálculo de frete variável ou controle de entrega. O status
“esgotado” é uma marcação administrativa, não um controle automático de estoque.
O servidor de desenvolvimento definido em `run.py` usa `debug=True`; não o
utilize como configuração de produção.

## Testes

Execute os testes automatizados sem usar o banco real:

```bash
python -m unittest discover -s tests -v
```
