import pika
import json
import threading

MEU_NOME = "SERVICO_ESTOQUE"

estoque = { "MOTOR": 10, "CHASSI": 5, "RODAS": 20, "TINTA": 10 }

relogio_lamport = 0
relogio_lock = threading.Lock()
estoque_lock = threading.Lock() 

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
# RABBITMQ: CALLBACK DE PROCESSAMENTO DE MENSAGENS
# ==============================================================================
def on_request(ch, method, props, body):
    msg_cliente = json.loads(body.decode('utf-8'))
    
    relogio_cliente = msg_cliente.get("relogio_lamport", 0)
    origem = msg_cliente.get("origem", "DESCONHECIDO")
    tempo_atual = tick_receber(relogio_cliente)
    
    print(f"[LC:{tempo_atual}] Pedido de {origem} processado via RabbitMQ.")
    
    resposta = {"tipo": "EVENTO", "status": "ERRO", "mensagem": ""}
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
                resposta["mensagem"] = f"Peça {item} indisponível"
    
    elif acao == "CONSULTAR_SALDO":
         with estoque_lock: 
             resposta["status"] = "SUCESSO"
             resposta["dados"] = estoque.copy()

    resposta['relogio_lamport'] = tick_enviar()
    
    # --------------------------------------------------------------------------
    # RESPOSTA E TOLERÂNCIA A FALHAS (ACK)
    # --------------------------------------------------------------------------
    # Publica a resposta na fila temporária do cliente usando o Correlation ID
    ch.basic_publish(
        exchange='',
        routing_key=props.reply_to,
        properties=pika.BasicProperties(correlation_id=props.correlation_id),
        body=json.dumps(resposta)
    )
    
    # IMPORTANTÍSSIMO PARA TOLERÂNCIA A FALHAS:
    # Apenas avisa ao RabbitMQ para apagar a mensagem da fila DEPOIS que a processamos com sucesso!
    ch.basic_ack(delivery_tag=method.delivery_tag)

def iniciar_servidor():
    print(f"[{MEU_NOME}] Conectando ao RabbitMQ e aguardando chamadas RPC...")
    
    connection = pika.BlockingConnection(pika.ConnectionParameters(host='localhost'))
    channel = connection.channel()
    
    # Cria a fila principal de pedidos
    channel.queue_declare(queue='fila_pedidos_estoque')
    
    # Diz ao RabbitMQ para não mandar mais de 1 mensagem por vez para este servidor
    # (Fair Dispatch / Balanceamento de Carga)
    channel.basic_qos(prefetch_count=1)
    
    # Fica escutando a fila
    channel.basic_consume(queue='fila_pedidos_estoque', on_message_callback=on_request)
    
    channel.start_consuming()

if __name__ == "__main__":
    iniciar_servidor()