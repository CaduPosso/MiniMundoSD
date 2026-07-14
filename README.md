# MiniMundo SD

Este projeto é uma implementação simples de um sistema distribuído em Python para demonstrar conceitos fundamentais de comunicação entre processos, filas de mensagens, relógios lógicos de Lamport, RPC e tolerância a falhas.

O objetivo é simular um ambiente onde estações de trabalho solicitam peças de um serviço de estoque, que processa os pedidos de forma distribuída.

---

## 1. Visão Geral

O projeto contém quatro componentes principais:

- Estações clientes: responsáveis por enviar pedidos ao serviço de estoque.
- Servidor de estoque: processa pedidos de reserva e consulta de saldo.
- Servidor de estoque backup: funciona como backup em caso de falha do servidor principal.
- Serviço de nomes: registra e disponibiliza informações de localização dos serviços.

A implementação usa:

- RabbitMQ para comunicação assíncrona entre cliente e servidor.
- RPC (Remote Procedure Call) para modelar requisições e respostas.
- Relógio lógico de Lamport para mostrar a ordem causal dos eventos.
- Algoritmo de eleição simplificado (Bully) no backup.

---

## 2. Arquitetura do Projeto

### Componentes

- [estacao_cliente.py](estacao_cliente.py)
  - Cliente principal.
  - Envia mensagens de solicitação de peça e consulta de saldo.

- [estacao_cliente2.py](estacao_cliente2.py)
  - Segundo cliente, com o mesmo comportamento da estação 1.

- [servidor_estoque.py](servidor_estoque.py)
  - Servidor principal de estoque.
  - Recebe pedidos via RabbitMQ, atualiza o estoque e responde ao cliente.

- [servidor_estoque_backup.py](servidor_estoque_backup.py)
  - Servidor de backup.
  - Monitora o servidor principal e assume o papel de líder caso ele falhe.

- [servico_nomes.py](servico_nomes.py)
  - Serviço de nomes.
  - Mantém um registro de serviços e sua localização (IP/porta).

---

## 3. Como o Sistema Funciona

### Fluxo principal

1. Uma estação cliente monta uma mensagem com uma ação, como:
   - SOLICITAR_PECA
   - CONSULTAR_SALDO

2. A estação publica a mensagem na fila de pedidos do estoque via RabbitMQ.

3. O servidor de estoque recebe a mensagem, processa a solicitação e envia uma resposta de volta ao cliente.

4. A estação exibe o resultado e o relógio lógico atualizado.

### Exemplo de operações

- Ao solicitar uma peça, o estoque verifica se o item existe e se há saldo disponível.
- Se houver saldo, a peça é reservada e o saldo é reduzido.
- Se não houver saldo, a resposta indica falha.
- Ao consultar o saldo, o sistema retorna o estado atual do estoque.

---

## 4. Conceitos Demonstrados

### 4.1 RPC

O cliente envia uma requisição e aguarda uma resposta. Isso é feito com:

- correlation_id
- reply_to

Essas propriedades permitem associar a resposta à requisição correta.

### 4.2 Relógio Lógico de Lamport

Cada evento incrementa o relógio lógico. Isso ajuda a manter uma noção de ordem causal entre eventos distribuídos.

### 4.3 Tolerância a Falhas

O servidor de backup monitora o servidor principal. Se o principal parar de responder, o backup assume o controle e passa a atender os clientes.

### 4.4 Service Discovery

O serviço de nomes funciona como um diretório central de serviços. Ele permite registrar e consultar endereços de serviços sem necessidade de configuração fixa.

---

## 5. Requisitos

Antes de executar o projeto, certifique-se de ter instalado:

- Python 3.x
- RabbitMQ
- Biblioteca Python: pika

### Instalação da dependência

```bash
pip install pika
```

---

## 6. Como Executar

### Passo 1: Iniciar o RabbitMQ

Certifique-se de que o RabbitMQ esteja rodando localmente.

### Passo 2: Iniciar o Serviço de Nomes

```bash
python servico_nomes.py
```

### Passo 3: Iniciar o Servidor de Estoque

```bash
python servidor_estoque.py
```

### Passo 4: Iniciar o Servidor Backup (opcional)

```bash
python servidor_estoque_backup.py
```

### Passo 5: Iniciar as Estações

Em terminais separados:

```bash
python estacao_cliente.py
```

```bash
python estacao_cliente2.py
```

---

## 7. Estrutura de Mensagens

As mensagens enviadas entre os componentes são em formato JSON e possuem campos como:

```json
{
  "tipo": "COMANDO",
  "acao": "SOLICITAR_PECA",
  "dados": {
    "peca": "MOTOR"
  },
  "relogio_lamport": 1,
  "origem": "ESTACAO_01"
}
```

As respostas seguem um formato semelhante, com status e mensagem.

---

## 8. Exemplo de Saída Esperada

Ao executar as estações, você poderá ver mensagens como:

```text
[ESTACAO_01 | LC:1] Enviando via RabbitMQ: SOLICITAR_PECA
[LC:2] Pedido de ESTACAO_01 processado via RabbitMQ.
[ESTACAO_01 | LC:3] Resposta: SUCESSO - Peça MOTOR reservada. Saldo: 9
```

---

## 9. Observações Importantes

- O projeto é didático e simplificado.
- O foco está em demonstrar conceitos de sistemas distribuídos.
- A implementação pode ser expandida para incluir mais recursos, como persistência do estoque, filas adicionais, tolerância a falhas mais robusta e autenticação.

---

## 10. Objetivo Educacional

Este projeto serve como material de estudo para entender:

- comunicação entre processos distribuídos;
- sistemas com múltiplos nós;
- uso de filas de mensagens;
- coordenação entre serviços;
- estratégias de recuperação de falhas.

---

## 11. Resumo

O MiniMundo SD é um exemplo prático de um sistema distribuído simples onde clientes, servidores e serviços de nomes cooperam para processar requisições de estoque. Ele ilustra, de forma intuitiva, vários conceitos importantes usados em sistemas reais.
