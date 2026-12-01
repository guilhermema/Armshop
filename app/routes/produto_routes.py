import hmac
from flask import Blueprint, request, jsonify, session
from app import db
from app.models.produto import OpcaoProduto, Produto
from flask import render_template

produto_bp = Blueprint('produto_bp', __name__)

@produto_bp.route('/detalhes')
def pagina_detalhes():
    # Pega o ID passado por parâmetro na URL (ex: /detalhes?id=1)
    produto_id = request.args.get('id')
    
    # Busca o produto no banco de dados ou retorna erro 404 se não achar
    produto = db.get_or_404(Produto, produto_id)
    if not produto.visivel:
        return "Produto não encontrado.", 404
    
    # Envia o objeto produto para o template detalhes.html
    return render_template('detalhes.html', produto=produto)

@produto_bp.route('/carrinho')
def pagina_carrinho():
    return render_template('carrinho.html')

@produto_bp.route('/')
def pagina_index():
    return render_template('index.html')

@produto_bp.route('/api/produtos/', methods=['GET'])
def listar_produtos():
    produtos = Produto.query.filter_by(visivel=True).order_by(Produto.id).all()
    return jsonify([p.to_dict() for p in produtos]), 200

@produto_bp.route('/api/produtos/busca', methods=['GET'])
def buscar_produtos():
    query = request.args.get('q', '').strip()
    produtos = Produto.query.filter(
        Produto.visivel.is_(True),
        Produto.nome.ilike(f'%{query}%')
    ).order_by(Produto.id).all()
    return jsonify([p.to_dict() for p in produtos]), 200

@produto_bp.route('/api/produtos/<int:id>', methods=['GET'])
def detalhe_produto(id):
    produto = db.get_or_404(Produto, id)
    if not produto.visivel:
        return jsonify({"erro": "Produto não encontrado."}), 404
    return jsonify(produto.to_dict()), 200

@produto_bp.route('/api/produtos/', methods=['POST'])
def cadastrar_produto():
    if not session.get('administrador_id'):
        return jsonify({"erro": "Acesso administrativo necessário."}), 401
    expected_token = session.get('_csrf_token', '')
    supplied_token = request.form.get('csrf_token', '')
    if not expected_token or not hmac.compare_digest(expected_token, supplied_token):
        return jsonify({"erro": "Token de segurança inválido."}), 400

    from app.routes.admin_routes import salvar_uploads, validar_produto
    arquivos = {
        'imagem': request.files.get('imagem1'),
        'imagem2': request.files.get('imagem2'),
        'imagem3': request.files.get('imagem3'),
    }
    dados, uploads, erro = validar_produto(request.form, arquivos)
    if erro:
        return jsonify({"erro": erro}), 400
    salvar_uploads(uploads)
    novo_produto = Produto(
        nome=dados['nome'],
        descricao=dados['descricao'],
        preco=dados['preco'],
        categoria=dados['categoria'],
        imagem=dados['imagens']['imagem'],
        imagem2=dados['imagens']['imagem2'],
        imagem3=dados['imagens']['imagem3'],
    )
    for ordem, opcao in enumerate(dados['opcoes']):
        novo_produto.opcoes.append(OpcaoProduto(
            nome=opcao['nome'],
            valores=opcao['valores'],
            ordem=ordem,
        ))

    db.session.add(novo_produto)
    db.session.commit()

    return jsonify({"mensagem": "Produto cadastrado com sucesso!", "produto": novo_produto.to_dict()}), 201