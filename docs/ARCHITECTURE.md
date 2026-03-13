# Arquitetura - Project Jarvis

## Visão Geral

O Jarvis segue **Clean Architecture** com agentes desacoplados e orquestração via Celery. O LLM roda localmente via Ollama.

```
┌─────────────────────────────────────────────────────────────────┐
│                        API Layer (FastAPI)                       │
│  /health  /webhooks/whatsapp  /api/...                           │
└─────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Application / Use Cases                       │
│  (Orquestração de agentes, geração de insights)                  │
└─────────────────────────────────────────────────────────────────┘
                                    │
        ┌───────────────────────────┼───────────────────────────┐
        ▼                           ▼                           ▼
┌───────────────┐         ┌─────────────────┐         ┌─────────────────┐
│ Integrations  │         │ Infrastructure  │         │ Celery Tasks    │
│ GLPI | SEI    │         │ LLM (Ollama)    │         │ (Background)    │
│ Email| Notes  │         │ Vector (Chroma) │         │ Beat (Schedule) │
│ WhatsApp|Cal  │         │                 │         │                 │
└───────────────┘         └─────────────────┘         └─────────────────┘
        │                           │                           │
        └───────────────────────────┼───────────────────────────┘
                                    ▼
                    ┌───────────────────────────────┐
                    │  External Services            │
                    │  GLPI | SEI | IMAP | Ollama   │
                    │  Redis | ChromaDB             │
                    └───────────────────────────────┘
```

## Camadas

### Domain

- **entities.py**: Alert, Document, enums (AlertPriority)
- Interfaces para repositórios e serviços externos

### Application

- Use cases que orquestram agentes e infraestrutura
- Regras de negócio

### Infrastructure

- **llm.py**: ChatOllama (LangChain)
- **vector_store.py**: ChromaDB persistente

### Integrations

Cada agente herda `BaseAgent` e implementa:

- `connect()` / `disconnect()`
- Métodos específicos (ex: `get_open_tickets`, `fetch_recent_mails`)

Agentes são injetados onde necessário — sem acoplamento direto entre si.

## Fluxo de Dados

1. **Celery Beat** dispara tarefas (ex.: a cada 15 min)
2. **Celery Worker** executa a tarefa e chama o agente correspondente
3. Dados são normalizados em entidades de domínio
4. Conteúdo relevante é enviado para ChromaDB
5. LLM gera insights com contexto do vector store

## Docker

| Serviço       | Porta | Descrição                    |
|---------------|-------|------------------------------|
| api           | 9992  | FastAPI (principal)          |
| redis         | 6379  | Broker/backend Celery        |
| ollama        | 11434 | LLM local                    |
| celery-worker | -     | Processa tarefas em background |
| celery-beat   | -     | Agendador de tarefas         |
