from app import db
from datetime import datetime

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
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)
    
    itens = db.relationship('ItemPedido', backref='pedido', lazy=True, cascade='all, delete-orphan')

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

    def to_dict(self):
        return {
            "id": self.id,
            "produto_id": self.produto_id,
            "quantidade": self.quantidade,
            "preco_unitario": str(self.preco_unitario),
            "tamanho": self.tamanho,
            "cor": self.cor
        }