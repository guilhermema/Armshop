from app import db
import json

class Produto(db.Model):
    __tablename__ = 'produtos'

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(150), nullable=False)
    descricao = db.Column(db.Text, nullable=False)
    preco = db.Column(db.Numeric(10, 2), nullable=False)
    categoria = db.Column(db.String(50), nullable=False)

    imagem = db.Column(db.String(255), nullable=True)
    imagem2 = db.Column(db.String(255), nullable=True)
    imagem3 = db.Column(db.String(255), nullable=True)
    visivel = db.Column(db.Boolean, nullable=False, default=True)
    esgotado = db.Column(db.Boolean, nullable=False, default=False)
    categorias_json = db.Column(db.Text, nullable=True)
    opcoes = db.relationship(
        'OpcaoProduto',
        backref='produto',
        lazy=True,
        cascade='all, delete-orphan',
        order_by='OpcaoProduto.ordem',
    )

    def to_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "descricao": self.descricao,
            "preco": str(self.preco),
            "categoria": self.categoria,
            "categorias": self.categorias,
            "imagem": self.imagem,
            "imagem2": self.imagem2,
            "imagem3": self.imagem3,
            "visivel": self.visivel,
            "esgotado": self.esgotado,
            "opcoes": [
                {'nome': opcao.nome, 'valores': opcao.valores}
                for opcao in self.opcoes
            ],
        }

    @property
    def categorias(self):
        if self.categorias_json:
            return json.loads(self.categorias_json)
        return [self.categoria] if self.categoria else []

    @categorias.setter
    def categorias(self, categorias):
        categorias = list(dict.fromkeys(categorias or []))
        self.categorias_json = json.dumps(categorias, ensure_ascii=False) if categorias else None
        if categorias:
            self.categoria = categorias[0]


class OpcaoProduto(db.Model):
    __tablename__ = 'opcoes_produto'

    id = db.Column(db.Integer, primary_key=True)
    produto_id = db.Column(db.Integer, db.ForeignKey('produtos.id'), nullable=False, index=True)
    nome = db.Column(db.String(50), nullable=False)
    valores_json = db.Column(db.Text, nullable=False)
    ordem = db.Column(db.Integer, nullable=False, default=0)

    @property
    def valores(self):
        return json.loads(self.valores_json)

    @valores.setter
    def valores(self, valores):
        self.valores_json = json.dumps(valores, ensure_ascii=False)