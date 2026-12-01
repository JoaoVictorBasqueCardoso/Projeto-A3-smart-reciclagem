# Smart Reciclagem - Projeto A3

## Passo a passo para rodar no computador de apresentação

1. **Importar o Banco de Dados no MySQL Workbench:**
   - Abra o MySQL Workbench e entre na conexão local.
   - Clique no menu superior **File > Open SQL Script**.
   - Selecione o arquivo `banco_smart_reciclagem.sql` e clique no ícone de raio para executar.

2. **Ajustar a senha do MySQL no `app.py`:**
   - Abra o arquivo `app.py` e verifique a linha 11 (`password='ProjetosA3*'`).
   - Troque para a senha do MySQL do computador atual (ou deixe `''` se não houver senha).

3. **Instalar as bibliotecas do Python (no terminal):**
   ```bash
   pip install -r requirements.txt