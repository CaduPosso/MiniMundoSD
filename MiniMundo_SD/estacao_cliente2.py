import socket
import time
import json

NOME_ESTACAO = "ESTACAO_RODAS_02"
NOMES_HOST = '127.0.0.1'
NOMES_PORTA = 6000

# ==============================================================================
# RELÓGIO LÓGICO DE LAMPORT
# ==============================================================================
relogio_lamport = 0

def tick_enviar():
    """Incrementa o relógio antes de enviar um evento/mensagem."""
    global relogio_lamport
    relogio_lamport += 1
    return relogio_lamport

def tick_receber(relogio_mensagem):
    """Atualiza o relógio ao receber uma mensagem (max(local, msg) + 1)."""
    global relogio_lamport
    relogio_lamport = max(relogio_lamport, relogio_mensagem) + 1
    return relogio_lamport

# ==============================================================================
# MECANISMO DE NOMEAÇÃO (Mantido igual)
# ==============================================================================
def buscar_servico_estoque():
    print(f"[{NOME_ESTACAO}] Iniciando descoberta de serviço...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((NOMES_HOST, NOMES_PORTA))
        
        msg_busca = {
            "tipo": "COMANDO",
            "acao": "BUSCAR",
            "dados": {"nome_servico": "SERVICO_ESTOQUE"}
        }
        
        sock.sendall(json.dumps(msg_busca).encode('utf-8'))
        dados = sock.recv(1024)
        resposta = json.loads(dados.decode('utf-8'))
        sock.close()
        
        if resposta["status"] == "ENCONTRADO":
            return resposta["dados"]["ip"], resposta["dados"]["porta"]
        return None, None
    except Exception as e:
        print(f"Erro ao contatar serviço de nomes: {e}")
        return None, None

def iniciar_cliente():
    ip_estoque, porta_estoque = buscar_servico_estoque()
    if not ip_estoque: return

    print(f"[{NOME_ESTACAO}] Conectando ao Estoque...")
    cliente = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        cliente.connect((ip_estoque, porta_estoque))
        
        mensagens_trabalho = [
            {"tipo": "COMANDO", "acao": "SOLICITAR_PECA", "dados": {"peca": "MOTOR"}},
            {"tipo": "COMANDO", "acao": "SOLICITAR_PECA", "dados": {"peca": "RODAS"}},
            {"tipo": "COMANDO", "acao": "CONSULTAR_SALDO"}
        ]
        
        for msg in mensagens_trabalho:
            print(f"\n--------------------------------------------------")
            
            # 1. Atualiza relógio para o evento de ENVIO
            tempo_envio = tick_enviar()
            msg['relogio_lamport'] = tempo_envio
            msg['origem'] = NOME_ESTACAO
            
            print(f"[{NOME_ESTACAO} | LC:{tempo_envio}] Enviando: {msg['acao']} -> {msg.get('dados', '')}")
            cliente.sendall(json.dumps(msg).encode('utf-8'))
            
            # 2. Aguarda resposta
            resposta_raw = cliente.recv(1024)
            resposta = json.loads(resposta_raw.decode('utf-8'))
            
            # 3. Atualiza relógio para o evento de RECEBIMENTO
            tempo_recebimento = tick_receber(resposta.get('relogio_lamport', 0))
            
            print(f"[{NOME_ESTACAO} | LC:{tempo_recebimento}] Resposta: {resposta['status']} - {resposta.get('mensagem') or resposta.get('dados')}")
            
            time.sleep(2)
            
    except Exception as e:
        print(f"Erro: {e}")
    finally:
        cliente.close()

if __name__ == "__main__":
    iniciar_cliente()