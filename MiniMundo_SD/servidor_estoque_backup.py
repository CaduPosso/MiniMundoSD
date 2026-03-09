import socket
import threading
import json
import time


# configuração do Algoritmo do Valentão (Bully Algorithm):
# Cada nó recebe um ID (prioridade). O servidor ativo com MAIOR ID sempre manda.
# O Backup tem ID 1. O Principal tem ID 2.
MEU_HOST = '127.0.0.1'
MINHA_PORTA = 5001  # Porta diferente do principal
MEU_NOME = "SERVICO_ESTOQUE_BACKUP"
MEU_ID = 1          # ID do Backup (Menor prioridade)

LIDER_HOST = '127.0.0.1'
LIDER_PORTA = 5000  # Porta do Líder Principal
LIDER_ID = 2        # ID do Principal (Maior prioridade)

NOMES_HOST = '127.0.0.1'
NOMES_PORTA = 6000

estoque = { "MOTOR": 10, "CHASSI": 5, "RODAS": 20, "TINTA": 10 }

relogio_lamport = 0
relogio_lock = threading.Lock()
estoque_lock = threading.Lock()


# O servidor nasce submisso (False),
# apenas vigiando. Ele só passa a atender clientes se vencer a eleição.
sou_lider = False  

# ==============================================================================
# RELÓGIOS LÓGICOS (Idêntico ao Principal)
# ==============================================================================
def tick_receber(relogio_mensagem):
    global relogio_lamport
    with relogio_lock:
        relogio_lamport = max(relogio_lamport, relogio_mensagem) + 1
        return relogio_lamport

def tick_enviar():
    global relogio_lamport
    with relogio_lock:
        relogio_lamport += 1
        return relogio_lamport

# ==============================================================================
# ELEIÇÃO DE LÍDER: Algoritmo do Valentão (Bully) simplificado
# ==============================================================================
def assumir_lideranca():
    global sou_lider
    print(f"\n[ELEIÇÃO] Venci a eleição! Assumindo como LÍDER (ID: {MEU_ID}).")
    sou_lider = True
    
    
    # conceito de "Transparência de Falhas" aqui.
    # Quando o backup vence, ele imediatamente avisa o Serviço de Nomes: "Agora o estoque sou eu, na porta 5001!".
    # É por isso que as Estações não precisam ser reiniciadas quando o líder cai.
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((NOMES_HOST, NOMES_PORTA))
        mensagem_registro = {
            "tipo": "COMANDO", "acao": "REGISTRAR",
            "dados": {"nome_servico": "SERVICO_ESTOQUE", "ip": MEU_HOST, "porta": MINHA_PORTA}
        }
        sock.sendall(json.dumps(mensagem_registro).encode('utf-8'))
        resp = json.loads(sock.recv(1024).decode('utf-8'))
        print(f"[ELEIÇÃO] Serviço de Nomes atualizado: {resp['status']}")
        sock.close()
    except Exception as e:
        print(f"[ELEIÇÃO] Erro ao avisar Serviço de Nomes: {e}")

def monitorar_lider():
    """Thread que verifica a saúde do Líder constantemente (Heartbeat)"""
    global sou_lider
    print(f"[MONITOR] Vigiando o Líder (ID: {LIDER_ID}) em {LIDER_HOST}:{LIDER_PORTA}...")
    
    
    # Fale sobre o "Heartbeat" (Batimento Cardíaco).
    # O nó secundário fica "cutucando" a porta do líder a cada 3 segundos.
    while not sou_lider:
        time.sleep(3) 
        try:
            # Tenta conectar na porta do Líder só para ver se ele está vivo
            teste = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            teste.settimeout(1)
            teste.connect((LIDER_HOST, LIDER_PORTA))
            teste.close()
            # Se conectou, o líder está vivo. O backup fica quieto.
            
        except (socket.timeout, ConnectionRefusedError):
            
            # O líder não respondeu.
            # É aqui que o algoritmo de eleição é engatilhado.
            print(f"\n[ALERTA] O Líder (ID: {LIDER_ID}) parou de responder!")
            print(f"[ELEIÇÃO] Iniciando eleição (Algoritmo do Valentão)...")
            
            # Como o Backup tem ID 1, ele pergunta se o ID 2 está vivo. Não está.
            # Como não tem ninguém mais forte que ele, ele ganha por "W.O." e assume.
            print(f"[ELEIÇÃO] Procurando nós com ID > {MEU_ID}...")
            print(f"[ELEIÇÃO] Nenhum nó superior respondeu.")
            assumir_lideranca()

# ==============================================================================
# PROCESSADOR DE COMANDOS
# ==============================================================================
def lidar_com_cliente(conn, ender):
    
    # se ele ainda não é o líder (sou_lider == False),
    # ele simplesmente derruba qualquer conexão de cliente que chegar por engano.
    if not sou_lider:
        conn.close()
        return

    try:
        while True:
            dados = conn.recv(1024)
            if not dados: break
            
            msg_cliente = json.loads(dados.decode('utf-8'))
            tempo_atual = tick_receber(msg_cliente.get("relogio_lamport", 0))
            print(f"[LC:{tempo_atual}] Pedido processado pelo NOVO LÍDER.")
            
            resposta = {"tipo": "EVENTO", "status": "ERRO"}
            acao = msg_cliente.get("acao")
                
            if acao == "SOLICITAR_PECA":
                item = msg_cliente.get("dados", {}).get("peca")
                with estoque_lock: 
                    if item in estoque and estoque[item] > 0:
                        estoque[item] -= 1
                        resposta["status"] = "SUCESSO"
                        resposta["mensagem"] = f"Peça {item} reservada. Saldo: {estoque[item]}"
                    else:
                        resposta["status"] = "FALHA"
            
            elif acao == "CONSULTAR_SALDO":
                 with estoque_lock:
                     resposta["status"] = "SUCESSO"
                     resposta["dados"] = estoque.copy()

            resposta['relogio_lamport'] = tick_enviar()
            conn.sendall(json.dumps(resposta).encode('utf-8'))
    except Exception:
        pass
    finally:
        conn.close()

def iniciar_servidor_backup():
    
    # A função de "vigia" (monitoramento) roda em uma Thread separada (Daemon).
    # Assim, o servidor pode ficar ouvindo a porta 5001 ao mesmo tempo que pinga o servidor principal na porta 5000.
    thread_monitor = threading.Thread(target=monitorar_lider, daemon=True)
    thread_monitor.start()

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((MEU_HOST, MINHA_PORTA))
    server.listen()
    print(f"[BACKUP] Servidor pronto. Aguardando na porta {MINHA_PORTA}...")
    
    while True:
        conn, ender = server.accept()
        thread = threading.Thread(target=lidar_com_cliente, args=(conn, ender))
        thread.start()

if __name__ == "__main__":
    iniciar_servidor_backup()