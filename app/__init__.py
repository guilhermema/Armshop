import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text

db = SQLAlchemy()

def create_app():
    # Define o diretório raiz do projeto (um nível acima de 'app')
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    
    # Instancia o app apontando corretamente para as pastas na raiz
    app = Flask(__name__,
                static_folder=os.path.join(root_dir, 'static'),
                template_folder=os.path.join(root_dir, 'templates'))
    
    # Configuração do Banco de Dados SQLite
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(root_dir, 'armshop.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = os.environ.get('ARMSHOP_SECRET_KEY', 'armshop-chave-local')
    
    # Configuração da pasta de uploads locais de imagens
    app.config['UPLOAD_FOLDER'] = os.path.join(root_dir, 'static/uploads')
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)

    with app.app_context():
        # Importa os models e rotas
        from app.models.produto import Produto
        from app.models.pedido import Pedido, ItemPedido
        from app.models.usuario import Usuario
        
        from app.routes.produto_routes import produto_bp
        from app.routes.pedido_routes import pedido_bp
        from app.routes.auth_routes import auth_bp
        from app.routes.pagamento_routes import pagamento_bp
        
        app.register_blueprint(produto_bp)
        app.register_blueprint(pedido_bp)
        app.register_blueprint(auth_bp)
        app.register_blueprint(pagamento_bp)
        
        db.create_all()

        # Mantém instalações existentes compatíveis com as novas variações do carrinho.
        colunas_itens = {coluna['name'] for coluna in inspect(db.engine).get_columns('itens_pedido')}
        with db.engine.begin() as conexao:
            if 'tamanho' not in colunas_itens:
                conexao.execute(text("ALTER TABLE itens_pedido ADD COLUMN tamanho VARCHAR(20) NOT NULL DEFAULT 'Único'"))
            if 'cor' not in colunas_itens:
                conexao.execute(text("ALTER TABLE itens_pedido ADD COLUMN cor VARCHAR(30) NOT NULL DEFAULT 'Padrão'"))

    return app