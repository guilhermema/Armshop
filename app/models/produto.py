from app import db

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

    def to_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "descricao": self.descricao,
            "preco": str(self.preco),
            "categoria": self.categoria,
            "imagem": self.imagem,
            "imagem2": self.imagem2,
            "imagem3": self.imagem3
        }