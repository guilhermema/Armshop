import os
from decimal import Decimal, InvalidOperation
from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
from app import db
from app.models.produto import Produto
from flask import render_template

produto_bp = Blueprint('produto_bp', __name__)

@produto_bp.route('/detalhes')
def pagina_detalhes():
    # Pega o ID passado por parâmetro na URL (ex: /detalhes?id=1)
    produto_id = request.args.get('id')
    
    # Busca o produto no banco de dados ou retorna erro 404 se não achar
    produto = Produto.query.get_or_404(produto_id)
    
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
    produtos = Produto.query.all()
    return jsonify([p.to_dict() for p in produtos]), 200

@produto_bp.route('/api/produtos/busca', methods=['GET'])
def buscar_produtos():
    query = request.args.get('q', '')
    produtos = Produto.query.filter(Produto.nome.ilike(f'%{query}%')).all()
    return jsonify([p.to_dict() for p in produtos]), 200

@produto_bp.route('/api/produtos/<int:id>', methods=['GET'])
def detalhe_produto(id):
    produto = Produto.query.get_or_404(id)
    return jsonify(produto.to_dict()), 200

@produto_bp.route('/api/produtos/', methods=['POST'])
def cadastrar_produto():
    nome = request.form.get('nome', '').strip()
    descricao = request.form.get('descricao', '').strip()
    categoria = request.form.get('categoria', '').strip()
    preco = request.form.get('preco', '').strip()
    
    if not nome or not preco or not descricao or not categoria:
        return jsonify({"erro": "Nome, descrição, categoria e preço são obrigatórios."}), 400

    try:
        preco_decimal = Decimal(preco)
    except InvalidOperation:
        return jsonify({"erro": "O preço deve ser um número válido."}), 400
    if preco_decimal <= 0 or preco_decimal.as_tuple().exponent < -2:
        return jsonify({"erro": "O preço deve ser positivo e ter no máximo duas casas decimais."}), 400

    imagens_caminhos = []
    
    # O trabalho exige três imagens locais por produto.
    for i in range(1, 4):
        file_key = f'imagem{i}'
        file = request.files.get(file_key)
        if not file or not file.filename:
            return jsonify({"erro": "As três imagens (imagem1, imagem2 e imagem3) são obrigatórias."}), 400
        filename = secure_filename(file.filename)
        if not filename:
            return jsonify({"erro": f"Nome inválido para {file_key}."}), 400
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        imagens_caminhos.append(filename)

    novo_produto = Produto(
        nome=nome,
        descricao=descricao,
        preco=preco_decimal,
        categoria=categoria,
        imagem=imagens_caminhos[0],
        imagem2=imagens_caminhos[1],
        imagem3=imagens_caminhos[2]
    )

    db.session.add(novo_produto)
    db.session.commit()

    return jsonify({"mensagem": "Produto cadastrado com sucesso!", "produto": novo_produto.to_dict()}), 201