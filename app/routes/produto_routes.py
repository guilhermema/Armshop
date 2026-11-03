import os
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
    nome = request.form.get('nome')
    descricao = request.form.get('descricao')
    preco = request.form.get('preco')
    
    if not nome or not preco or not descricao:
        return jsonify({"erro": "Nome, descrição e preço são obrigatórios."}), 400

    imagens_caminhos = []
    
    # Processa até 3 imagens enviadas
    for i in range(1, 4):
        file_key = f'imagem{i}'
        if file_key in request.files:
            file = request.files[file_key]
            if file and file.filename != '':
                filename = secure_filename(file.filename)
                file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                imagens_caminhos.append(filename) # Salva apenas o nome do arquivo para bater com a pasta static/uploads/
            else:
                imagens_caminhos.append(None)
        else:
            imagens_caminhos.append(None)

    # Criando o produto com o campo 'imagem' (sem o 1) para respeitar o seu padrão
    novo_produto = Produto(
        nome=nome,
        descricao=descricao,
        preco=preco,
        imagem=imagens_caminhos[0],
        imagem2=imagens_caminhos[1],
        imagem3=imagens_caminhos[2]
    )

    db.session.add(novo_produto)
    db.session.commit()

    return jsonify({"mensagem": "Produto cadastrado com sucesso!", "produto": novo_produto.to_dict()}), 201