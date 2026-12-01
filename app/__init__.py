import os
import secrets
import hmac
import click
from getpass import getpass
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text
from werkzeug.exceptions import BadRequest

db = SQLAlchemy()

def create_app(test_config=None):
    # Define o diretório raiz do projeto (um nível acima de 'app')
    root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    
    # Instancia o app apontando corretamente para as pastas na raiz
    app = Flask(__name__,
                static_folder=os.path.join(root_dir, 'static'),
                template_folder=os.path.join(root_dir, 'templates'))
    
    # Configuração do Banco de Dados SQLite
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(root_dir, 'armshop.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['SESSION_COOKIE_SECURE'] = os.environ.get('ARMSHOP_HTTPS', '').lower() == 'true'
    app.config['UPLOAD_FOLDER'] = os.path.join(root_dir, 'static/uploads')
    if test_config:
        app.config.update(test_config)
    if not app.config.get('SECRET_KEY'):
        instance_dir = os.path.join(root_dir, 'instance')
        os.makedirs(instance_dir, exist_ok=True)
        key_path = os.path.join(instance_dir, 'secret_key')
        if os.path.exists(key_path):
            with open(key_path, encoding='utf-8') as key_file:
                app.config['SECRET_KEY'] = key_file.read().strip()
        else:
            app.config['SECRET_KEY'] = secrets.token_hex(32)
            with open(key_path, 'w', encoding='utf-8') as key_file:
                key_file.write(app.config['SECRET_KEY'])
            if os.name == 'posix':
                os.chmod(key_path, 0o600)
    
    # Configuração da pasta de uploads locais de imagens
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    db.init_app(app)

    with app.app_context():
        # Importa os models e rotas
        from app.models.produto import Produto
        from app.models.pedido import Pedido, ItemPedido
        from app.models.usuario import Usuario
        from app.models.administrador import Administrador
        from app.models.pedido import PedidoStatusLog
        
        from app.routes.produto_routes import produto_bp
        from app.routes.pedido_routes import pedido_bp
        from app.routes.auth_routes import auth_bp
        from app.routes.pagamento_routes import pagamento_bp
        from app.routes.admin_routes import admin_bp
        
        app.register_blueprint(produto_bp)
        app.register_blueprint(pedido_bp)
        app.register_blueprint(auth_bp)
        app.register_blueprint(pagamento_bp)
        app.register_blueprint(admin_bp)
        
        db.create_all()

        # Add new fields without resetting existing products, orders, or users.
        migracoes = {
            'itens_pedido': {
                'tamanho': "ALTER TABLE itens_pedido ADD COLUMN tamanho VARCHAR(20) NOT NULL DEFAULT 'Único'",
                'cor': "ALTER TABLE itens_pedido ADD COLUMN cor VARCHAR(30) NOT NULL DEFAULT 'Padrão'",
                'opcoes_json': "ALTER TABLE itens_pedido ADD COLUMN opcoes_json TEXT NOT NULL DEFAULT '{}'",
            },
            'produtos': {
                'visivel': 'ALTER TABLE produtos ADD COLUMN visivel BOOLEAN NOT NULL DEFAULT 1',
                'esgotado': 'ALTER TABLE produtos ADD COLUMN esgotado BOOLEAN NOT NULL DEFAULT 0',
                'categorias_json': 'ALTER TABLE produtos ADD COLUMN categorias_json TEXT',
            },
            'pedidos': {
                'status': "ALTER TABLE pedidos ADD COLUMN status VARCHAR(30) NOT NULL DEFAULT 'Pendente'",
            },
        }
        with db.engine.begin() as conexao:
            inspector = inspect(db.engine)
            for tabela, colunas in migracoes.items():
                existentes = {coluna['name'] for coluna in inspector.get_columns(tabela)}
                for coluna, sql in colunas.items():
                    if coluna not in existentes:
                        conexao.execute(text(sql))

            # Existing orders receive an initial log entry after the log table is created.
            conexao.execute(text("""
                UPDATE pedidos SET data_criacao = CURRENT_TIMESTAMP
                WHERE data_criacao IS NULL
            """))
            conexao.execute(text("""
                INSERT INTO historico_status_pedido
                    (pedido_id, status_anterior, status_novo, administrador, data_criacao)
                SELECT p.id, NULL, p.status, 'Migração', COALESCE(p.data_criacao, CURRENT_TIMESTAMP)
                FROM pedidos p
                WHERE NOT EXISTS (
                    SELECT 1 FROM historico_status_pedido h WHERE h.pedido_id = p.id
                )
            """))

    @app.context_processor
    def inject_csrf_token():
        from flask import session

        def csrf_token():
            token = session.get('_csrf_token')
            if not token:
                token = secrets.token_urlsafe(32)
                session['_csrf_token'] = token
            return token

        return {'csrf_token': csrf_token}

    @app.before_request
    def protect_admin_posts():
        from flask import request, session

        if request.path.startswith('/admin/') and request.method == 'POST':
            expected = session.get('_csrf_token', '')
            supplied = request.form.get('csrf_token', '')
            if not expected or not hmac.compare_digest(expected, supplied):
                raise BadRequest('Token de segurança inválido. Atualize a página e tente novamente.')

    @app.after_request
    def prevent_admin_page_caching(response):
        from flask import request

        if request.path.startswith('/admin'):
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.cli.command('create-admin')
    def create_admin():
        """Create or update a back-office administrator."""
        from app.models.administrador import Administrador

        nome_usuario = click.prompt('Nome de usuário').strip()
        if not nome_usuario:
            raise click.ClickException('O nome de usuário é obrigatório.')
        senha = getpass('Senha (mínimo 8 caracteres): ')
        confirmacao = getpass('Confirme a senha: ')
        if len(senha) < 8:
            raise click.ClickException('A senha deve ter pelo menos 8 caracteres.')
        if senha != confirmacao:
            raise click.ClickException('As senhas não conferem.')
        with app.app_context():
            administrador = Administrador.query.filter_by(nome_usuario=nome_usuario).first()
            if administrador is None:
                administrador = Administrador(nome_usuario=nome_usuario)
            administrador.definir_senha(senha)
            db.session.add(administrador)
            db.session.commit()
        click.echo(f'Administrador "{nome_usuario}" salvo com sucesso.')

    return app