import pika
import uuid
import json
import time

NOME_ESTACAO = "ESTACAO_MOTOR_01"

# ==============================================================================
# RELÓGIO LÓGICO DE LAMPORT (Mantido para mostrar a ordem causal)
# ==============================================================================
relogio_lamport = 0

def tick_enviar():
    global relogio_lamport
    relogio_lamport += 1
    return relogio_lamport

def tick_receber(relogio_mensagem):
    global relogio_lamport
    relogio_lamport = max(relogio_lamport, relogio_mensagem) + 1
    return relogio_lamport

# ==============================================================================
# INTEGRAÇÃO COM RABBITMQ (Padrão RPC)
# ==============================================================================
class EstacaoRPCClient(object):
    def __init__(self):
        # Conecta no RabbitMQ local
        self.connection = pika.BlockingConnection(pika.ConnectionParameters(host='localhost'))
        self.channel = self.connection.channel()

        # Cria uma fila exclusiva e temporária para receber as respostas
        result = self.channel.queue_declare(queue='', exclusive=True)
        self.callback_queue = result.method.queue

        # Escuta a fila temporária
        self.channel.basic_consume(
            queue=self.callback_queue,
            on_message_callback=self.on_response,
            auto_ack=True)

        self.response = None
        self.corr_id = None

    def on_response(self, ch, method, props, body):
        # Verifica se a resposta recebida é do mesmo ID da requisição que fizemos
        if self.corr_id == props.correlation_id:
            self.response = json.loads(body)

    def solicitar(self, msg_dict):
        self.response = None
        # Gera um ID único para esta requisição (Correlation ID)
        self.corr_id = str(uuid.uuid4())
        
        # Publica a mensagem na fila do estoque
        self.channel.basic_publish(
            exchange='',
            routing_key='fila_pedidos_estoque',
            properties=pika.BasicProperties(
                reply_to=self.callback_queue, # Diz para o servidor onde responder
                correlation_id=self.corr_id,  # Assinatura da mensagem
            ),
            body=json.dumps(msg_dict))
        
        # Espera ativamente até a resposta chegar
        while self.response is None:
            self.connection.process_data_events(time_limit=None)
        return self.response

def iniciar_cliente():
    print(f"[{NOME_ESTACAO}] Conectando ao RabbitMQ...")
    cliente_rpc = EstacaoRPCClient()
    
    mensagens_trabalho = [
        {"tipo": "COMANDO", "acao": "SOLICITAR_PECA", "dados": {"peca": "MOTOR"}},
        {"tipo": "COMANDO", "acao": "SOLICITAR_PECA", "dados": {"peca": "RODAS"}},
        {"tipo": "COMANDO", "acao": "CONSULTAR_SALDO"}
    ]
    
    for msg in mensagens_trabalho:
        print(f"\n--------------------------------------------------")
        tempo_envio = tick_enviar()
        msg['relogio_lamport'] = tempo_envio
        msg['origem'] = NOME_ESTACAO
        
        print(f"[{NOME_ESTACAO} | LC:{tempo_envio}] Enviando via RabbitMQ: {msg['acao']}")
        
        # Faz a chamada RPC via Mensageria
        resposta = cliente_rpc.solicitar(msg)
        
        tempo_recebimento = tick_receber(resposta.get('relogio_lamport', 0))
        print(f"[{NOME_ESTACAO} | LC:{tempo_recebimento}] Resposta: {resposta['status']} - {resposta.get('mensagem') or resposta.get('dados')}")
        
        time.sleep(2)

if __name__ == "__main__":
    iniciar_cliente()