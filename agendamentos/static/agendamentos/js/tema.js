// Gerenciar Tema Escuro/Claro
document.addEventListener('DOMContentLoaded', function() {
    // Verificar tema salvo no localStorage
    const temaAtual = localStorage.getItem('tema') || 'light';
    aplicarTema(temaAtual);
    
    // Criar botão de toggle se não existir
    criarBotaoTema();
});

function aplicarTema(tema) {
    if (tema === 'dark') {
        document.body.classList.add('dark-theme');
        localStorage.setItem('tema', 'dark');
        atualizarBotaoTema('🌙');
    } else {
        document.body.classList.remove('dark-theme');
        localStorage.setItem('tema', 'light');
        atualizarBotaoTema('☀️');
    }
}

function alternarTema() {
    const temaAtual = localStorage.getItem('tema') || 'light';
    const novoTema = temaAtual === 'light' ? 'dark' : 'light';
    aplicarTema(novoTema);
}

function atualizarBotaoTema(emoji) {
    const botao = document.getElementById('btnTemaToggle');
    if (botao) {
        botao.textContent = emoji;
    }
}

function criarBotaoTema() {
    // Procurar pelo user-info navbar (apenas se ainda não existe)
    const userInfo = document.querySelector('.user-info');
    if (userInfo && !document.getElementById('btnTemaToggle')) {
        const botao = document.createElement('button');
        botao.id = 'btnTemaToggle';
        botao.className = 'btn-theme-toggle';
        botao.type = 'button';
        botao.title = 'Alternar tema claro/escuro';
        botao.textContent = localStorage.getItem('tema') === 'dark' ? '🌙' : '☀️';
        botao.addEventListener('click', function(e) {
            e.preventDefault();
            alternarTema();
        });
        
        // Inserir antes do botão de perfil ou logout
        const btnPerfil = userInfo.querySelector('.btn-perfil');
        if (btnPerfil) {
            btnPerfil.parentElement.insertBefore(botao, btnPerfil);
        } else {
            userInfo.insertBefore(botao, userInfo.lastChild);
        }
    }
}
