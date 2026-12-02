document.addEventListener('DOMContentLoaded', () => {
    let perfilAtual = 'cidadao'; // 'cidadao' ou 'admin'
    let modoCadastro = false;    // false = Login | true = Cadastro

    // Botões de perfil e formulário
    const btnCidadao = document.getElementById('btnCidadao');
    const btnAdmin = document.getElementById('btnAdmin');
    const subtitulo = document.getElementById('subtitulo');
    const btnEntrar = document.getElementById('btnEntrar');
    const linkCadastro = document.getElementById('linkCadastro');
    const loginForm = document.getElementById('loginForm');

    // Grupos de campos (divs)
    const campoNome = document.getElementById('campoNome');
    const campoCPF = document.getElementById('campoCPF');
    const campoCNPJ = document.getElementById('campoCNPJ');
    const campoNomeLocal = document.getElementById('campoNomeLocal');
    const campoEndereco = document.getElementById('campoEndereco');

    // Labels e Inputs
    const lblNome = document.getElementById('lblNome');
    const inputNome = document.getElementById('nome');
    const inputCPF = document.getElementById('cpf');
    const lblUsuario = document.getElementById('lblUsuario');
    const inputUsuario = document.getElementById('usuario');
    const inputCNPJ = document.getElementById('cnpj');
    const inputNomeLocal = document.getElementById('nomeLocal');
    const inputEndereco = document.getElementById('endereco');
    const inputSenha = document.getElementById('senha');

    // Função central que atualiza toda a tela conforme perfil e modo
    function atualizarInterface() {
        // 1. Atualiza estado visual dos botões de perfil
        if (perfilAtual === 'cidadao') {
            btnCidadao.classList.add('active');
            btnCidadao.setAttribute('aria-pressed', 'true');
            btnAdmin.classList.remove('active');
            btnAdmin.setAttribute('aria-pressed', 'false');
        } else {
            btnAdmin.classList.add('active');
            btnAdmin.setAttribute('aria-pressed', 'true');
            btnCidadao.classList.remove('active');
            btnCidadao.setAttribute('aria-pressed', 'false');
        }

        // 2. Reseta visibilidade e obrigatoriedade dos campos extras
        campoNome.classList.add('hidden');
        inputNome.required = false;

        campoCPF.classList.add('hidden');
        inputCPF.required = false;

        campoCNPJ.classList.add('hidden');
        inputCNPJ.required = false;

        campoNomeLocal.classList.add('hidden');
        inputNomeLocal.required = false;

        campoEndereco.classList.add('hidden');
        inputEndereco.required = false;

        // 3. Configura os campos para cada combinação
        if (!modoCadastro && perfilAtual === 'cidadao') {
            // LOGIN CIDADÃO
            subtitulo.textContent = 'Selecione o seu perfil para acessar ao sistema';
            lblUsuario.textContent = 'CPF ou E-mail do Cidadão:';
            inputUsuario.placeholder = 'Digite seu CPF ou e-mail';
            inputSenha.autocomplete = 'current-password';
            btnEntrar.textContent = 'Entrar no Sistema';
            linkCadastro.textContent = 'Não tem conta? Cadastre-se como Cidadão';

        } else if (!modoCadastro && perfilAtual === 'admin') {
            // LOGIN ADMIN
            subtitulo.textContent = 'Acesso restrito aos gestores de Pontos de Coleta';
            lblUsuario.textContent = 'E-mail do Administrador:';
            inputUsuario.placeholder = 'Digite seu e-mail corporativo';
            campoCNPJ.classList.remove('hidden');
            inputCNPJ.required = true;
            inputSenha.autocomplete = 'current-password';
            btnEntrar.textContent = 'Entrar como Administrador';
            linkCadastro.textContent = 'Não tem conta? Cadastre um Ponto de Coleta';

        } else if (modoCadastro && perfilAtual === 'cidadao') {
            // CADASTRO CIDADÃO
            subtitulo.textContent = 'Crie sua conta para acumular pontos reciclando';
            campoNome.classList.remove('hidden');
            lblNome.textContent = 'Nome Completo do Cidadão:';
            inputNome.required = true;

            campoCPF.classList.remove('hidden');
            inputCPF.required = true;

            lblUsuario.textContent = 'E-mail de Cadastro:';
            inputUsuario.placeholder = 'seuemail@exemplo.com';
            inputSenha.autocomplete = 'new-password';
            btnEntrar.textContent = 'Concluir Cadastro de Cidadão';
            linkCadastro.textContent = 'Já possui conta? Voltar para o Login';

        } else if (modoCadastro && perfilAtual === 'admin') {
            // CADASTRO ADMIN + PONTO DE COLETA
            subtitulo.textContent = 'Cadastre um novo Ecoponto e seu Administrador';
            campoNome.classList.remove('hidden');
            lblNome.textContent = 'Nome do Administrador Responsável:';
            inputNome.required = true;

            lblUsuario.textContent = 'E-mail do Administrador:';
            inputUsuario.placeholder = 'admin@ecoponto.com.br';

            campoCNPJ.classList.remove('hidden');
            inputCNPJ.required = true;

            campoNomeLocal.classList.remove('hidden');
            inputNomeLocal.required = true;

            campoEndereco.classList.remove('hidden');
            inputEndereco.required = true;

            inputSenha.autocomplete = 'new-password';
            btnEntrar.textContent = 'Cadastrar Ponto de Coleta';
            linkCadastro.textContent = 'Já possui acesso? Voltar para o Login';
        }
    }

    // Eventos de clique nos botões de perfil
    btnCidadao.addEventListener('click', () => {
        perfilAtual = 'cidadao';
        atualizarInterface();
    });

    btnAdmin.addEventListener('click', () => {
        perfilAtual = 'admin';
        atualizarInterface();
    });

    // Evento de clique no link do rodapé (alterna Login <-> Cadastro)
    linkCadastro.addEventListener('click', (e) => {
        e.preventDefault();
        modoCadastro = !modoCadastro;
        atualizarInterface();
    });

    // Envio do formulário
    loginForm.addEventListener('submit', (e) => {
        e.preventDefault();
        const usuario = inputUsuario.value.trim();

        if (!modoCadastro) {
            if (perfilAtual === 'cidadao') {
                alert(`Login efetuado com sucesso como CIDADÃO!\nBem-vindo(a), ${usuario}`);
            } else {
                const cnpj = inputCNPJ.value.trim();
                alert(`Login efetuado com sucesso como ADMINISTRADOR!\nE-mail: ${usuario}\nCNPJ: ${cnpj}`);
            }
        } else {
            const nome = inputNome.value.trim();
            if (perfilAtual === 'cidadao') {
                const cpf = inputCPF.value.trim();
                alert(`Cadastro de CIDADÃO realizado com sucesso!\nNome: ${nome}\nCPF: ${cpf}\nE-mail: ${usuario}`);
            } else {
                const cnpj = inputCNPJ.value.trim();
                const local = inputNomeLocal.value.trim();
                alert(`Ponto de Coleta "${local}" (CNPJ: ${cnpj}) e Administrador ${nome} cadastrados com sucesso!`);
            }
            // Volta automaticamente para a tela de login após cadastrar
            modoCadastro = false;
            loginForm.reset();
            atualizarInterface();
        }
    });

    // Inicializa a interface no carregamento
    atualizarInterface();
});