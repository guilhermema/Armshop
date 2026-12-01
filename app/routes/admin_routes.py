import os
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from functools import wraps
from io import BytesIO

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

from app import db
from app.models.administrador import Administrador
from app.models.pedido import ItemPedido, Pedido, PedidoStatusLog
from app.models.produto import OpcaoProduto, Produto

admin_bp = Blueprint('admin_bp', __name__, url_prefix='/admin')

STATUS_PEDIDOS = ('Pendente', 'Em preparação', 'Enviado', 'Concluído', 'Cancelado')
CATEGORIAS_PRODUTO = ('Jiu-Jitsu', 'MMA', 'Boxe')
IMAGENS_PRODUTO = ('imagem', 'imagem2', 'imagem3')
EXTENSOES_IMAGEM = {'png': 'PNG', 'jpg': 'JPEG', 'jpeg': 'JPEG', 'webp': 'WEBP'}


def administrador_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get('administrador_id'):
            return redirect(url_for('admin_bp.login'))
        return view(*args, **kwargs)

    return wrapped


def validar_produto(form, arquivos, produto=None):
    nome = form.get('nome', '').strip()
    descricao = form.get('descricao', '').strip()
    categorias = [categoria.strip() for categoria in form.getlist('categorias') if categoria.strip()]
    if not categorias:
        categoria_legada = form.get('categoria', '').strip()
        if categoria_legada:
            categorias = [categoria_legada]
    categorias = list(dict.fromkeys(categorias))
    preco_texto = form.get('preco', '').strip()

    if not nome or not descricao or not categorias or not preco_texto:
        return None, None, 'Preencha nome, descrição, ao menos uma categoria e preço.'
    categorias_permitidas = set(CATEGORIAS_PRODUTO)
    if produto is not None and 'Geral' in produto.categorias:
        categorias_permitidas.add('Geral')
    if len(categorias) > len(categorias_permitidas) or not set(categorias).issubset(categorias_permitidas):
        return None, None, 'Selecione uma ou mais categorias disponíveis.'
    if len(nome) > 150:
        return None, None, 'O nome do produto excede o limite de caracteres.'
    try:
        preco = Decimal(normalizar_preco(preco_texto))
    except InvalidOperation:
        return None, None, 'Informe um preço válido.'
    if (
        not preco.is_finite()
        or preco <= 0
        or preco > Decimal('99999999.99')
        or preco.as_tuple().exponent < -2
    ):
        return None, None, 'O preço deve ser positivo, ter no máximo duas casas decimais e caber no limite do sistema.'

    nomes_opcoes = form.getlist('opcao_nome')
    valores_opcoes = form.getlist('opcao_valores')
    if len(nomes_opcoes) != len(valores_opcoes) or len(nomes_opcoes) > 10:
        return None, None, 'Configure no máximo 10 opções por produto.'
    opcoes = []
    nomes_normalizados = set()
    for nome_opcao, valores_texto in zip(nomes_opcoes, valores_opcoes):
        nome_opcao = nome_opcao.strip()
        valores_texto = valores_texto.strip()
        if not nome_opcao and not valores_texto:
            continue
        if not nome_opcao or not valores_texto:
            return None, None, 'Preencha o nome e as opções de cada variável ou remova a linha vazia.'
        if len(nome_opcao) > 50:
            return None, None, 'O nome de cada variável deve ter até 50 caracteres.'
        if nome_opcao.casefold() in nomes_normalizados:
            return None, None, 'Não repita o nome de uma variável no mesmo produto.'
        nomes_normalizados.add(nome_opcao.casefold())
        valores = []
        for valor in valores_texto.replace('\n', ',').split(','):
            valor = valor.strip()
            if valor and valor not in valores:
                valores.append(valor)
        if not valores or len(valores) > 30 or any(len(valor) > 50 for valor in valores):
            return None, None, 'Cada variável deve ter de 1 a 30 valores, com até 50 caracteres cada.'
        opcoes.append({'nome': nome_opcao, 'valores': valores})

    imagens = {}
    novos_uploads = []
    for indice, campo in enumerate(IMAGENS_PRODUTO, start=1):
        arquivo = arquivos.get(campo) or arquivos.get(f'imagem{indice}')
        if not arquivo or not arquivo.filename:
            if produto is None and not getattr(produto, campo, None):
                return None, None, 'Envie as três imagens do produto.'
            continue

        nome_seguro = secure_filename(arquivo.filename)
        extensao = nome_seguro.rsplit('.', 1)[-1].lower() if '.' in nome_seguro else ''
        formato_esperado = EXTENSOES_IMAGEM.get(extensao)
        if not formato_esperado:
            return None, None, 'Use imagens PNG, JPG, JPEG ou WEBP.'
        conteudo = arquivo.read()
        arquivo.seek(0)
        try:
            imagem = Image.open(BytesIO(conteudo))
            imagem.verify()
            if imagem.format != formato_esperado:
                return None, None, 'O formato do arquivo não corresponde à extensão informada.'
        except (UnidentifiedImageError, OSError):
            return None, None, 'Um dos arquivos enviados não é uma imagem válida.'

        novo_nome = f'{uuid.uuid4().hex}.{extensao}'
        imagens[campo] = novo_nome
        novos_uploads.append((arquivo, novo_nome))

    if produto is not None:
        for campo in IMAGENS_PRODUTO:
            if campo not in imagens:
                imagens[campo] = getattr(produto, campo)

    return {
        'nome': nome,
        'descricao': descricao,
        'categorias': categorias,
        'categoria': categorias[0],
        'preco': preco,
        'imagens': imagens,
        'opcoes': opcoes,
    }, novos_uploads, None


def normalizar_preco(valor):
    valor = valor.strip().replace('R$', '').replace('\xa0', '').replace(' ', '')
    if ',' in valor:
        return valor.replace('.', '').replace(',', '.')
    return valor


def salvar_uploads(novos_uploads):
    pasta = current_app.config['UPLOAD_FOLDER']
    os.makedirs(pasta, exist_ok=True)
    for arquivo, nome in novos_uploads:
        arquivo.save(os.path.join(pasta, nome))


@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if session.get('administrador_id'):
        return redirect(url_for('admin_bp.dashboard'))
    if request.method == 'POST':
        nome_usuario = request.form.get('nome_usuario', '').strip()
        senha = request.form.get('senha', '')
        administrador = Administrador.query.filter_by(nome_usuario=nome_usuario).first()
        if not administrador or not administrador.verificar_senha(senha):
            flash('Usuário ou senha inválidos.', 'error')
        else:
            session.clear()
            session['administrador_id'] = administrador.id
            session['administrador_nome'] = administrador.nome_usuario
            return redirect(url_for('admin_bp.dashboard'))
    return render_template('admin/login.html')


@admin_bp.route('/logout', methods=['POST'])
@administrador_required
def logout():
    session.pop('administrador_id', None)
    session.pop('administrador_nome', None)
    flash('Sessão administrativa encerrada.', 'success')
    return redirect(url_for('admin_bp.login'))


@admin_bp.route('/')
@administrador_required
def dashboard():
    return render_template(
        'admin/dashboard.html',
        produtos_ativos=Produto.query.filter_by(visivel=True).count(),
        produtos_esgotados=Produto.query.filter_by(visivel=True, esgotado=True).count(),
        produtos_ocultos=Produto.query.filter_by(visivel=False).count(),
        pedidos_pendentes=Pedido.query.filter_by(status='Pendente').count(),
        pedidos_recentes=Pedido.query.order_by(Pedido.data_criacao.desc()).limit(5).all(),
    )


@admin_bp.route('/produtos')
@administrador_required
def listar_produtos():
    filtro = request.args.get('status', 'todos')
    consulta = Produto.query
    if filtro == 'visiveis':
        consulta = consulta.filter_by(visivel=True)
    elif filtro == 'esgotados':
        consulta = consulta.filter_by(visivel=True, esgotado=True)
    elif filtro == 'ocultos':
        consulta = consulta.filter_by(visivel=False)
    elif filtro != 'todos':
        abort(400, description='Filtro de produtos inválido.')
    produtos = consulta.order_by(Produto.id.desc()).all()
    return render_template('admin/produtos.html', produtos=produtos, filtro=filtro)


@admin_bp.route('/produtos/novo', methods=['GET', 'POST'])
@administrador_required
def criar_produto():
    if request.method == 'POST':
        dados, uploads, erro = validar_produto(request.form, request.files)
        if erro:
            flash(erro, 'error')
            return render_template('admin/produto_form.html', produto=None, form_data=request.form)
        salvar_uploads(uploads)
        produto = Produto(
            nome=dados['nome'],
            descricao=dados['descricao'],
            categoria=dados['categoria'],
            categorias=dados['categorias'],
            preco=dados['preco'],
            imagem=dados['imagens']['imagem'],
            imagem2=dados['imagens']['imagem2'],
            imagem3=dados['imagens']['imagem3'],
        )
        for ordem, opcao in enumerate(dados['opcoes']):
            produto.opcoes.append(OpcaoProduto(
                nome=opcao['nome'],
                valores=opcao['valores'],
                ordem=ordem,
            ))
        db.session.add(produto)
        db.session.commit()
        flash('Produto cadastrado com sucesso.', 'success')
        return redirect(url_for('admin_bp.listar_produtos'))
    return render_template('admin/produto_form.html', produto=None, form_data={})


@admin_bp.route('/produtos/<int:produto_id>/editar', methods=['GET', 'POST'])
@administrador_required
def editar_produto(produto_id):
    produto = db.get_or_404(Produto, produto_id)
    if request.method == 'POST':
        dados, uploads, erro = validar_produto(request.form, request.files, produto)
        if erro:
            flash(erro, 'error')
            return render_template('admin/produto_form.html', produto=produto, form_data=request.form)
        salvar_uploads(uploads)
        produto.nome = dados['nome']
        produto.descricao = dados['descricao']
        produto.categoria = dados['categoria']
        produto.categorias = dados['categorias']
        produto.preco = dados['preco']
        produto.imagem = dados['imagens']['imagem']
        produto.imagem2 = dados['imagens']['imagem2']
        produto.imagem3 = dados['imagens']['imagem3']
        produto.opcoes.clear()
        for ordem, opcao in enumerate(dados['opcoes']):
            produto.opcoes.append(OpcaoProduto(
                nome=opcao['nome'],
                valores=opcao['valores'],
                ordem=ordem,
            ))
        db.session.commit()
        flash('Produto atualizado. O registro existente foi mantido.', 'success')
        return redirect(url_for('admin_bp.listar_produtos'))
    return render_template('admin/produto_form.html', produto=produto, form_data={})


@admin_bp.route('/produtos/<int:produto_id>/visibilidade', methods=['POST'])
@administrador_required
def alternar_visibilidade(produto_id):
    produto = db.get_or_404(Produto, produto_id)
    produto.visivel = not produto.visivel
    db.session.commit()
    flash(
        'Produto removido do catálogo, mas mantido no banco de dados.'
        if not produto.visivel else 'Produto reativado no catálogo.',
        'success',
    )
    return redirect(url_for('admin_bp.listar_produtos'))


@admin_bp.route('/produtos/<int:produto_id>/esgotado', methods=['POST'])
@administrador_required
def alternar_esgotado(produto_id):
    produto = db.get_or_404(Produto, produto_id)
    produto.esgotado = not produto.esgotado
    db.session.commit()
    flash(
        'Produto marcado como esgotado.'
        if produto.esgotado else 'Produto marcado como disponível.',
        'success',
    )
    return redirect(url_for('admin_bp.listar_produtos'))


@admin_bp.route('/pedidos')
@administrador_required
def listar_pedidos():
    consulta = Pedido.query
    numero = request.args.get('numero', '').strip()
    nome = request.args.get('nome', '').strip()
    data_inicio = request.args.get('data_inicio', '').strip()
    data_fim = request.args.get('data_fim', '').strip()
    status = request.args.get('status', '').strip()

    if numero:
        if not numero.isdigit():
            flash('O número do pedido deve conter apenas dígitos.', 'error')
            consulta = consulta.filter(db.false())
        else:
            consulta = consulta.filter(Pedido.id == int(numero))
    if nome:
        consulta = consulta.filter(Pedido.nome_cliente.ilike(f'%{nome}%'))
    if data_inicio:
        try:
            inicio = datetime.strptime(data_inicio, '%Y-%m-%d')
            consulta = consulta.filter(Pedido.data_criacao >= inicio)
        except ValueError:
            abort(400, description='Data inicial inválida.')
    if data_fim:
        try:
            fim = datetime.strptime(data_fim, '%Y-%m-%d') + timedelta(days=1)
            consulta = consulta.filter(Pedido.data_criacao < fim)
        except ValueError:
            abort(400, description='Data final inválida.')
    if status:
        if status not in STATUS_PEDIDOS:
            abort(400, description='Filtro de status inválido.')
        consulta = consulta.filter_by(status=status)

    pedidos = consulta.order_by(Pedido.data_criacao.desc()).all()
    filtros = {
        'numero': numero,
        'nome': nome,
        'data_inicio': data_inicio,
        'data_fim': data_fim,
        'status': status,
    }
    return render_template('admin/pedidos.html', pedidos=pedidos, filtros=filtros, status_pedidos=STATUS_PEDIDOS)


@admin_bp.route('/pedidos/<int:pedido_id>')
@administrador_required
def detalhe_pedido(pedido_id):
    pedido = db.get_or_404(Pedido, pedido_id)
    return render_template('admin/pedido_detalhe.html', pedido=pedido, status_pedidos=STATUS_PEDIDOS)


@admin_bp.route('/pedidos/<int:pedido_id>/status', methods=['POST'])
@administrador_required
def atualizar_status_pedido(pedido_id):
    pedido = db.get_or_404(Pedido, pedido_id)
    novo_status = request.form.get('status', '')
    if novo_status not in STATUS_PEDIDOS:
        abort(400, description='Status de pedido inválido.')
    if novo_status == pedido.status:
        flash('O pedido já está com esse status.', 'error')
    else:
        log = PedidoStatusLog(
            pedido_id=pedido.id,
            status_anterior=pedido.status,
            status_novo=novo_status,
            administrador=session.get('administrador_nome', 'Administrador'),
        )
        pedido.status = novo_status
        db.session.add(log)
        db.session.commit()
        flash('Status atualizado e registrado no histórico.', 'success')
    return redirect(url_for('admin_bp.detalhe_pedido', pedido_id=pedido.id))


@admin_bp.route('/pedidos/<int:pedido_id>/etiqueta')
@administrador_required
def etiqueta_pedido(pedido_id):
    pedido = db.get_or_404(Pedido, pedido_id)
    return render_template('admin/etiqueta.html', pedido=pedido)


@admin_bp.route('/metricas')
@administrador_required
def metricas():
    hoje = datetime.now(timezone.utc).replace(tzinfo=None)
    periodo = request.args.get('periodo', 'mensal')
    try:
        ano = int(request.args.get('ano', hoje.year))
        if ano < 2000 or ano > hoje.year + 1:
            raise ValueError
        if periodo == 'mensal':
            mes = int(request.args.get('mes', hoje.month))
            if mes < 1 or mes > 12:
                raise ValueError
            inicio = datetime(ano, mes, 1)
            fim = datetime(ano + (mes == 12), 1 if mes == 12 else mes + 1, 1)
            periodo_label = f'{mes:02d}/{ano}'
        elif periodo == 'anual':
            inicio = datetime(ano, 1, 1)
            fim = datetime(ano + 1, 1, 1)
            mes = hoje.month
            periodo_label = str(ano)
        else:
            raise ValueError
    except ValueError:
        abort(400, description='Período, ano ou mês inválido.')

    pedidos = Pedido.query.filter(
        Pedido.data_criacao >= inicio,
        Pedido.data_criacao < fim,
        Pedido.status != 'Cancelado',
    ).all()
    quantidade_pedidos = len(pedidos)
    faturamento = sum((pedido.valor_total for pedido in pedidos), Decimal('0.00'))
    pedido_ids = [pedido.id for pedido in pedidos]
    quantidade_itens = db.session.query(db.func.coalesce(db.func.sum(ItemPedido.quantidade), 0)).filter(
        ItemPedido.pedido_id.in_(pedido_ids)
    ).scalar() if pedido_ids else 0
    ticket_medio = faturamento / quantidade_pedidos if quantidade_pedidos else Decimal('0.00')

    return render_template(
        'admin/metricas.html',
        periodo=periodo,
        periodo_label=periodo_label,
        ano=ano,
        mes=mes,
        quantidade_pedidos=quantidade_pedidos,
        quantidade_itens=quantidade_itens,
        faturamento=faturamento,
        ticket_medio=ticket_medio,
    )
