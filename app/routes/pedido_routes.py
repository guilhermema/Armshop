from flask import Blueprint, request, jsonify
from decimal import Decimal
from app import db
from app.models.pedido import Pedido, ItemPedido
from app.models.produto import Produto
from app.services.validador import validar_cpf

pedido_bp = Blueprint('pedido_bp', __name__)

def produto_requer_tamanho(produto):
    return (
        produto.categoria in {'Jiu-Jitsu', 'MMA', 'Boxe'}
        or 'Kimono' in produto.nome
        or 'Rash Guard' in produto.nome
        or 'Bermuda' in produto.nome
        or 'Shorts' in produto.nome
        or 'Joelheira' in produto.nome
    )

@pedido_bp.route('/api/pedidos/', methods=['POST'])
def finalizar_pedido():
    dados = request.get_json()
    
    if not dados:
        return jsonify({"erro": "Dados inválidos."}), 400
        
    nome_cliente = dados.get('nome_cliente')
    cpf = dados.get('cpf')
    endereco_entrega = dados.get('endereco_entrega')
    dados_pagamento = dados.get('dados_pagamento')
    itens = dados.get('itens', []) # Lista com múltiplos itens/quantidades
    
    if not nome_cliente or not cpf or not endereco_entrega or not itens:
        return jsonify({"erro": "Preencha todos os campos obrigatórios e adicione itens ao carrinho."}), 400
        
    # Validação do CPF
    if not validar_cpf(cpf):
        return jsonify({"erro": "CPF inválido. Verifique os números digitados."}), 400
        
    valor_produtos = Decimal('0.00')
    itens_para_salvar = []
    
    for item in itens:
        produto = Produto.query.get(item.get('produto_id'))
        if not produto:
            return jsonify({"erro": f"Produto ID {item.get('produto_id')} não encontrado."}), 404

        tamanho = item.get('tamanho')
        if produto_requer_tamanho(produto) and (not tamanho or tamanho == 'Único'):
            return jsonify({
                "erro": f"Selecione um tamanho para o produto '{produto.nome}'."
            }), 400
            
        qtd = int(item.get('quantidade', 1))
        if qtd <= 0:
            return jsonify({"erro": "A quantidade de itens deve ser maior que zero."}), 400
            
        subtotal = produto.preco * qtd
        valor_produtos += subtotal
        
        itens_para_salvar.append(ItemPedido(
            produto_id=produto.id,
            quantidade=qtd,
            preco_unitario=produto.preco,
            tamanho=tamanho or 'Único',
            cor=item.get('cor') or 'Padrão'
        ))
        
    # Frete fixo definido para o e-commerce
    valor_frete = Decimal('25.00')
    valor_total = valor_produtos + valor_frete
    
    # Cria e salva o pedido no banco relacional SQLite
    novo_pedido = Pedido(
        nome_cliente=nome_cliente,
        cpf=cpf,
        endereco_entrega=endereco_entrega,
        dados_pagamento=dados_pagamento or "Não informado",
        valor_produtos=valor_produtos,
        valor_frete=valor_frete,
        valor_total=valor_total
    )
    
    db.session.add(novo_pedido)
    db.session.commit()
    
    for item_ped in itens_para_salvar:
        item_ped.pedido_id = novo_pedido.id
        db.session.add(item_ped)
        
    db.session.commit()
    
    return jsonify({
        "mensagem": "Pedido finalizado com sucesso!",
        "pedido": novo_pedido.to_dict()
    }), 201