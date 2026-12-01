from flask import Blueprint, request, jsonify, session
from decimal import Decimal
from app import db
from app.models.pedido import Pedido, ItemPedido, PedidoStatusLog
from app.models.produto import Produto
from app.services.validador import validar_cpf

pedido_bp = Blueprint('pedido_bp', __name__)

def produto_requer_tamanho(produto):
    return (
        bool(set(produto.categorias) & {'Jiu-Jitsu', 'MMA', 'Boxe'})
        or 'Kimono' in produto.nome
        or 'Rash Guard' in produto.nome
        or 'Bermuda' in produto.nome
        or 'Shorts' in produto.nome
        or 'Joelheira' in produto.nome
    )

@pedido_bp.route('/api/pedidos/', methods=['POST'])
def finalizar_pedido():
    if not session.get('usuario_id'):
        return jsonify({"erro": "Faça login para finalizar o pedido."}), 401
    dados = request.get_json()
    
    if not dados:
        return jsonify({"erro": "Dados inválidos."}), 400
        
    nome_cliente = dados.get('nome_cliente')
    cpf = dados.get('cpf')
    endereco_entrega = dados.get('endereco_entrega')
    dados_pagamento = dados.get('dados_pagamento')
    itens = dados.get('itens', []) # Lista com múltiplos itens/quantidades
    
    if (
        not isinstance(nome_cliente, str) or not nome_cliente.strip()
        or not isinstance(cpf, str) or not cpf.strip()
        or not isinstance(endereco_entrega, str) or not endereco_entrega.strip()
        or not isinstance(dados_pagamento, str) or not dados_pagamento.strip()
        or not isinstance(itens, list) or not itens
    ):
        return jsonify({"erro": "Preencha todos os campos obrigatórios e adicione itens ao carrinho."}), 400
        
    # Validação do CPF
    if not validar_cpf(cpf):
        return jsonify({"erro": "CPF inválido. Verifique os números digitados."}), 400
        
    valor_produtos = Decimal('0.00')
    itens_para_salvar = []
    
    for item in itens:
        if not isinstance(item, dict):
            return jsonify({"erro": "Cada item do carrinho deve ser um objeto válido."}), 400

        produto_id = item.get('produto_id')
        if isinstance(produto_id, bool) or not isinstance(produto_id, int) or produto_id <= 0:
            return jsonify({"erro": "O ID do produto deve ser um número inteiro positivo."}), 400

        produto = db.session.get(Produto, produto_id)
        if not produto:
            return jsonify({"erro": f"Produto ID {produto_id} não encontrado."}), 404
        if not produto.visivel:
            return jsonify({"erro": f"O produto '{produto.nome}' não está disponível no catálogo."}), 400
        if produto.esgotado:
            return jsonify({"erro": f"O produto '{produto.nome}' está esgotado."}), 400

        opcoes_item = item.get('opcoes', {})
        if not isinstance(opcoes_item, dict):
            return jsonify({"erro": "As opções selecionadas para o produto são inválidas."}), 400
        nomes_opcoes = {opcao.nome: opcao.valores for opcao in produto.opcoes}
        if nomes_opcoes:
            if set(opcoes_item) != set(nomes_opcoes):
                return jsonify({"erro": f"Selecione todas as opções de '{produto.nome}'."}), 400
            for nome_opcao, valores_validos in nomes_opcoes.items():
                valor = opcoes_item.get(nome_opcao)
                if not isinstance(valor, str) or valor not in valores_validos:
                    return jsonify({
                        "erro": f"Selecione um valor válido para '{nome_opcao}' do produto '{produto.nome}'."
                    }), 400
        elif opcoes_item:
            return jsonify({"erro": f"Este produto não possui opções configuráveis."}), 400

        tamanho = item.get('tamanho', 'Único')
        cor = item.get('cor', 'Padrão')
        if nomes_opcoes:
            for nome_opcao, valor in opcoes_item.items():
                if nome_opcao.casefold() in {'tamanho', 'size'}:
                    tamanho = valor
                elif nome_opcao.casefold() in {'cor', 'color'}:
                    cor = valor
        if not nomes_opcoes and produto_requer_tamanho(produto) and (not tamanho or tamanho == 'Único'):
            return jsonify({
                "erro": f"Selecione um tamanho para o produto '{produto.nome}'."
            }), 400
            
        qtd = item.get('quantidade')
        if isinstance(qtd, bool) or not isinstance(qtd, int) or qtd <= 0:
            return jsonify({"erro": "A quantidade de itens deve ser maior que zero."}), 400
            
        subtotal = produto.preco * qtd
        valor_produtos += subtotal
        
        itens_para_salvar.append(ItemPedido(
            produto_id=produto.id,
            quantidade=qtd,
            preco_unitario=produto.preco,
            tamanho=tamanho or 'Único',
            cor=cor or 'Padrão',
            opcoes=opcoes_item,
        ))
        
    # Frete fixo definido para o e-commerce
    valor_frete = Decimal('25.00')
    valor_total = valor_produtos + valor_frete
    
    # Cria e salva o pedido no banco relacional SQLite
    novo_pedido = Pedido(
        nome_cliente=nome_cliente,
        cpf=cpf,
        endereco_entrega=endereco_entrega,
        dados_pagamento=dados_pagamento.strip(),
        valor_produtos=valor_produtos,
        valor_frete=valor_frete,
        valor_total=valor_total
    )
    
    db.session.add(novo_pedido)
    for item_ped in itens_para_salvar:
        novo_pedido.itens.append(item_ped)
    novo_pedido.historico_status.append(PedidoStatusLog(
        status_anterior=None,
        status_novo='Pendente',
        administrador='Sistema',
    ))
    db.session.commit()
    
    return jsonify({
        "mensagem": "Pedido finalizado com sucesso!",
        "pedido": novo_pedido.to_dict()
    }), 201