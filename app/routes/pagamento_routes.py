from decimal import Decimal
from flask import Blueprint, jsonify, render_template, session
from app.models.produto import Produto

pagamento_bp = Blueprint('pagamento_bp', __name__)


@pagamento_bp.route('/pagamento')
def pagina_pagamento():
    if not session.get('usuario_id'):
        return render_template('login.html', next='/pagamento')
    return render_template('pagamento.html')


@pagamento_bp.route('/api/pagamento/pix', methods=['POST'])
def gerar_pix():
    if not session.get('usuario_id'):
        return jsonify({'erro': 'Faça login para gerar o PIX.'}), 401
    return jsonify({
        'tipo': 'demonstracao',
        'mensagem': 'PIX demonstrativo gerado para o trabalho acadêmico.',
        'codigo': '00020126580014BR.GOV.BCB.PIX0136armshop-demo-nao-cobravel',
    })
