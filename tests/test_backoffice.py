import os
import sqlite3
import tempfile
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO

from PIL import Image

from app import create_app, db
from app.models.administrador import Administrador
from app.models.pedido import ItemPedido, Pedido, PedidoStatusLog
from app.models.produto import Produto


class BackofficeTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app({
            'TESTING': True,
            'SECRET_KEY': 'test-secret',
            'SQLALCHEMY_DATABASE_URI': f"sqlite:///{os.path.join(self.temp_dir.name, 'test.db')}",
            'UPLOAD_FOLDER': os.path.join(self.temp_dir.name, 'uploads'),
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            administrador = Administrador(nome_usuario='operador')
            administrador.definir_senha('senha-segura-123')
            db.session.add(administrador)
            self.produto = Produto(
                nome='Luva de teste',
                descricao='Produto para testes',
                categoria='Geral',
                preco=Decimal('100.00'),
                imagem='luva.png',
                imagem2='luva-2.png',
                imagem3='luva-3.png',
            )
            db.session.add(self.produto)
            db.session.commit()
            self.produto_id = self.produto.id
            self.pedido_id = None

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.engine.dispose()
        self.temp_dir.cleanup()

    def login_admin(self):
        self.client.get('/admin/login')
        with self.client.session_transaction() as browser_session:
            csrf = browser_session['_csrf_token']
        response = self.client.post('/admin/login', data={
            'csrf_token': csrf,
            'nome_usuario': 'operador',
            'senha': 'senha-segura-123',
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        with self.client.session_transaction() as browser_session:
            return browser_session['_csrf_token']

    def create_order(self, status='Pendente'):
        with self.app.app_context():
            pedido = Pedido(
                nome_cliente='Cliente Teste',
                cpf='52998224725',
                endereco_entrega='Rua de Teste, 10',
                dados_pagamento='PIX demonstrativo',
                valor_produtos=Decimal('200.00'),
                valor_frete=Decimal('25.00'),
                valor_total=Decimal('225.00'),
                status=status,
                data_criacao=datetime.now(timezone.utc).replace(tzinfo=None),
            )
            pedido.itens.append(ItemPedido(
                produto_id=self.produto_id,
                quantidade=2,
                preco_unitario=Decimal('100.00'),
                tamanho='Único',
                cor='Padrão',
            ))
            pedido.historico_status.append(PedidoStatusLog(
                status_anterior=None,
                status_novo=status,
                administrador='Sistema',
            ))
            db.session.add(pedido)
            db.session.commit()
            return pedido.id

    @staticmethod
    def image_upload(filename):
        buffer = BytesIO()
        Image.new('RGB', (2, 2), color='red').save(buffer, format='PNG')
        buffer.seek(0)
        return buffer, filename

    def test_admin_pages_require_login(self):
        for path in (
            '/admin/',
            '/admin/produtos',
            '/admin/pedidos',
            '/admin/metricas',
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 302)
                self.assertIn('/admin/login', response.location)
        response = self.client.post('/api/produtos/', data={})
        self.assertEqual(response.status_code, 401)

    def test_admin_login_csrf_and_product_create_and_edit(self):
        self.client.get('/admin/login')
        with self.client.session_transaction() as browser_session:
            csrf = browser_session['_csrf_token']
        response = self.client.post('/admin/login', data={
            'csrf_token': csrf,
            'nome_usuario': 'operador',
            'senha': 'senha-incorreta',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('Usuário ou senha inválidos.'.encode(), response.data)
        response = self.client.post('/admin/login', data={
            'nome_usuario': 'operador',
            'senha': 'senha-segura-123',
        })
        self.assertEqual(response.status_code, 400)
        csrf = self.login_admin()

        payload = {
            'csrf_token': csrf,
            'nome': 'Novo produto',
            'descricao': 'Descrição válida',
            'categorias': ['Boxe', 'MMA'],
            'preco': 'R$ 1.299,90',
            'opcao_nome': ['Tamanho', 'Cor da bandagem'],
            'opcao_valores': ['P, M, G', 'Azul, Vermelha'],
            'imagem1': self.image_upload('um.png'),
            'imagem2': self.image_upload('dois.png'),
            'imagem3': self.image_upload('tres.png'),
        }
        response = self.client.post('/admin/produtos/novo', data=payload, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            produto = Produto.query.filter_by(nome='Novo produto').one()
            produto_id = produto.id
            original_id = produto.id
            self.assertEqual(
                [(opcao.nome, opcao.valores) for opcao in produto.opcoes],
                [('Tamanho', ['P', 'M', 'G']), ('Cor da bandagem', ['Azul', 'Vermelha'])],
            )
            self.assertEqual(produto.categorias, ['Boxe', 'MMA'])
            self.assertEqual(produto.categoria, 'Boxe')
            self.assertEqual(produto.preco, Decimal('1299.90'))
            self.assertTrue(all(os.path.isfile(os.path.join(self.app.config['UPLOAD_FOLDER'], nome)) for nome in (
                produto.imagem, produto.imagem2, produto.imagem3
            )))

        response = self.client.get(f'/admin/produtos/{produto_id}/editar')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Novo produto'.encode(), response.data)
        self.assertIn('Cor da bandagem'.encode(), response.data)
        self.assertIn(b'name="categorias" value="Jiu-Jitsu"', response.data)
        self.assertIn(b'name="categorias" value="MMA" checked', response.data)
        self.assertIn(b'name="categorias" value="Boxe" checked', response.data)
        self.assertIn(b'id="preco" type="text" inputmode="decimal"', response.data)
        response = self.client.post(
            f'/admin/produtos/{produto_id}/editar',
            data={'csrf_token': csrf, 'nome': 'Produto editado', 'descricao': 'Descrição válida',
                  'categorias': ['Boxe', 'MMA'], 'preco': 'R$ 59,90',
                  'opcao_nome': ['Tamanho', 'Cor da bandagem'],
                  'opcao_valores': ['P, M, G', 'Azul, Vermelha']},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            edited = db.session.get(Produto, original_id)
            self.assertEqual(edited.nome, 'Produto editado')
            self.assertEqual(edited.categorias, ['Boxe', 'MMA'])
            self.assertEqual(Produto.query.count(), 2)
            self.assertEqual(len(edited.opcoes), 2)

    def test_custom_options_are_validated_and_saved_with_order(self):
        with self.client.session_transaction() as browser_session:
            browser_session['usuario_id'] = 1
        with self.app.app_context():
            produto = db.session.get(Produto, self.produto_id)
            from app.models.produto import OpcaoProduto
            produto.opcoes.extend([
                OpcaoProduto(nome='Tamanho', valores=['P', 'M', 'G'], ordem=0),
                OpcaoProduto(nome='Cor da faixa', valores=['Azul', 'Roxa'], ordem=1),
            ])
            db.session.commit()
        details = self.client.get(f'/detalhes?id={self.produto_id}')
        self.assertEqual(details.status_code, 200)
        self.assertIn(b'Cor da faixa', details.data)
        self.assertIn(b'data-option-value="Roxa"', details.data)
        self.assertIn(b'class="opcao-valor', details.data)
        self.assertNotIn(b'<select class="opcao-produto', details.data)
        catalog_product = next(
            item for item in self.client.get('/api/produtos/').get_json()
            if item['id'] == self.produto_id
        )
        self.assertEqual(catalog_product['opcoes'][1], {
            'nome': 'Cor da faixa',
            'valores': ['Azul', 'Roxa'],
        })

        payload = {
            'nome_cliente': 'Cliente Teste',
            'cpf': '52998224725',
            'endereco_entrega': 'Rua de Teste',
            'dados_pagamento': 'PIX',
            'itens': [{
                'produto_id': self.produto_id,
                'quantidade': 1,
                'opcoes': {'Tamanho': 'M'},
            }],
        }
        response = self.client.post('/api/pedidos/', json=payload)
        self.assertEqual(response.status_code, 400)

        payload['itens'][0]['opcoes'] = {'Tamanho': 'M', 'Cor da faixa': 'Preta'}
        response = self.client.post('/api/pedidos/', json=payload)
        self.assertEqual(response.status_code, 400)

        payload['itens'][0]['opcoes']['Cor da faixa'] = 'Roxa'
        response = self.client.post('/api/pedidos/', json=payload)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()['pedido']['itens'][0]['opcoes'], payload['itens'][0]['opcoes'])
        with self.app.app_context():
            pedido = db.session.get(Pedido, response.get_json()['pedido']['id'])
            self.assertEqual(pedido.itens[0].opcoes, {'Tamanho': 'M', 'Cor da faixa': 'Roxa'})

    def test_product_sold_out_and_hidden_states_are_independent(self):
        csrf = self.login_admin()
        response = self.client.post(
            f'/admin/produtos/{self.produto_id}/esgotado',
            data={'csrf_token': csrf},
        )
        self.assertEqual(response.status_code, 302)
        catalog = self.client.get('/api/produtos/').get_json()
        self.assertEqual(len(catalog), 1)
        self.assertTrue(catalog[0]['esgotado'])

        response = self.client.post(
            f'/admin/produtos/{self.produto_id}/visibilidade',
            data={'csrf_token': csrf},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get('/api/produtos/').get_json(), [])
        self.assertEqual(self.client.get(f'/api/produtos/{self.produto_id}').status_code, 404)
        with self.app.app_context():
            produto = db.session.get(Produto, self.produto_id)
            self.assertFalse(produto.visivel)
            self.assertTrue(produto.esgotado)

        self.client.post(
            f'/admin/produtos/{self.produto_id}/visibilidade',
            data={'csrf_token': csrf},
        )
        self.assertEqual(len(self.client.get('/api/produtos/').get_json()), 1)

    def test_checkout_rejects_sold_out_or_hidden_product(self):
        with self.client.session_transaction() as browser_session:
            browser_session['usuario_id'] = 1
        payload = {
            'nome_cliente': 'Cliente Teste',
            'cpf': '52998224725',
            'endereco_entrega': 'Rua de Teste',
            'dados_pagamento': 'PIX',
            'itens': [{'produto_id': self.produto_id, 'quantidade': 1}],
        }
        with self.app.app_context():
            produto = db.session.get(Produto, self.produto_id)
            produto.esgotado = True
            db.session.commit()
        response = self.client.post('/api/pedidos/', json=payload)
        self.assertEqual(response.status_code, 400)
        self.assertIn('esgotado', response.get_json()['erro'])

        with self.app.app_context():
            produto = db.session.get(Produto, self.produto_id)
            produto.esgotado = False
            produto.visivel = False
            db.session.commit()
        response = self.client.post('/api/pedidos/', json=payload)
        self.assertEqual(response.status_code, 400)
        self.assertIn('não está disponível', response.get_json()['erro'])

        with self.app.app_context():
            produto = db.session.get(Produto, self.produto_id)
            produto.visivel = True
            db.session.commit()
        response = self.client.post('/api/pedidos/', json=payload)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()['pedido']['status'], 'Pendente')
        with self.app.app_context():
            pedido = db.session.get(Pedido, response.get_json()['pedido']['id'])
            self.assertEqual(len(pedido.historico_status), 1)

    def test_order_search_status_history_label_and_metrics(self):
        csrf = self.login_admin()
        self.pedido_id = self.create_order()
        canceled_id = self.create_order(status='Cancelado')

        response = self.client.get('/admin/pedidos?nome=Cliente%20Teste')
        self.assertEqual(response.status_code, 200)
        self.assertIn(f'#{self.pedido_id}'.encode(), response.data)
        self.assertIn(f'#{canceled_id}'.encode(), response.data)
        response = self.client.get(f'/admin/pedidos?numero={self.pedido_id}')
        self.assertEqual(response.status_code, 200)
        self.assertIn(f'#{self.pedido_id}'.encode(), response.data)
        self.assertNotIn(f'#{canceled_id}'.encode(), response.data)
        hoje = datetime.now(timezone.utc).date().isoformat()
        response = self.client.get(f'/admin/pedidos?data_inicio={hoje}&data_fim={hoje}')
        self.assertEqual(response.status_code, 200)
        self.assertIn(f'#{self.pedido_id}'.encode(), response.data)
        response = self.client.get(f'/admin/pedidos/{self.pedido_id}/etiqueta')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Rua de Teste, 10', response.data)

        response = self.client.post(
            f'/admin/pedidos/{self.pedido_id}/status',
            data={'csrf_token': csrf, 'status': 'Em preparação'},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn('Em preparação'.encode(), response.data)
        with self.app.app_context():
            pedido = db.session.get(Pedido, self.pedido_id)
            self.assertEqual(pedido.status, 'Em preparação')
            self.assertEqual(len(pedido.historico_status), 2)
            self.assertEqual(pedido.historico_status[0].administrador, 'operador')

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        response = self.client.get(f'/admin/metricas?periodo=mensal&ano={now.year}&mes={now.month}')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'<span>Pedidos</span><strong>1</strong>', response.data)
        self.assertIn(b'<span>Itens vendidos</span><strong>2</strong>', response.data)
        self.assertIn(b'R$ 225.00', response.data)
        response = self.client.get(f'/admin/metricas?periodo=anual&ano={now.year}')
        self.assertEqual(response.status_code, 200)

    def test_invalid_upload_is_rejected(self):
        csrf = self.login_admin()
        response = self.client.post('/admin/produtos/novo', data={
            'csrf_token': csrf,
            'nome': 'Arquivo inválido',
            'descricao': 'Teste',
            'categoria': 'Boxe',
            'preco': '10.00',
            'imagem1': (BytesIO(b'not an image'), 'um.png'),
            'imagem2': self.image_upload('dois.png'),
            'imagem3': self.image_upload('tres.png'),
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn('não é uma imagem válida'.encode(), response.data)
        with self.app.app_context():
            self.assertEqual(Produto.query.filter_by(nome='Arquivo inválido').count(), 0)

    def test_category_must_be_one_of_store_categories_and_legacy_general_is_preserved(self):
        csrf = self.login_admin()
        response = self.client.get(f'/admin/produtos/{self.produto_id}/editar')
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(b'value="Geral (categoria antiga)"', response.data)

        payload = {
            'csrf_token': csrf,
            'nome': 'Categoria inválida',
            'descricao': 'Descrição válida',
            'categorias': ['Acessórios'],
            'preco': '49.90',
            'imagem1': self.image_upload('um.png'),
            'imagem2': self.image_upload('dois.png'),
            'imagem3': self.image_upload('tres.png'),
        }
        response = self.client.post('/admin/produtos/novo', data=payload, follow_redirects=True)
        self.assertIn('Selecione uma ou mais categorias disponíveis.'.encode(), response.data)

        with self.app.app_context():
            produto = db.session.get(Produto, self.produto_id)
            produto.categoria = 'Geral'
            db.session.commit()
        response = self.client.get(f'/admin/produtos/{self.produto_id}/editar')
        self.assertIn(b'value="Geral" checked', response.data)
        self.assertIn('Geral (categoria antiga)'.encode(), response.data)

    def test_price_parser_accepts_brazilian_currency_formats(self):
        from app.routes.admin_routes import normalizar_preco

        self.assertEqual(Decimal(normalizar_preco('R$ 1.299,90')), Decimal('1299.90'))
        self.assertEqual(Decimal(normalizar_preco('1299,90')), Decimal('1299.90'))
        self.assertEqual(Decimal(normalizar_preco('1299.90')), Decimal('1299.90'))


class DatabaseMigrationTests(unittest.TestCase):
    def test_existing_database_is_migrated_without_losing_records(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = os.path.join(temp_dir, 'legacy.db')
            connection = sqlite3.connect(database_path)
            connection.executescript("""
                CREATE TABLE produtos (
                    id INTEGER PRIMARY KEY, nome VARCHAR(150) NOT NULL,
                    descricao TEXT NOT NULL, preco NUMERIC(10, 2) NOT NULL,
                    categoria VARCHAR(50) NOT NULL, imagem VARCHAR(255),
                    imagem2 VARCHAR(255), imagem3 VARCHAR(255)
                );
                CREATE TABLE pedidos (
                    id INTEGER PRIMARY KEY, nome_cliente VARCHAR(150) NOT NULL,
                    cpf VARCHAR(14) NOT NULL, endereco_entrega VARCHAR(255) NOT NULL,
                    dados_pagamento VARCHAR(100) NOT NULL, valor_produtos NUMERIC(10, 2) NOT NULL,
                    valor_frete NUMERIC(10, 2) NOT NULL, valor_total NUMERIC(10, 2) NOT NULL,
                    data_criacao DATETIME
                );
                CREATE TABLE itens_pedido (
                    id INTEGER PRIMARY KEY, pedido_id INTEGER NOT NULL,
                    produto_id INTEGER NOT NULL, quantidade INTEGER NOT NULL,
                    preco_unitario NUMERIC(10, 2) NOT NULL,
                    FOREIGN KEY(pedido_id) REFERENCES pedidos(id),
                    FOREIGN KEY(produto_id) REFERENCES produtos(id)
                );
                INSERT INTO produtos VALUES
                    (1, 'Produto legado', 'Descrição', 10.00, 'Geral', 'a.png', 'b.png', 'c.png');
                INSERT INTO pedidos VALUES
                    (1, 'Cliente legado', '52998224725', 'Rua antiga', 'PIX', 10.00, 25.00, 35.00, '2026-01-02 12:00:00');
                INSERT INTO itens_pedido VALUES (1, 1, 1, 1, 10.00);
            """)
            connection.commit()
            connection.close()

            app = create_app({
                'TESTING': True,
                'SECRET_KEY': 'migration-test-secret',
                'SQLALCHEMY_DATABASE_URI': f'sqlite:///{database_path}',
                'UPLOAD_FOLDER': os.path.join(temp_dir, 'uploads'),
            })
            with app.app_context():
                produto = db.session.get(Produto, 1)
                pedido = db.session.get(Pedido, 1)
                self.assertEqual(produto.nome, 'Produto legado')
                self.assertTrue(produto.visivel)
                self.assertFalse(produto.esgotado)
                self.assertEqual(pedido.status, 'Pendente')
                self.assertEqual(len(pedido.historico_status), 1)
                self.assertEqual(pedido.itens[0].tamanho, 'Único')
                db.session.remove()
                db.engine.dispose()


if __name__ == '__main__':
    unittest.main()
