import socket
import threading
import json

# ==============================================================================
# ARQUITETURA: SERVIÇO DE NOMES (Naming Service)
# ==============================================================================
# Este componente é responsável pelo "Service Discovery".
# Ele permite que clientes encontrem servidores sem saber seus IPs previamente.
# ==============================================================================

HOST = '127.0.0.1'
PORT = 6000 

# Tabela de Hash que armazena o mapeamento: Nome do Serviço -> (IP, Porta)
registro_servicos = {}

def lidar_com_cliente(conn, ender):
    """
    Processa mensagens de registro (escrita) ou busca (leitura).
    """
    try:
        dados = conn.recv(1024)
        if not dados: return
        
        # ----------------------------------------------------------------------
        # ARQUITETURA POR MENSAGEM: Deserialização
        # Recebe bytes da rede e converte para objeto estruturado (Dicionário Python)
        # ----------------------------------------------------------------------
        mensagem = json.loads(dados.decode('utf-8'))
        print(f"[NOMES] Mensagem Recebida: {mensagem}")

        tipo = mensagem.get("tipo")
        resposta = {"tipo": "EVENTO", "status": "ERRO", "mensagem": "Comando desconhecido"}

        # ----------------------------------------------------------------------
        # LÓGICA DE MENSAGEM: Processamento de COMANDOS
        # ----------------------------------------------------------------------
        
        # CASO 1: REGISTRAR (Um serviço está se anunciando na rede)
        # Exemplo de Mensagem: 
        # { "tipo": "COMANDO", "acao": "REGISTRAR", "dados": { "nome_servico": "ESTOQUE", ... } }
        if tipo == "COMANDO" and mensagem.get("acao") == "REGISTRAR":
            nome = mensagem["dados"]["nome_servico"]
            ip = mensagem["dados"]["ip"]
            porta = mensagem["dados"]["porta"]
            
            # Atualiza a tabela de serviços
            registro_servicos[nome] = (ip, porta)
            print(f"[NOMES] Serviço '{nome}' registrado com sucesso em {ip}:{porta}")
            
            resposta = {"tipo": "EVENTO", "status": "SUCESSO", "mensagem": "Serviço Registrado"}

        # CASO 2: BUSCAR (Um cliente quer encontrar um serviço)
        # Exemplo de Mensagem:
        # { "tipo": "COMANDO", "acao": "BUSCAR", "dados": { "nome_servico": "ESTOQUE" } }
        elif tipo == "COMANDO" and mensagem.get("acao") == "BUSCAR":
            nome = mensagem["dados"]["nome_servico"]
            
            if nome in registro_servicos:
                ip, porta = registro_servicos[nome]
                # Retorna os dados de conexão para o cliente
                resposta = {
                    "tipo": "EVENTO", 
                    "status": "ENCONTRADO", 
                    "dados": {"ip": ip, "porta": porta}
                }
            else:
                resposta = {"tipo": "EVENTO", "status": "NAO_ENCONTRADO"}

        # Envia a resposta estruturada em JSON de volta
        conn.sendall(json.dumps(resposta).encode('utf-8'))

    except Exception as e:
        print(f"[NOMES] Erro ao processar mensagem: {e}")
    finally:
        conn.close()

def iniciar_nomes():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen()
    print(f"[NOMES] Serviço de Nomes rodando em {HOST}:{PORT}")
    print("[NOMES] Aguardando registros e consultas...")
    
    while True:
        conn, ender = server.accept()
        thread = threading.Thread(target=lidar_com_cliente, args=(conn, ender))
        thread.start()

if __name__ == "__main__":
    iniciar_nomes()