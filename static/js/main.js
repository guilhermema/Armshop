document.addEventListener('DOMContentLoaded', () => {
    carregarProdutos();
    atualizarContadorCarrinho(); // Atualiza o contador ao carregar a página

    const inputBusca = document.getElementById('input-busca');
    if (inputBusca) {
        inputBusca.addEventListener('input', (e) => {
            const termo = e.target.value;
            buscarProdutos(termo);
        });
    }
});

function carregarProdutos() {
    fetch('/api/produtos/')
        .then(response => response.json())
        .then(produtos => {
            renderizarProdutos(produtos);
        })
        .catch(error => console.error('Erro ao carregar produtos:', error));
}

function buscarProdutos(termo) {
    fetch(`/api/produtos/busca?q=${encodeURIComponent(termo)}`)
        .then(response => response.json())
        .then(produtos => {
            renderizarProdutos(produtos);
        })
        .catch(error => console.error('Erro na busca:', error));
}

function filtrarCategoria(categoria) {
    fetch('/api/produtos/')
        .then(response => response.json())
        .then(produtos => {
            const filtrados = produtos.filter(p =>
                (p.categorias || [p.categoria]).some(item => item.toLowerCase() === categoria.toLowerCase())
            );
            renderizarProdutos(filtrados);
        });
}

function renderizarProdutos(produtos) {
    const grid = document.getElementById('produtos-grid');
    if (!grid) return;

    if (produtos.length === 0) {
        grid.innerHTML = `<p class="text-zinc-500 text-sm col-span-full text-center py-10">Nenhum produto encontrado.</p>`;
        return;
    }

    grid.innerHTML = produtos.map(produto => `
        <div class="bg-cardbg border border-zinc-800 rounded-xl overflow-hidden flex flex-col group">
            <!-- Clicar na imagem ou título leva à página de detalhes -->
            <div onclick="window.location.href='/detalhes?id=${produto.id}'" class="h-64 bg-zinc-900 relative overflow-hidden cursor-pointer">
                <img src="${produto.imagem ? `/static/uploads/${encodeURIComponent(produto.imagem)}` : 'https://images.unsplash.com/photo-1584035974246-0b1a03009405?q=80&w=600&auto=format&fit=crop'}" alt="${escaparHtml(produto.nome)}" class="w-full h-full object-cover group-hover:scale-105 transition duration-500">
                <span class="absolute top-3 left-3 bg-zinc-900/90 border border-zinc-800 text-[10px] font-bold px-2.5 py-1 uppercase rounded text-zinc-300">${escaparHtml((produto.categorias || [produto.categoria || 'Geral']).join(' · '))}</span>
            </div>
            <div class="p-5 flex flex-col flex-grow justify-between">
                <div>
                    <h3 onclick="window.location.href='/detalhes?id=${produto.id}'" class="font-bold text-white uppercase italic text-base mb-1 cursor-pointer hover:text-red-500 transition">${escaparHtml(produto.nome)}</h3>
                    <p class="text-xs text-zinc-400 line-clamp-2 mb-4">${escaparHtml(produto.descricao)}</p>
                </div>
                <div class="flex items-center justify-between pt-4 border-t border-zinc-800/80">
                    <span class="text-lg font-black text-white">R$ ${parseFloat(produto.preco).toFixed(2)}</span>
                    ${produto.esgotado ? '<span class="text-amber-400 text-xs font-bold uppercase">Esgotado</span>' : `<button onclick="window.location.href='/detalhes?id=${produto.id}'" class="bg-red-600 hover:bg-red-700 text-white px-4 py-2 rounded text-xs font-bold uppercase transition">
                        Comprar
                    </button>`}
                </div>
            </div>
        </div>
    `).join('');
}

function escaparHtml(valor) {
    return String(valor ?? '').replace(/[&<>"']/g, caractere => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    })[caractere]);
}

function adicionarAoCarrinho(produtoId) {
    let carrinho = JSON.parse(localStorage.getItem('carrinho_armshop')) || [];
    const tamanho = 'Único';
    const cor = 'Padrão';
    let itemExistente = carrinho.find(item =>
        item.produto_id === produtoId &&
        (item.tamanho || 'Único') === tamanho &&
        (item.cor || 'Padrão') === cor
    );
    
    if (itemExistente) {
        itemExistente.quantidade += 1;
    } else {
        carrinho.push({ produto_id: produtoId, quantidade: 1, tamanho, cor });
    }
    
    localStorage.setItem('carrinho_armshop', JSON.stringify(carrinho));
    atualizarContadorCarrinho();
    alert('Produto adicionado ao carrinho!');
}

function atualizarContadorCarrinho() {
    let carrinho = JSON.parse(localStorage.getItem('carrinho_armshop')) || [];
    let totalItens = carrinho.reduce((sum, item) => sum + item.quantidade, 0);
    const contador = document.getElementById('cart-counter');
    if (contador) {
        contador.innerText = totalItens;
    }

function focarBusca() {
    const inputBusca = document.getElementById('searchInput');
    if (inputBusca) {
        inputBusca.scrollIntoView({ behavior: 'smooth', block: 'center' });
        inputBusca.focus();
    }
}
}