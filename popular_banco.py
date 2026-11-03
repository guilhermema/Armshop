import os
from app import create_app, db
from app.models.produto import Produto

app = create_app()

with app.app_context():
    # Remove todos os produtos anteriores e recria a tabela limpa
    db.drop_all()
    db.create_all()

    produtos_iniciais = [
        Produto(
            nome="Kimono ArmShop Competition",
            descricao="Kimono trançado de alta resistência, ideal para competições de Jiu-Jitsu. Acompanha faixa.",
            preco=380.00,
            categoria="Jiu-Jitsu",
            imagem="kimono.png",
            imagem2="kimono2.png",
            imagem3="kimono3.png"
        ),
        Produto(
            nome="Rash Guard ArmShop Fighter DNA - Deus Perdoa",
            descricao="Rash Guard de alta compressão com proteção UV, edição especial Deus Perdoa, mas o Jiu-Jitsu não!",
            preco=149.90,
            categoria="Jiu-Jitsu",
            imagem="rashguardarmshop.png",
            imagem2="rashguardarmshop2.png",
            imagem3="rashguardarmshop3.png"
        ),
        Produto(
            nome="Rash Guard ArmShop Fighter DNA - Performance Extrema",
            descricao="Rash Guard de alta compressão com proteção UV, edição especial Performance Extrema.",
            preco=149.90,
            categoria="Jiu-Jitsu",
            imagem="rashguardarmshop2.png",
            imagem2="rashguardarmshop.png",
            imagem3="rashguardarmshop3.png"
        ),
        Produto(
            nome="Rash Guard ArmShop Fighter DNA - O Escolhido",
            descricao="Rash Guard de alta compressão com proteção UV, edição especial O Escolhido não tem escolha.",
            preco=149.90,
            categoria="Jiu-Jitsu",
            imagem="rashguardarmshop3.png",
            imagem2="rashguardarmshop.png",
            imagem3="rashguardarmshop2.png"
        ),
        Produto(
            nome="Luva de MMA Oficial Open Palm",
            descricao="Luva de combate aberta em couro sintético de alta durabilidade para treinos e lutas.",
            preco=199.90,
            categoria="MMA",
            imagem="luvamma.png",
            imagem2="luvamma2.png",
            imagem3="luvamma3.png"
        ),
        Produto(
            nome="Luva de Boxe ArmShop Strike 14oz",
            descricao="Luva de boxe profissional com excelente absorção de impacto para sparring e sacos.",
            preco=249.90,
            categoria="Boxe",
            imagem="luvabox.png",
            imagem2="luvabox2.png",
            imagem3="luvabox3.png"
        ),
        Produto(
            nome="Protetor Bucal Moldável Pro",
            descricao="Protetor bucal térmico moldável com estojo, essencial para todas as modalidades.",
            preco=39.90,
            categoria="Geral",
            imagem="protetor.png",
            imagem2="protetor2.png",
            imagem3="protetor3.png"
        ),
        Produto(
            nome="Caneleira Muay Thai Strike Pro",
            descricao="Caneleira anatômica em couro sintético com dupla camada de espuma injetada.",
            preco=179.90,
            categoria="Boxe",
            imagem="caneleira.png",
            imagem2="caneleira2.png",
            imagem3="caneleira3.png"
        ),
        Produto(
            nome="Bermuda Vale-Tudo No-Gi ArmShop",
            descricao="Bermuda com elastano e cordão de ajuste interno, liberdade total de movimentos.",
            preco=129.90,
            categoria="MMA",
            imagem="bermudavaletudo.png",
            imagem2="bermudavaletudo2.png",
            imagem3="bermudavaletudo3.png"
        ),
        Produto(
            nome="Faixa Profissional de Jiu-Jitsu",
            descricao="Faixa com enchimento rígido, ponteira preta com alta durabilidade e costuras firmes. Disponível em várias cores.",
            preco=69.90,
            categoria="Jiu-Jitsu",
            imagem="faixa.png",
            imagem2="faixa2.png",
            imagem3="faixa3.png"
        ),
        Produto(
            nome="Shorts de Boxe Classic Gold",
            descricao="Shorts tradicional em cetim leve com cós elástico largo para maior conforto.",
            preco=119.90,
            categoria="Boxe",
            imagem="calcaoboxing.png",
            imagem2="calcaoboxing2.png",
            imagem3="calcaoboxing3.png"
        ),
        Produto(
            nome="Joelheira Elástica de Compressão",
            descricao="Suporte e proteção articular para treinos intensos de solo e quedas.",
            preco=49.90,
            categoria="Geral",
            imagem="joelheira.png",
            imagem2="joelheira2.png",
            imagem3="joelheira3.png"
        )
    ]

    db.session.add_all(produtos_iniciais)
    db.session.commit()
    print("✅ 12 produtos cadastrados com sucesso no banco de dados com suas respectivas imagens!")