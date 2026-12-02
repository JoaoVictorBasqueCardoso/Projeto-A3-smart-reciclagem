-- ========================================================
-- BANCO DE DADOS: Smart Reciclagem
-- UC: Banco de Dados | Universidade Anhembi Morumbi
-- ========================================================

CREATE DATABASE IF NOT EXISTS smart_reciclagem;
USE smart_reciclagem;

-- 1. Tabela: CIDADAO
CREATE TABLE IF NOT EXISTS CIDADAO (
    ID_Cidadao INT AUTO_INCREMENT PRIMARY KEY,
    Nome VARCHAR(100) NOT NULL,
    CPF VARCHAR(14) NOT NULL UNIQUE,
    Email VARCHAR(100) NOT NULL UNIQUE,
    Senha VARCHAR(255) NOT NULL,
    Saldo_Pontos INT DEFAULT 0
);

-- 2. Tabela: PONTO_COLETA
CREATE TABLE IF NOT EXISTS PONTO_COLETA (
    ID_Ponto INT AUTO_INCREMENT PRIMARY KEY,
    Nome_Local VARCHAR(100) NOT NULL,
    Endereco VARCHAR(200) NOT NULL,
    CNPJ VARCHAR(18) NOT NULL UNIQUE,
    Status_Capacidade VARCHAR(50) DEFAULT 'Operacional'
);

-- 3. Tabela: CATEGORIA_RESIDUO
CREATE TABLE IF NOT EXISTS CATEGORIA_RESIDUO (
    ID_Categoria INT AUTO_INCREMENT PRIMARY KEY,
    Descricao VARCHAR(50) NOT NULL,
    Pontos_por_Kg DECIMAL(5,2) NOT NULL,
    Fator_Contaminacao DECIMAL(3,2) DEFAULT 1.00
);

-- 4. Tabela: ITEM_DESCARTE
CREATE TABLE IF NOT EXISTS ITEM_DESCARTE (
    ID_Item INT AUTO_INCREMENT PRIMARY KEY,
    ID_Cidadao INT NOT NULL,
    ID_Ponto INT NOT NULL,
    ID_Categoria INT NOT NULL,
    Peso_Kg DECIMAL(6,2) NOT NULL,
    Status_Qualidade VARCHAR(50) DEFAULT 'Aprovado',
    Data_Descarte DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (ID_Cidadao) REFERENCES CIDADAO(ID_Cidadao),
    FOREIGN KEY (ID_Ponto) REFERENCES PONTO_COLETA(ID_Ponto),
    FOREIGN KEY (ID_Categoria) REFERENCES CATEGORIA_RESIDUO(ID_Categoria)
);

-- 5. Tabela: RECOMPENSA
CREATE TABLE IF NOT EXISTS RECOMPENSA (
    ID_Recompensa INT AUTO_INCREMENT PRIMARY KEY,
    Parceiro VARCHAR(100) NOT NULL,
    Descricao_Beneficio VARCHAR(150) NOT NULL,
    Custo_em_Pontos INT NOT NULL
);

-- 6. Tabela: RESGATE_RECOMPENSA (Associação N:N)
CREATE TABLE IF NOT EXISTS RESGATE_RECOMPENSA (
    ID_Resgate INT AUTO_INCREMENT PRIMARY KEY,
    ID_Cidadao INT NOT NULL,
    ID_Recompensa INT NOT NULL,
    Data_Resgate DATETIME DEFAULT CURRENT_TIMESTAMP,
    Pontos_Utilizados INT NOT NULL,
    FOREIGN KEY (ID_Cidadao) REFERENCES CIDADAO(ID_Cidadao),
    FOREIGN KEY (ID_Recompensa) REFERENCES RECOMPENSA(ID_Recompensa)
);

-- ========================================================
-- INSERÇÃO DE DADOS DE TESTE (POVOAMENTO INICIAL)
-- ========================================================

INSERT INTO CATEGORIA_RESIDUO (Descricao, Pontos_por_Kg, Fator_Contaminacao) VALUES
('Plástico', 10.00, 1.00),
('Papel/Papelão', 5.00, 1.00),
('Metal', 15.00, 1.00),
('Vidro', 8.00, 1.00);

INSERT INTO PONTO_COLETA (Nome_Local, Endereco, CNPJ, Status_Capacidade) VALUES
('Ecoponto Paulista', 'Av. Paulista, 1000 - Bela Vista', '12.345.678/0001-90', 'Operacional'),
('Ecoponto Vila Mariana', 'Rua Vergueiro, 2000 - Vila Mariana', '98.765.432/0001-10', 'Operacional');

INSERT INTO RECOMPENSA (Parceiro, Descricao_Beneficio, Custo_em_Pontos) VALUES
('Supermercado Eco', 'Cupom de R$ 10,00 de desconto', 100),
('Farmácia Verde', 'Desconto de 20% em produtos de higiene', 150),
('Transporte Público', '1 Passagem de Metrô/Ônibus', 80);