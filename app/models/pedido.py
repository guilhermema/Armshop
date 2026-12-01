from app import db
import json
from datetime import datetime, timezone


def data_utc_sem_fuso():
    return datetime.now(timezone.utc).replace(tzinfo=None)

class Pedido(db.Model):
    __tablename__ = 'pedidos'
    
    id = db.Column(db.Integer, primary_key=True)
    nome_cliente = db.Column(db.String(150), nullable=False)
    cpf = db.Column(db.String(14), nullable=False)
    endereco_entrega = db.Column(db.String(255), nullable=False)
    dados_pagamento = db.Column(db.String(100), nullable=False)
    valor_produtos = db.Column(db.Numeric(10, 2), nullable=False)
    valor_frete = db.Column(db.Numeric(10, 2), nullable=False, default=25.00)
    valor_total = db.Column(db.Numeric(10, 2), nullable=False)
    data_criacao = db.Column(db.DateTime, default=data_utc_sem_fuso)
    status = db.Column(db.String(30), nullable=False, default='Pendente')
    
    itens = db.relationship('ItemPedido', backref='pedido', lazy=True, cascade='all, delete-orphan')
    historico_status = db.relationship(
        'PedidoStatusLog',
        backref='pedido',
        lazy=True,
        cascade='all, delete-orphan',
        order_by='PedidoStatusLog.data_criacao.desc()'
    )

    def to_dict(self):
        return {
            "id": self.id,
            "nome_cliente": self.nome_cliente,
            "cpf": self.cpf,
            "endereco_entrega": self.endereco_entrega,
            "valor_produtos": str(self.valor_produtos),
            "valor_frete": str(self.valor_frete),
            "valor_total": str(self.valor_total),
            "data_criacao": self.data_criacao.strftime('%Y-%m-%d %H:%M:%S'),
            "status": self.status,
            "itens": [item.to_dict() for item in self.itens]
        }

class ItemPedido(db.Model):
    __tablename__ = 'itens_pedido'
    
    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey('pedidos.id'), nullable=False)
    produto_id = db.Column(db.Integer, db.ForeignKey('produtos.id'), nullable=False)
    quantidade = db.Column(db.Integer, nullable=False)
    preco_unitario = db.Column(db.Numeric(10, 2), nullable=False)
    tamanho = db.Column(db.String(20), nullable=False, default='Único')
    cor = db.Column(db.String(30), nullable=False, default='Padrão')
    opcoes_json = db.Column(db.Text, nullable=False, default='{}')
    produto = db.relationship('Produto')

    @property
    def opcoes(self):
        return json.loads(self.opcoes_json or '{}')

    @opcoes.setter
    def opcoes(self, opcoes):
        self.opcoes_json = json.dumps(opcoes or {}, ensure_ascii=False)

    def to_dict(self):
        return {
            "id": self.id,
            "produto_id": self.produto_id,
            "quantidade": self.quantidade,
            "preco_unitario": str(self.preco_unitario),
            "tamanho": self.tamanho,
            "cor": self.cor,
            "opcoes": self.opcoes,
        }


class PedidoStatusLog(db.Model):
    __tablename__ = 'historico_status_pedido'

    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey('pedidos.id'), nullable=False, index=True)
    status_anterior = db.Column(db.String(30), nullable=True)
    status_novo = db.Column(db.String(30), nullable=False)
    administrador = db.Column(db.String(80), nullable=False, default='Sistema')
    data_criacao = db.Column(db.DateTime, nullable=False, default=data_utc_sem_fuso)