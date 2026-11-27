from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from app import db
from app.models.usuario import Usuario

auth_bp = Blueprint('auth_bp', __name__)


@auth_bp.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip().lower()
        senha = request.form.get('senha', '')
        confirmar_senha = request.form.get('confirmar_senha', '')

        if not nome or not email or len(senha) < 6:
            flash('Preencha os campos e use uma senha com pelo menos 6 caracteres.', 'error')
        elif senha != confirmar_senha:
            flash('As senhas não conferem.', 'error')
        elif request.form.get('termos') != 'on':
            flash('Você precisa aceitar os termos de uso.', 'error')
        elif Usuario.query.filter_by(email=email).first():
            flash('Este e-mail já está cadastrado.', 'error')
        else:
            usuario = Usuario(nome=nome, email=email, termos_aceitos=True)
            usuario.definir_senha(senha)
            db.session.add(usuario)
            db.session.commit()
            session['usuario_id'] = usuario.id
            session['usuario_nome'] = usuario.nome
            flash('Conta criada com sucesso.', 'success')
            return redirect(url_for('produto_bp.pagina_index'))

    return render_template('cadastro.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    proxima = request.args.get('next') or request.form.get('next') or url_for('produto_bp.pagina_index')
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        usuario = Usuario.query.filter_by(email=email).first()
        if not usuario or not usuario.verificar_senha(request.form.get('senha', '')):
            flash('E-mail ou senha inválidos.', 'error')
        else:
            session.clear()
            session['usuario_id'] = usuario.id
            session['usuario_nome'] = usuario.nome
            return redirect(proxima)
    return render_template('login.html', next=proxima)


@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('produto_bp.pagina_index'))


@auth_bp.route('/termos')
def termos():
    return render_template('termos.html')
