# Documentação do projeto ArmShop

**Projeto acadêmico — loja virtual e back-office**
**Data desta documentação:** 30/11/2026

## 1. Visão geral

ArmShop é uma aplicação web acadêmica para venda demonstrativa de artigos de
artes marciais. O sistema reúne um catálogo para clientes e um back-office
administrativo para manter produtos, consultar pedidos e acompanhar métricas.

O pagamento é apenas demonstrativo: não há cobrança real, integração com
instituição financeira ou processamento de cartão. O frete usado no checkout é
fixo. O status de produto “esgotado” é uma marcação administrativa, não um
estoque calculado automaticamente.

## 2. Tecnologias

- Python 3.12 ou superior
- Flask e Jinja2 para rotas e páginas HTML
- Flask-SQLAlchemy e SQLAlchemy para persistência
- SQLite como banco de dados local
- HTML, CSS, JavaScript e `localStorage` no navegador
- Tailwind CSS e Font Awesome carregados por CDN nas páginas da loja
- Pillow para validar arquivos de imagem enviados
- `unittest` para testes automatizados

As páginas administrativas usam uma folha CSS própria. Algumas dependências
visuais da loja vêm de CDNs, então a apresentação pode ficar diferente sem
acesso à internet.

## 3. Instalação e execução

### Linux ou macOS

Na raiz do projeto:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python run.py
```

Abra `http://127.0.0.1:5000` no navegador.

### Windows PowerShell

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

### Criar ou atualizar o administrador

Com o ambiente virtual ativado, execute:

```bash
flask --app run create-admin
```

O comando solicita o nome do administrador e a senha duas vezes. A senha deve
ter pelo menos 8 caracteres. O comando cria a conta ou atualiza a senha da
conta com aquele nome; não existe uma senha padrão no projeto.

Entre no back-office em `http://127.0.0.1:5000/admin/login`.

### Banco de dados inicial

Ao iniciar, a aplicação cria as tabelas que faltam e aplica migrações
compatíveis com o banco existente. Para popular uma instalação nova com os
produtos de demonstração, pode-se executar:

```bash
python popular_banco.py
```

**Atenção:** `popular_banco.py` apaga e recria as tabelas antes de inserir os
produtos iniciais. Não o execute para atualizar o esquema nem sobre um banco
com dados que deseja preservar. Faça uma cópia de segurança de `armshop.db`
antes de qualquer operação de manutenção.

## 4. Estrutura do projeto

```text
app/
  models/        Modelos de produto, usuário, pedido e administrador
  routes/        Rotas da loja, autenticação, checkout e back-office
  services/      Validações compartilhadas
  __init__.py    Configuração Flask, banco, migrações e comando CLI
static/
  css/           Estilos da loja e do back-office
  js/            Comportamentos do catálogo e do carrinho
  uploads/       Imagens dos produtos
templates/       Páginas HTML renderizadas pelo Flask
tests/           Testes automatizados
docs/            Documentação e evidências dos testes manuais
armshop.db       Banco SQLite local
run.py           Criação e inicialização da aplicação
popular_banco.py Recriação do banco com produtos de demonstração
```

## 5. Funcionalidades da loja

### Catálogo e produtos

- Exibe produtos visíveis, com busca e filtros por modalidade.
- Cada produto pode ter até três imagens.
- Categorias atuais para novos produtos: Jiu-Jitsu, MMA e Boxe. Produtos
  antigos com a categoria `Geral` continuam compatíveis.
- Um produto pode pertencer a mais de uma categoria.
- O preço aceita valores decimais em formatos como `129,90`, `1.299,90` e
  `1299.90`.
- Podem ser configuradas opções como tamanho, cor da faixa ou cor da bandagem.
  Cada produto permite até 10 opções e cada opção até 30 valores. Quando há
  opções cadastradas, o cliente precisa escolher um valor para cada uma.
- Produtos esgotados continuam visíveis no catálogo, identificados como
  esgotados e sem possibilidade de compra.
- Produtos ocultos não aparecem no catálogo, mas permanecem registrados e
  podem ser reexibidos pelo administrador.

### Conta e carrinho

- O cliente pode criar conta, entrar e sair.
- O cadastro exige nome, e-mail, senha com pelo menos 6 caracteres e aceitação
  dos termos de uso.
- O carrinho fica no `localStorage` do navegador. Limpar os dados do navegador
  pode apagar o carrinho local.
- É necessário entrar na conta para finalizar o pedido.

### Checkout

- O servidor valida os dados obrigatórios, o CPF, os produtos, o estado de
  disponibilidade, as opções escolhidas e as quantidades.
- O preço é obtido do banco no servidor; o total dos produtos não depende do
  preço enviado pelo navegador.
- O frete é fixo em R$ 25,00.
- O pedido e seus itens são persistidos no SQLite com status inicial
  `Pendente`.
- O PIX retornado pela aplicação é um código demonstrativo não cobravel.

## 6. Funcionalidades do back-office

O acesso é feito por `/admin/login`. As telas administrativas exigem uma sessão
de administrador.

- **Painel:** totais de produtos visíveis, esgotados e ocultos, pedidos
  pendentes e pedidos recentes.
- **Produtos:** listar, filtrar, cadastrar e editar; alternar disponibilidade
  ou visibilidade sem apagar o registro.
- **Pedidos:** pesquisar por número, nome, período e status; consultar itens e
  dados de envio.
- **Status:** permite `Pendente`, `Em preparação`, `Enviado`, `Concluído` e
  `Cancelado`. Mudanças são gravadas no histórico com status anterior e novo,
  horário e administrador responsável.
- **Etiqueta:** apresenta os dados do pedido em uma página preparada para
  impressão.
- **Métricas:** consulta mensal ou anual de pedidos não cancelados, itens
  vendidos, faturamento e ticket médio. O faturamento e o ticket médio usam o
  total dos pedidos, incluindo o frete fixo.

O login administrativo limpa a sessão de cliente que já estava aberta no mesmo
navegador. O logout administrativo encerra o acesso ao painel e retorna à tela
de login.

## 7. Rotas e interfaces

As páginas HTML são renderizadas pelo servidor. Algumas operações de cadastro e
checkout também estão disponíveis por endpoints JSON. Portanto, nem todas as
funções administrativas são uma API REST independente.

### Páginas da loja

| Método | Caminho | Uso |
|---|---|---|
| GET | `/` | Página inicial e catálogo |
| GET | `/detalhes?id=<id>` | Detalhes de um produto visível |
| GET | `/carrinho` | Carrinho do cliente |
| GET, POST | `/cadastro` | Criar conta de cliente |
| GET, POST | `/login` | Entrar como cliente |
| GET | `/logout` | Sair da conta de cliente |
| GET | `/termos` | Termos de uso |
| GET | `/pagamento` | Formulário de checkout; exige cliente autenticado |

### API da loja

| Método | Caminho | Acesso e finalidade |
|---|---|---|
| GET | `/api/produtos/` | Lista produtos visíveis em JSON |
| GET | `/api/produtos/busca?q=<termo>` | Busca produtos visíveis pelo nome |
| GET | `/api/produtos/<id>` | Retorna um produto visível; produto oculto retorna 404 |
| POST | `/api/produtos/` | Cria produto com sessão administrativa e token CSRF |
| POST | `/api/pedidos/` | Cria pedido; exige sessão de cliente e corpo JSON |
| POST | `/api/pagamento/pix` | Retorna dados de PIX demonstrativo; exige login de cliente |

#### Cadastro de produto via API

`POST /api/produtos/` recebe `multipart/form-data`. Os campos principais são
`nome`, `descricao`, `preco`, um ou mais campos `categorias`, e os arquivos
`imagem1`, `imagem2` e `imagem3`. Para opções configuráveis, envie pares
`opcao_nome` e `opcao_valores`. É necessário enviar também `csrf_token` obtido
na sessão administrativa. Uma criação válida retorna HTTP 201.

#### Criação de pedido via API

`POST /api/pedidos/` recebe JSON. Exemplo de formato:

```json
{
  "nome_cliente": "Nome do cliente",
  "cpf": "<CPF válido>",
  "endereco_entrega": "Endereço de entrega",
  "dados_pagamento": "PIX demonstrativo",
  "itens": [
    {
      "produto_id": 1,
      "quantidade": 1,
      "opcoes": {
        "Tamanho": "M",
        "Cor": "Azul"
      }
    }
  ]
}
```

Os campos dentro de `opcoes` devem corresponder às opções e valores cadastrados
para o produto. A resposta de criação bem-sucedida usa HTTP 201; erros de
validação retornam uma mensagem e o código HTTP correspondente.

### Páginas administrativas

Todas as rotas abaixo exigem autenticação administrativa, exceto o login:

| Método | Caminho | Uso |
|---|---|---|
| GET, POST | `/admin/login` | Entrar no back-office |
| POST | `/admin/logout` | Encerrar a sessão administrativa |
| GET | `/admin/` | Painel geral |
| GET | `/admin/produtos` | Listar e filtrar produtos (`status=todos`, `visiveis`, `esgotados` ou `ocultos`) |
| GET, POST | `/admin/produtos/novo` | Cadastrar produto |
| GET, POST | `/admin/produtos/<id>/editar` | Editar produto existente |
| POST | `/admin/produtos/<id>/visibilidade` | Ocultar ou reexibir produto |
| POST | `/admin/produtos/<id>/esgotado` | Alternar estado esgotado/disponível |
| GET | `/admin/pedidos` | Pesquisar pedidos |
| GET | `/admin/pedidos/<id>` | Consultar pedido e histórico |
| POST | `/admin/pedidos/<id>/status` | Atualizar status |
| GET | `/admin/pedidos/<id>/etiqueta` | Abrir etiqueta para impressão |
| GET | `/admin/metricas` | Consultar métricas |

Filtros de pedidos: `numero`, `nome`, `data_inicio`, `data_fim` e `status`.
Para métricas, use `periodo=mensal` com `ano` e `mes`, ou `periodo=anual` com
`ano`.

## 8. Modelo de dados

| Tabela | Conteúdo |
|---|---|
| `produtos` | Dados do produto, preço, categoria legada, lista de categorias, imagens e estados de visibilidade/disponibilidade |
| `opcoes_produto` | Opções configuráveis e seus valores, associadas a um produto |
| `usuarios` | Conta de cliente, e-mail, hash de senha e aceitação dos termos |
| `administradores` | Nome de usuário administrativo e hash de senha |
| `pedidos` | Cliente, CPF, endereço, pagamento declarado, valores, data e status |
| `itens_pedido` | Produtos comprados, quantidade, preço unitário e opções selecionadas |
| `historico_status_pedido` | Status anterior e novo, administrador responsável e data da alteração |

As categorias múltiplas e as opções selecionadas são serializadas em JSON nas
respectivas colunas. As colunas antigas de categoria, tamanho e cor são
mantidas para compatibilidade.

O SQLite fica em `armshop.db`. Na inicialização, a aplicação cria tabelas
ausentes, adiciona colunas novas quando necessário e cria um registro inicial
de histórico para pedidos legados que ainda não tenham histórico. Essa
migração não deve apagar os produtos nem os pedidos existentes.

As imagens ficam como arquivos em `static/uploads/`. O banco guarda apenas os
nomes dos arquivos nas colunas de imagem. São aceitos PNG, JPG, JPEG e WEBP;
o servidor confere extensão e conteúdo, gera um nome aleatório e limita o
corpo total da requisição a 16 MiB. No formulário de edição, deixar um campo de
imagem vazio mantém a imagem atual.

## 9. Segurança e privacidade

- As senhas de clientes e administradores são armazenadas com hash usando as
  funções de segurança do Werkzeug; não são armazenadas em texto puro.
- O acesso às páginas administrativas é protegido por sessão.
- Formulários POST administrativos exigem token CSRF. As respostas
  administrativas incluem `Cache-Control: no-store`.
- O cookie de sessão usa `HttpOnly` e `SameSite=Lax`. A opção `Secure` só é
  ativada quando `ARMSHOP_HTTPS=true`.
- O `SECRET_KEY` é criado em `instance/secret_key` quando não é fornecido pela
  configuração; em sistemas POSIX o arquivo é criado com permissão restrita.
- Jinja aplica escape automático nas páginas HTML; as capturas dos testes
  mostram entradas de marcação/script exibidas como texto.
- Uploads são limitados a formatos de imagem verificados com Pillow, recebem
  nomes gerados pelo servidor e não usam o nome original como caminho final.

**Limites importantes:** o projeto é acadêmico e não deve ser considerado
pronto para produção. `run.py` inicia Flask em modo `debug=True`; use isso
somente em desenvolvimento local. Antes de qualquer publicação, desative o
modo debug, configure uma chave secreta fora do repositório, sirva por HTTPS,
revise a política de sessão e valide a proteção CSRF de todos os fluxos.

O banco contém dados pessoais de pedidos, incluindo CPF e endereço de entrega.
Use dados fictícios nos testes, restrinja o acesso a `armshop.db` e às cópias
de segurança, e evite publicar capturas que exponham esses dados. Uma captura
de pedido incluída nas evidências tem os campos de CPF e endereço mascarados.

Os testes manuais de entrada SQL e HTML/script são verificações funcionais
limitadas, não uma auditoria de segurança. A expiração de sessão e o uso em
celular não foram testados nesta execução.

## 10. Testes

### Testes automatizados

Execute na raiz do projeto, com o ambiente virtual ativado:

```bash
python -m unittest discover -s tests -v
```

A suíte contém 10 testes para acesso administrativo e CSRF, criação e edição
sem duplicação, categorias e preços, opções e checkout, estados de produto,
upload inválido, pedidos, etiquetas, métricas e migração de banco legado. Os
testes usam banco e diretório de uploads temporários, não o banco real da loja.

### Testes manuais relatados

Os resultados abaixo foram informados durante a validação manual do projeto.
“Sem captura” indica que a atividade foi relatada, mas não há screenshot
correspondente guardado.

| Área | Resultado registrado | Evidência |
|---|---|---|
| Login administrativo e credenciais inválidas | Acesso protegido; credenciais de cliente não autenticam como administrador | [Login administrativo inválido](./evidencias/backoffice/login-admin-credenciais-invalidas.png), [login de cliente inválido](./evidencias/backoffice/login-cliente-credenciais-invalidas.png) |
| Sessões de cliente e administrador | Entrar como administrador encerrou a sessão de cliente observada; sair do painel retornou ao login administrativo | [Acesso administrativo com cliente logado](./evidencias/backoffice/acesso-admin-com-cliente-logado.png) |
| Cadastro e validação de produto | Produto criado; campo de preço vazio impediu o envio do formulário | [Validação de cadastro](./evidencias/backoffice/cadastro-produto-validacao.png) |
| Edição sem duplicação | A edição atualizou o produto existente, sem criar uma cópia | Sem captura |
| Esgotado e oculto | Estados foram alternados; produto oculto permaneceu cadastrado e pôde ser reexibido | [Produto esgotado](./evidencias/backoffice/produto-esgotado-no-catalogo.png), [produto disponível](./evidencias/backoffice/produto-disponivel-no-catalogo.png) |
| Busca de pedidos | Busca por número, nome e data foi verificada | [Lista e filtros de pedidos](./evidencias/backoffice/pedidos-pendentes-e-filtros.png) |
| Histórico de status | Alterações permaneceram no histórico | [Detalhes do pedido, dados pessoais mascarados](./evidencias/backoffice/detalhes-pedido-dados-mascarados.png) |
| Etiqueta de envio | Dados considerados corretos e opção de impressão verificada | Sem captura |
| Métricas | Valores comparados e considerados correspondentes | Sem captura |
| Imagens de produto | Arquivos permaneceram disponíveis; banco guarda nomes/caminhos, não o conteúdo binário | [Seletor de imagens](./evidencias/backoffice/seletor-formatos-imagem.png) |
| Usabilidade | Uma pessoa convidada entendeu o fluxo da loja sem dificuldade, segundo o relato | Sem captura |
| Entradas HTML/script | As entradas mostradas foram renderizadas como texto; este teste não equivale a uma auditoria completa | [Teste com elemento script](./evidencias/backoffice/descricao-teste-script-html.png), [teste com atributo onerror](./evidencias/backoffice/descricao-teste-img-onerror.png) |
| Entrada SQL | O formulário não aceitou o conteúdo testado; resultado manual limitado | Sem captura |
| Acesso por conta comum | Credenciais de cliente foram recusadas no login administrativo | [Login de cliente inválido](./evidencias/backoffice/login-cliente-credenciais-invalidas.png) |
| Layout em celular e expiração de sessão | Não executados nesta rodada | Sem captura |

As capturas de tela estão em [`docs/evidencias/backoffice/`](./evidencias/backoffice/).

## 11. Limitações e melhorias futuras

- Integração real de pagamento, cartão e confirmação financeira.
- Frete variável e rastreamento/controle de entrega.
- Estoque quantitativo e atualização automática de disponibilidade.
- Testes em dispositivos móveis e de expiração de sessão.
- Validação de segurança mais abrangente antes de qualquer implantação pública.
- API administrativa REST dedicada, caso seja necessária além das páginas HTML.
