from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector

app = Flask(__name__)
app.secret_key = 'chave_secreta_smart_reciclagem_a3'

def conectar_banco():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='ProjetosA3*',
        database='smart_reciclagem'
    )

# ==========================================
# ROTA 1: LOGIN (index.html)
# ==========================================
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        perfil = request.form.get('perfil')
        usuario = request.form.get('usuario', '').strip()
        senha = request.form.get('senha', '').strip()

        conn = conectar_banco()
        cursor = conn.cursor(dictionary=True)

        if perfil == 'cidadao':
            cursor.execute(
                "SELECT * FROM CIDADAO WHERE (Email = %s OR CPF = %s) AND Senha = %s",
                (usuario, usuario, senha)
            )
            cidadao = cursor.fetchone()
            cursor.close()
            conn.close()

            if cidadao:
                session.clear()
                session['cidadao_id'] = cidadao['ID_Cidadao']
                session['cidadao_nome'] = cidadao['Nome']
                return redirect(url_for('extrato'))
            else:
                flash('CPF/E-mail ou senha inválidos para Cidadão.', 'erro')

        else:
            cnpj = request.form.get('cnpj', '').strip()
            cursor.execute("""
                SELECT a.*, p.Nome_Local 
                FROM ADMINISTRADOR a
                INNER JOIN PONTO_COLETA p ON a.ID_Ponto = p.ID_Ponto
                WHERE a.Email = %s AND a.Senha = %s AND p.CNPJ = %s
            """, (usuario, senha, cnpj))
            admin = cursor.fetchone()
            cursor.close()
            conn.close()

            if admin:
                if admin.get('Ativo', 1) == 0:
                    flash('Esta conta de administrador foi desativada. Solicite reativação a outro gestor da unidade.', 'erro')
                else:
                    session.clear()
                    # Pega a primeira coluna como ID do admin independentemente do nome da PK
                    admin_pk = list(admin.values())[0]
                    session['admin_id'] = admin_pk
                    session['admin_id_ponto'] = admin['ID_Ponto']
                    session['admin_nome'] = admin['Nome']
                    session['admin_email'] = admin['Email']
                    session['admin_nome_ponto'] = admin['Nome_Local']
                    return redirect(url_for('painel_admin'))
            else:
                flash('Credenciais ou CNPJ do Ecoponto não conferem.', 'erro')

    return render_template('index.html')

# ==========================================
# ROTA 2: CADASTRO (cadastro.html)
# ==========================================
@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':
        tipo = request.form.get('tipo_cadastro')
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip()
        senha = request.form.get('senha', '').strip()

        try:
            if tipo == 'cidadao':
                cpf = request.form.get('cpf', '').strip()
                cursor.execute(
                    "INSERT INTO CIDADAO (Nome, CPF, Email, Senha, Saldo_Pontos) VALUES (%s, %s, %s, %s, 0)",
                    (nome, cpf, email, senha)
                )
                conn.commit()
                flash('Cadastro de Cidadão realizado! Faça seu login.', 'sucesso')
            else:
                modo_ecoponto = request.form.get('modo_ecoponto', 'existente')

                if modo_ecoponto == 'existente':
                    id_ponto = request.form.get('id_ponto_existente')
                    cursor.execute("SELECT Nome_Local, CNPJ FROM PONTO_COLETA WHERE ID_Ponto = %s", (id_ponto,))
                    ponto = cursor.fetchone()

                    if not ponto:
                        flash('Selecione um Ecoponto válido.', 'erro')
                        return redirect(url_for('cadastro'))

                    cursor.execute(
                        "INSERT INTO ADMINISTRADOR (ID_Ponto, Nome, Email, Senha, Ativo) VALUES (%s, %s, %s, %s, 1)",
                        (id_ponto, nome, email, senha)
                    )
                    conn.commit()
                    flash(f'Administrador "{nome}" vinculado ao "{ponto["Nome_Local"]}" (CNPJ {ponto["CNPJ"]})!', 'sucesso')
                else:
                    cnpj = request.form.get('cnpj', '').strip()
                    nome_local = request.form.get('nomeLocal', '').strip()
                    endereco = request.form.get('endereco', '').strip()

                    cursor.execute(
                        "INSERT INTO PONTO_COLETA (Nome_Local, Endereco, CNPJ) VALUES (%s, %s, %s)",
                        (nome_local, endereco, cnpj)
                    )
                    id_ponto = cursor.lastrowid

                    cursor.execute(
                        "INSERT INTO ADMINISTRADOR (ID_Ponto, Nome, Email, Senha, Ativo) VALUES (%s, %s, %s, %s, 1)",
                        (id_ponto, nome, email, senha)
                    )
                    conn.commit()
                    flash(f'Novo Ecoponto "{nome_local}" (CNPJ {cnpj}) e Administrador cadastrados com sucesso!', 'sucesso')

            cursor.close()
            conn.close()
            return redirect(url_for('login'))

        except mysql.connector.Error as err:
            conn.rollback()
            flash(f'Erro ao cadastrar no banco: {err.msg}', 'erro')

    cursor.execute("SELECT ID_Ponto, Nome_Local, Endereco, CNPJ FROM PONTO_COLETA ORDER BY Nome_Local")
    ecopontos = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('cadastro.html', ecopontos=ecopontos)

# ==========================================
# ROTA 3: EXTRATO ESTILO BANCO (extrato.html)
# ==========================================
@app.route('/extrato')
def extrato():
    if 'cidadao_id' not in session:
        return redirect(url_for('login'))

    cidadao_id = session['cidadao_id']
    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM CIDADAO WHERE ID_Cidadao = %s", (cidadao_id,))
    cidadao = cursor.fetchone()

    if not cidadao:
        session.clear()
        cursor.close()
        conn.close()
        return redirect(url_for('login'))

    cursor.execute("""
        SELECT 
            i.ID_Item,
            DATE_FORMAT(i.Data_Descarte, '%d/%m/%Y %H:%i') AS Data_Formatada,
            cat.Descricao AS Material,
            i.Peso_Kg,
            p.Nome_Local AS Ecoponto,
            i.Status_Qualidade,
            ROUND(i.Peso_Kg * cat.Pontos_por_Kg * cat.Fator_Contaminacao) AS Pontos_Ganhos
        FROM ITEM_DESCARTE i
        INNER JOIN CATEGORIA_RESIDUO cat ON i.ID_Categoria = cat.ID_Categoria
        INNER JOIN PONTO_COLETA p ON i.ID_Ponto = p.ID_Ponto
        WHERE i.ID_Cidadao = %s
        ORDER BY i.Data_Descarte DESC
    """, (cidadao_id,))
    descartes = cursor.fetchall()

    cursor.execute("""
        SELECT 
            r.ID_Resgate,
            DATE_FORMAT(r.Data_Resgate, '%d/%m/%Y %H:%i') AS Data_Formatada,
            rec.Parceiro,
            rec.Descricao_Beneficio,
            r.Pontos_Utilizados,
            COALESCE(r.Status_Resgate, 'Disponível') AS Status_Resgate
        FROM RESGATE_RECOMPENSA r
        INNER JOIN RECOMPENSA rec ON r.ID_Recompensa = rec.ID_Recompensa
        WHERE r.ID_Cidadao = %s
        ORDER BY r.Data_Resgate DESC
    """, (cidadao_id,))
    resgates = cursor.fetchall()

    cursor.execute("SELECT * FROM CATEGORIA_RESIDUO")
    categorias = cursor.fetchall()

    cursor.execute("SELECT * FROM PONTO_COLETA")
    ecopontos = cursor.fetchall()

    cursor.execute("SELECT * FROM RECOMPENSA ORDER BY Custo_em_Pontos ASC")
    recompensas = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'extrato.html',
        cidadao=cidadao,
        descartes=descartes,
        resgates=resgates,
        categorias=categorias,
        ecopontos=ecopontos,
        recompensas=recompensas
    )

# ==========================================
# ROTA 3B: ATUALIZAR PERFIL DO CIDADÃO
# ==========================================
@app.route('/cidadao/atualizar_perfil', methods=['POST'])
def atualizar_perfil_cidadao():
    if 'cidadao_id' not in session:
        return redirect(url_for('login'))

    cidadao_id = session['cidadao_id']
    novo_nome = request.form.get('novo_nome', '').strip()
    senha_atual = request.form.get('senha_atual', '').strip()
    nova_senha = request.form.get('nova_senha', '').strip()

    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("SELECT Nome, Senha FROM CIDADAO WHERE ID_Cidadao = %s", (cidadao_id,))
        cidadao = cursor.fetchone()

        if not cidadao or cidadao['Senha'] != senha_atual:
            flash('Senha atual incorreta. Nenhuma alteração foi salva.', 'erro')
            return redirect(url_for('extrato'))

        nome_final = novo_nome if novo_nome else cidadao['Nome']
        senha_final = nova_senha if nova_senha else cidadao['Senha']

        cursor.execute(
            "UPDATE CIDADAO SET Nome = %s, Senha = %s WHERE ID_Cidadao = %s",
            (nome_final, senha_final, cidadao_id)
        )
        conn.commit()
        session['cidadao_nome'] = nome_final
        flash('Seus dados de perfil/senha foram atualizados com sucesso!', 'sucesso')
    except Exception as e:
        conn.rollback()
        flash(f'Erro ao atualizar dados: {e}', 'erro')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('extrato'))

# ==========================================
# ROTA 3C: EXCLUIR CONTA DO CIDADÃO
# ==========================================
@app.route('/cidadao/excluir_conta', methods=['POST'])
def excluir_conta_cidadao():
    if 'cidadao_id' not in session:
        return redirect(url_for('login'))

    cidadao_id = session['cidadao_id']
    senha_confirmacao = request.form.get('senha_confirmacao', '').strip()

    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("SELECT Senha FROM CIDADAO WHERE ID_Cidadao = %s", (cidadao_id,))
        cidadao = cursor.fetchone()

        if not cidadao or cidadao['Senha'] != senha_confirmacao:
            flash('Senha incorreta. A exclusão da conta foi cancelada.', 'erro')
            return redirect(url_for('extrato'))

        # Remove registros vinculados antes de apagar o cidadão (integridade referencial)
        cursor.execute("DELETE FROM RESGATE_RECOMPENSA WHERE ID_Cidadao = %s", (cidadao_id,))
        cursor.execute("DELETE FROM ITEM_DESCARTE WHERE ID_Cidadao = %s", (cidadao_id,))
        cursor.execute("DELETE FROM CIDADAO WHERE ID_Cidadao = %s", (cidadao_id,))
        conn.commit()

        session.clear()
        flash('Sua conta de cidadão e histórico foram excluídos permanentemente.', 'sucesso')
        return redirect(url_for('login'))
    except Exception as e:
        conn.rollback()
        flash(f'Erro ao excluir conta: {e}', 'erro')
        return redirect(url_for('extrato'))
    finally:
        cursor.close()
        conn.close()

# ==========================================
# ROTA 4: SOLICITAR DEPÓSITO (AGUARDANDO ADMIN)
# ==========================================
@app.route('/depositar', methods=['POST'])
def depositar():
    if 'cidadao_id' not in session:
        return redirect(url_for('login'))

    cidadao_id = session['cidadao_id']
    id_ponto = request.form.get('id_ponto')
    id_categoria = request.form.get('id_categoria')
    peso_kg = float(request.form.get('peso_kg'))

    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            INSERT INTO ITEM_DESCARTE (ID_Cidadao, ID_Ponto, ID_Categoria, Peso_Kg, Status_Qualidade)
            VALUES (%s, %s, %s, %s, 'Pendente')
        """, (cidadao_id, id_ponto, id_categoria, peso_kg))

        cursor.execute("SELECT Pontos_por_Kg, Fator_Contaminacao FROM CATEGORIA_RESIDUO WHERE ID_Categoria = %s", (id_categoria,))
        cat = cursor.fetchone()
        pontos_previstos = round(peso_kg * float(cat['Pontos_por_Kg']) * float(cat['Fator_Contaminacao']))

        conn.commit()
        flash(f'Solicitação de depósito enviada! Aguardando conferência do Ecoponto para liberar +{pontos_previstos} EcoPontos.', 'sucesso')
    except Exception as e:
        conn.rollback()
        flash(f'Erro ao registrar solicitação de depósito: {e}', 'erro')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('extrato'))

# ==========================================
# ROTA 5: RESGATAR RECOMPENSA (VOUCHER DISPONÍVEL)
# ==========================================
@app.route('/resgatar', methods=['POST'])
def resgatar():
    if 'cidadao_id' not in session:
        return redirect(url_for('login'))

    cidadao_id = session['cidadao_id']
    id_recompensa = request.form.get('id_recompensa')

    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("SELECT Saldo_Pontos FROM CIDADAO WHERE ID_Cidadao = %s", (cidadao_id,))
        cidadao = cursor.fetchone()

        cursor.execute("SELECT * FROM RECOMPENSA WHERE ID_Recompensa = %s", (id_recompensa,))
        rec = cursor.fetchone()

        if cidadao['Saldo_Pontos'] >= rec['Custo_em_Pontos']:
            cursor.execute("""
                SELECT ID_Ponto 
                FROM ITEM_DESCARTE 
                WHERE ID_Cidadao = %s AND Status_Qualidade = 'Aprovado'
                ORDER BY Data_Descarte DESC 
                LIMIT 1
            """, (cidadao_id,))
            origem = cursor.fetchone()
            id_ponto_origem = origem['ID_Ponto'] if origem else None

            cursor.execute("""
                INSERT INTO RESGATE_RECOMPENSA (ID_Cidadao, ID_Recompensa, Pontos_Utilizados, ID_Ponto, Status_Resgate)
                VALUES (%s, %s, %s, %s, 'Disponível')
            """, (cidadao_id, id_recompensa, rec['Custo_em_Pontos'], id_ponto_origem))
            id_resgate = cursor.lastrowid

            cursor.execute("UPDATE CIDADAO SET Saldo_Pontos = Saldo_Pontos - %s WHERE ID_Cidadao = %s", (rec['Custo_em_Pontos'], cidadao_id))
            conn.commit()
            flash(f"Benefício resgatado: {rec['Descricao_Beneficio']}! Código #ECO-{id_resgate:04d} disponível no seu extrato.", 'sucesso')
        else:
            flash('Saldo de EcoPontos insuficiente para este benefício.', 'erro')
    except Exception as e:
        conn.rollback()
        flash(f'Erro ao resgatar benefício: {e}', 'erro')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('extrato'))

# ==========================================
# ROTA 5B: USAR BENEFÍCIO (BAIXA DE VOUCHER PELO CIDADÃO)
# ==========================================
@app.route('/usar_beneficio/<int:id_resgate>', methods=['POST'])
def usar_beneficio(id_resgate):
    if 'cidadao_id' not in session:
        return redirect(url_for('login'))

    cidadao_id = session['cidadao_id']
    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT Status_Resgate 
            FROM RESGATE_RECOMPENSA 
            WHERE ID_Resgate = %s AND ID_Cidadao = %s
        """, (id_resgate, cidadao_id))
        resgate = cursor.fetchone()

        if resgate and resgate['Status_Resgate'] in ('Disponível', 'Concluído'):
            cursor.execute("""
                UPDATE RESGATE_RECOMPENSA 
                SET Status_Resgate = 'Utilizado' 
                WHERE ID_Resgate = %s
            """, (id_resgate,))
            conn.commit()
            flash(f'Voucher #ECO-{id_resgate:04d} ativado e marcado como UTILIZADO! Apresente o código no caixa.', 'sucesso')
        else:
            flash('Este benefício já foi utilizado ou cancelado.', 'erro')
    except Exception as e:
        conn.rollback()
        flash(f'Erro ao ativar benefício: {e}', 'erro')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('extrato'))

# ==========================================
# ROTA 6: PAINEL DO ADMINISTRADOR DO ECOPONTO
# ==========================================
@app.route('/admin')
def painel_admin():
    if 'admin_id_ponto' not in session:
        flash('Acesso restrito aos administradores de Ecoponto.', 'erro')
        return redirect(url_for('login'))

    id_ponto = session['admin_id_ponto']
    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM PONTO_COLETA WHERE ID_Ponto = %s", (id_ponto,))
    ecoponto = cursor.fetchone()

    # Lista todos os administradores vinculados a este mesmo Ecoponto
    cursor.execute("SELECT * FROM ADMINISTRADOR WHERE ID_Ponto = %s ORDER BY Ativo DESC, Nome ASC", (id_ponto,))
    equipe_raw = cursor.fetchall()
    equipe_admins = []
    for adm in equipe_raw:
        adm_copy = dict(adm)
        adm_copy['PK_Admin'] = list(adm.values())[0]
        equipe_admins.append(adm_copy)

    cursor.execute("""
        SELECT 
            COUNT(*) AS total_depositos,
            COALESCE(SUM(CASE WHEN d.Status_Qualidade = 'Pendente' THEN 1 ELSE 0 END), 0) AS total_pendentes,
            COALESCE(SUM(CASE WHEN d.Status_Qualidade = 'Aprovado' THEN d.Peso_Kg ELSE 0 END), 0) AS peso_valido,
            COALESCE(SUM(CASE WHEN d.Status_Qualidade = 'Aprovado' THEN ROUND(d.Peso_Kg * cat.Pontos_por_Kg * cat.Fator_Contaminacao) ELSE 0 END), 0) AS pontos_distribuidos
        FROM ITEM_DESCARTE d
        INNER JOIN CATEGORIA_RESIDUO cat ON d.ID_Categoria = cat.ID_Categoria
        WHERE d.ID_Ponto = %s
    """, (id_ponto,))
    metricas = cursor.fetchone()

    cursor.execute("""
        SELECT 
            d.ID_Item AS ID_Descarte,
            d.Data_Descarte AS Data_Hora,
            d.Peso_Kg,
            ROUND(d.Peso_Kg * cat.Pontos_por_Kg * cat.Fator_Contaminacao) AS Pontos_Gerados,
            d.Status_Qualidade AS Status_Validacao,
            c.ID_Cidadao,
            c.Nome AS Nome_Cidadao,
            c.CPF AS CPF_Cidadao,
            cat.Descricao AS Nome_Material
        FROM ITEM_DESCARTE d
        INNER JOIN CIDADAO c ON d.ID_Cidadao = c.ID_Cidadao
        INNER JOIN CATEGORIA_RESIDUO cat ON d.ID_Categoria = cat.ID_Categoria
        WHERE d.ID_Ponto = %s
        ORDER BY (d.Status_Qualidade = 'Pendente') DESC, d.Data_Descarte DESC
    """, (id_ponto,))
    depositos = cursor.fetchall()

    cursor.execute("""
        SELECT 
            r.ID_Resgate,
            r.Data_Resgate,
            r.Pontos_Utilizados AS Pontos_Gastos,
            COALESCE(r.Status_Resgate, 'Disponível') AS Status_Resgate,
            c.ID_Cidadao,
            c.Nome AS Nome_Cidadao,
            c.CPF AS CPF_Cidadao,
            rec.Descricao_Beneficio AS Nome_Beneficio,
            rec.Parceiro
        FROM RESGATE_RECOMPENSA r
        INNER JOIN CIDADAO c ON r.ID_Cidadao = c.ID_Cidadao
        INNER JOIN RECOMPENSA rec ON r.ID_Recompensa = rec.ID_Recompensa
        WHERE r.ID_Ponto = %s
        ORDER BY r.Data_Resgate DESC
    """, (id_ponto,))
    resgates = cursor.fetchall()

    cursor.execute("SELECT * FROM RECOMPENSA ORDER BY ID_Recompensa DESC")
    recompensas = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'admin.html',
        ecoponto=ecoponto,
        equipe_admins=equipe_admins,
        metricas=metricas,
        depositos=depositos,
        resgates=resgates,
        recompensas=recompensas
    )

# ==========================================
# ROTA 6A: CADASTRAR NOVO BENEFÍCIO PELO ADMIN
# ==========================================
@app.route('/admin/cadastrar_beneficio', methods=['POST'])
def cadastrar_beneficio():
    if 'admin_id_ponto' not in session:
        return redirect(url_for('login'))

    parceiro = request.form.get('parceiro', '').strip()
    descricao = request.form.get('descricao', '').strip()
    custo = int(request.form.get('custo_pontos', 0))

    if not parceiro or not descricao or custo <= 0:
        flash('Preencha todos os campos do benefício corretamente.', 'erro')
        return redirect(url_for('painel_admin'))

    conn = conectar_banco()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "INSERT INTO RECOMPENSA (Parceiro, Descricao_Beneficio, Custo_em_Pontos) VALUES (%s, %s, %s)",
            (parceiro, descricao, custo)
        )
        conn.commit()
        flash(f'Benefício "{descricao}" ({parceiro} - {custo} pts) cadastrado e já disponível para os cidadãos!', 'sucesso')
    except Exception as e:
        conn.rollback()
        flash(f'Erro ao cadastrar benefício: {e}', 'erro')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('painel_admin'))

# ==========================================
# ROTA 6B: APROVAR DEPÓSITO PENDENTE (LIBERAR PONTOS)
# ==========================================
@app.route('/admin/aprovar_deposito/<int:id_descarte>', methods=['POST'])
def aprovar_deposito(id_descarte):
    if 'admin_id_ponto' not in session:
        return redirect(url_for('login'))

    id_ponto = session['admin_id_ponto']
    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT 
                d.ID_Cidadao, 
                d.Status_Qualidade,
                ROUND(d.Peso_Kg * cat.Pontos_por_Kg * cat.Fator_Contaminacao) AS Pontos_Gerados
            FROM ITEM_DESCARTE d
            INNER JOIN CATEGORIA_RESIDUO cat ON d.ID_Categoria = cat.ID_Categoria
            WHERE d.ID_Item = %s AND d.ID_Ponto = %s
        """, (id_descarte, id_ponto))
        descarte = cursor.fetchone()

        if descarte and descarte['Status_Qualidade'] == 'Pendente':
            pontos = int(descarte['Pontos_Gerados'])
            cursor.execute("UPDATE ITEM_DESCARTE SET Status_Qualidade = 'Aprovado' WHERE ID_Item = %s", (id_descarte,))
            cursor.execute("UPDATE CIDADAO SET Saldo_Pontos = Saldo_Pontos + %s WHERE ID_Cidadao = %s", (pontos, descarte['ID_Cidadao']))
            conn.commit()
            flash(f'Depósito #{id_descarte} aprovado! +{pontos} EcoPontos liberados para o cidadão.', 'sucesso')
        else:
            flash('Este depósito não está mais pendente.', 'erro')
    except Exception as e:
        conn.rollback()
        flash(f'Erro ao aprovar depósito: {e}', 'erro')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('painel_admin'))

# ==========================================
# ROTA 6C: RECUSAR PENDENTE OU INVALIDAR APROVADO
# ==========================================
@app.route('/admin/invalidar_deposito/<int:id_descarte>', methods=['POST'])
def invalidar_deposito(id_descarte):
    if 'admin_id_ponto' not in session:
        return redirect(url_for('login'))

    id_ponto = session['admin_id_ponto']
    motivo = request.form.get('motivo', 'Má qualidade / Categoria incorreta')

    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT 
                d.ID_Cidadao, 
                d.Status_Qualidade,
                ROUND(d.Peso_Kg * cat.Pontos_por_Kg * cat.Fator_Contaminacao) AS Pontos_Gerados
            FROM ITEM_DESCARTE d
            INNER JOIN CATEGORIA_RESIDUO cat ON d.ID_Categoria = cat.ID_Categoria
            WHERE d.ID_Item = %s AND d.ID_Ponto = %s
        """, (id_descarte, id_ponto))
        descarte = cursor.fetchone()

        if descarte and descarte['Status_Qualidade'] == 'Pendente':
            cursor.execute("""
                UPDATE ITEM_DESCARTE 
                SET Status_Qualidade = %s 
                WHERE ID_Item = %s
            """, (f"Recusado ({motivo})", id_descarte))
            conn.commit()
            flash(f"Solicitação #{id_descarte} recusada ({motivo}). Nenhum ponto foi creditado.", 'sucesso')

        elif descarte and descarte['Status_Qualidade'] == 'Aprovado':
            id_cidadao = descarte['ID_Cidadao']
            pontos_falsos = int(descarte['Pontos_Gerados'])

            novo_status = f"Rejeitado ({motivo})"
            cursor.execute("""
                UPDATE ITEM_DESCARTE 
                SET Status_Qualidade = %s 
                WHERE ID_Item = %s
            """, (novo_status, id_descarte))

            cursor.execute("SELECT Saldo_Pontos FROM CIDADAO WHERE ID_Cidadao = %s", (id_cidadao,))
            saldo_atual = int(cursor.fetchone()['Saldo_Pontos'])

            beneficios_cancelados = 0
            if saldo_atual < pontos_falsos:
                cursor.execute("""
                    SELECT ID_Resgate, Pontos_Utilizados 
                    FROM RESGATE_RECOMPENSA 
                    WHERE ID_Cidadao = %s AND ID_Ponto = %s AND COALESCE(Status_Resgate, 'Disponível') IN ('Disponível', 'Concluído')
                    ORDER BY Data_Resgate DESC
                """, (id_cidadao, id_ponto))
                resgates_ativos = cursor.fetchall()

                deficit = pontos_falsos - saldo_atual
                for r in resgates_ativos:
                    if deficit <= 0:
                        break
                    cursor.execute("""
                        UPDATE RESGATE_RECOMPENSA 
                        SET Status_Resgate = %s 
                        WHERE ID_Resgate = %s
                    """, (f"Cancelado (Descarte #{id_descarte} inválido)", r['ID_Resgate']))
                    saldo_atual += int(r['Pontos_Utilizados'])
                    deficit -= int(r['Pontos_Utilizados'])
                    beneficios_cancelados += 1

            novo_saldo = max(0, saldo_atual - pontos_falsos)
            cursor.execute("UPDATE CIDADAO SET Saldo_Pontos = %s WHERE ID_Cidadao = %s", (novo_saldo, id_cidadao))
            conn.commit()

            if beneficios_cancelados > 0:
                flash(f"Depósito #{id_descarte} invalidado (-{pontos_falsos} pts) e {beneficios_cancelados} benefício(s) cancelado(s)!", 'sucesso')
            else:
                flash(f"Depósito #{id_descarte} invalidado ({motivo}). {pontos_falsos} pts removidos do cidadão.", 'sucesso')
        else:
            flash("Não foi possível alterar este depósito.", 'erro')
    except Exception as e:
        conn.rollback()
        flash(f"Erro na auditoria do depósito: {e}", 'erro')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('painel_admin'))

# ==========================================
# ROTA 6D: ESTORNAR RESGATE
# ==========================================
@app.route('/admin/estornar_resgate/<int:id_resgate>', methods=['POST'])
def estornar_resgate(id_resgate):
    if 'admin_id_ponto' not in session:
        return redirect(url_for('login'))

    id_ponto = session['admin_id_ponto']
    motivo = request.form.get('motivo', 'Benefício cancelado pelo Ecoponto')

    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT ID_Cidadao, Pontos_Utilizados, COALESCE(Status_Resgate, 'Disponível') AS Status_Resgate 
            FROM RESGATE_RECOMPENSA 
            WHERE ID_Resgate = %s AND ID_Ponto = %s
        """, (id_resgate, id_ponto))
        resgate = cursor.fetchone()

        if resgate and resgate['Status_Resgate'] in ('Disponível', 'Concluído'):
            cursor.execute("""
                UPDATE RESGATE_RECOMPENSA 
                SET Status_Resgate = %s 
                WHERE ID_Resgate = %s
            """, (f"Estornado ({motivo})", id_resgate))

            cursor.execute("""
                UPDATE CIDADAO 
                SET Saldo_Pontos = Saldo_Pontos + %s 
                WHERE ID_Cidadao = %s
            """, (resgate['Pontos_Utilizados'], resgate['ID_Cidadao']))

            conn.commit()
            flash(f"Resgate #{id_resgate} cancelado e {resgate['Pontos_Utilizados']} pts estornados.", 'sucesso')
        else:
            flash("Resgate já utilizado, estornado ou não pertence a este Ecoponto.", 'erro')
    except Exception as e:
        conn.rollback()
        flash(f"Erro ao estornar resgate: {e}", 'erro')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('painel_admin'))

# ==========================================
# ROTA 6E: ATUALIZAR PERFIL DO ADMIN
# ==========================================
@app.route('/admin/atualizar_perfil', methods=['POST'])
def atualizar_perfil_admin():
    if 'admin_id_ponto' not in session:
        return redirect(url_for('login'))

    admin_email = session['admin_email']
    id_ponto = session['admin_id_ponto']
    novo_nome = request.form.get('novo_nome', '').strip()
    senha_atual = request.form.get('senha_atual', '').strip()
    nova_senha = request.form.get('nova_senha', '').strip()

    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT Nome, Senha FROM ADMINISTRADOR WHERE Email = %s AND ID_Ponto = %s",
            (admin_email, id_ponto)
        )
        admin = cursor.fetchone()

        if not admin or admin['Senha'] != senha_atual:
            flash('Senha atual incorreta. Nenhuma alteração foi salva.', 'erro')
            return redirect(url_for('painel_admin'))

        nome_final = novo_nome if novo_nome else admin['Nome']
        senha_final = nova_senha if nova_senha else admin['Senha']

        cursor.execute(
            "UPDATE ADMINISTRADOR SET Nome = %s, Senha = %s WHERE Email = %s AND ID_Ponto = %s",
            (nome_final, senha_final, admin_email, id_ponto)
        )
        conn.commit()
        session['admin_nome'] = nome_final
        flash('Dados do administrador atualizados com sucesso!', 'sucesso')
    except Exception as e:
        conn.rollback()
        flash(f'Erro ao atualizar perfil do administrador: {e}', 'erro')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('painel_admin'))

# ==========================================
# ROTA 6F: DESATIVAR / REATIVAR CONTA DE ADMIN (SOFT DELETE)
# ==========================================
@app.route('/admin/alterar_status_admin', methods=['POST'])
def alterar_status_admin():
    if 'admin_id_ponto' not in session:
        return redirect(url_for('login'))

    id_ponto = session['admin_id_ponto']
    email_alvo = request.form.get('email_alvo', '').strip()
    novo_ativo = int(request.form.get('novo_ativo', 0))

    conn = conectar_banco()
    cursor = conn.cursor(dictionary=True)

    try:
        if novo_ativo == 0:
            # Impede desativar o último administrador ativo da unidade
            cursor.execute("SELECT COUNT(*) AS qtd FROM ADMINISTRADOR WHERE ID_Ponto = %s AND Ativo = 1", (id_ponto,))
            ativos = cursor.fetchone()['qtd']
            if ativos <= 1:
                flash('Não é possível desativar o único administrador ativo deste Ecoponto.', 'erro')
                return redirect(url_for('painel_admin'))

        cursor.execute(
            "UPDATE ADMINISTRADOR SET Ativo = %s WHERE Email = %s AND ID_Ponto = %s",
            (novo_ativo, email_alvo, id_ponto)
        )
        conn.commit()

        # Se o próprio admin desativou a si mesmo, encerra a sessão dele
        if novo_ativo == 0 and email_alvo == session.get('admin_email'):
            session.clear()
            flash('Sua conta de administrador foi desativada com sucesso.', 'sucesso')
            return redirect(url_for('login'))

        acao_txt = 'reativado' if novo_ativo == 1 else 'desativado'
        flash(f'Administrador ({email_alvo}) {acao_txt} com sucesso.', 'sucesso')
    except Exception as e:
        conn.rollback()
        flash(f'Erro ao alterar status do administrador: {e}', 'erro')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('painel_admin'))

@app.route('/sair')
def sair():
    session.clear()
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)