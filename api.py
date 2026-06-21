from fastapi import FastAPI, Body
import sqlite3

app = FastAPI(title="API Manutenção BR Construções")

def calcular_status(horimetro_atual, ultima_revisao):
    intervalo = 500.0
    proxima_revisao = ultima_revisao + intervalo
    horas_faltantes = proxima_revisao - horimetro_atual

    # Regras de Status
    if horas_faltantes <= 0:
        status = "Vencida"
    elif horas_faltantes <= 50:
        status = "Atenção"
    else:
        status = "OK"

    # Regra de 500h vs 1000h
    if (proxima_revisao % 1000) == 0:
        procedimento = "Revisão de 1000h (Procedimento Completo)"
    else:
        procedimento = "Revisão de 500h (Procedimento Básico)"

    return round(horas_faltantes, 1), status, procedimento, proxima_revisao

@app.get("/equipamentos")
def listar_maquinas():
    # Conecta no banco de dados que acabamos de criar
    conn = sqlite3.connect('frota_manutencao.db')
    cursor = conn.cursor()
    
    # Busca a tag da máquina e as horas (pegando a última parada do histórico)
    cursor.execute('''
        SELECT e.tag, e.horimetro_atual, MAX(h.horimetro_parada) as ultima_revisao
        FROM Equipamentos e
        LEFT JOIN Historico_Revisoes h ON e.id = h.equipamento_id
        GROUP BY e.tag, e.horimetro_atual
    ''')
    
    dados = cursor.fetchall()
    conn.close()

    resultado = []
    
    # Passa máquina por máquina aplicando o cálculo de horas
    for linha in dados:
        tag = linha[0]
        hor_atual = linha[1]
        ult_revisao = linha[2] if linha[2] is not None else 0.0
        
        faltam, status, proc, proxima = calcular_status(hor_atual, ult_revisao)
        
        resultado.append({
            "equipamento": tag,
            "horimetro_atual": hor_atual,
            "ultima_revisao": ult_revisao,
            "proxima_revisao": proxima,
            "faltam_h": faltam,
            "status": status,
            "procedimento": proc
        })
        
    return resultado

@app.post("/atualizar_horimetro")
def atualizar_horimetro(dados: dict = Body(...)):
    tag = dados.get("tag")
    novo_horimetro = float(dados.get("horimetro"))
    
    conn = sqlite3.connect('frota_manutencao.db')
    cursor = conn.cursor()
    
    # Atualiza o horímetro atual na tabela principal
    cursor.execute('UPDATE Equipamentos SET horimetro_atual = ? WHERE tag = ?', (novo_horimetro, tag))
    
    conn.commit()
    conn.close()
    
    return {"status": "sucesso", "mensagem": f"Horímetro de {tag} atualizado para {novo_horimetro}"}