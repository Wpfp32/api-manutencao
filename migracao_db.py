import sqlite3
import pandas as pd

def limpar_numero(valor):
    """Converte formato brasileiro '6.447,5' para float do Python '6447.5'"""
    if pd.isna(valor):
        return 0.0
    # Transforma em texto, tira o ponto de milhar e troca a vírgula por ponto
    valor_str = str(valor).replace('.', '').replace(',', '.')
    return float(valor_str)

def criar_banco_dados():
    # 1. Conecta ao banco (isso cria o arquivo 'frota_manutencao.db' na pasta)
    conn = sqlite3.connect('frota_manutencao.db')
    cursor = conn.cursor()

    # 2. Cria a tabela de Equipamentos
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Equipamentos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tag VARCHAR(50) UNIQUE NOT NULL,
        horimetro_atual REAL DEFAULT 0.0
    )
    ''')

    # 3. Cria a tabela de Histórico (onde guardaremos a 'Última Revisão')
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Historico_Revisoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        equipamento_id INTEGER,
        horimetro_parada REAL NOT NULL,
        FOREIGN KEY(equipamento_id) REFERENCES Equipamentos(id)
    )
    ''')
    
    conn.commit()
    return conn

def importar_planilha(conn):
    # Lê o CSV. Ajuste o 'sep' para ',' se o seu CSV usar vírgula em vez de ponto e vírgula
    try:
        df = pd.read_csv('Controle_Revisoes_Retroescavadeiras.csv', sep=';', encoding='latin1')
    except FileNotFoundError:
        print("Arquivo CSV não encontrado. Verifique o nome e a pasta.")
        return

    cursor = conn.cursor()

    for index, row in df.iterrows():
        tag = str(row['Equipamento']).strip()
        
        # Limpa os números usando a função que criamos
        horimetro_atual = limpar_numero(row['Horímetro Atual (h)'])
        ultima_revisao = limpar_numero(row['Última Revisão (h)'])

        # 4. Insere o Equipamento (IGNORA se a tag já existir)
        cursor.execute('''
        INSERT OR IGNORE INTO Equipamentos (tag, horimetro_atual)
        VALUES (?, ?)
        ''', (tag, horimetro_atual))

        # Pega o ID do equipamento que acabou de ser inserido (ou que já existia)
        cursor.execute('SELECT id FROM Equipamentos WHERE tag = ?', (tag,))
        equipamento_id = cursor.fetchone()[0]

        # 5. Insere a Última Revisão no Histórico
        cursor.execute('''
        INSERT INTO Historico_Revisoes (equipamento_id, horimetro_parada)
        VALUES (?, ?)
        ''', (equipamento_id, ultima_revisao))

    conn.commit()
    print("Migração concluída com sucesso! Banco de dados atualizado.")

# Execução do script
if __name__ == '__main__':
    conexao = criar_banco_dados()
    importar_planilha(conexao)
    conexao.close()