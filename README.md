# Project Jarvis

**Agente de IA on-premise para otimizar a gestão e eficiência do setor de TI.**

O Jarvis é o cérebro central das operações: lê dados de múltiplas fontes, gera alertas proativos e fornece insights contextuais. O sistema **não depende de APIs de LLM externas** para dados sensíveis — utiliza modelo local via Ollama.

---

## Tech Stack

| Componente      | Tecnologia                          |
|-----------------|-------------------------------------|
| Linguagem       | Python 3.11+                        |
| Framework Web   | FastAPI                             |
| Orquestração IA | LangChain                           |
| LLM Local       | Ollama (Llama 3, Mistral, etc.)     |
| Banco Vetorial  | ChromaDB                            |
| Tarefas         | Celery + Redis                      |

---

## Módulos de Integração

| Módulo        | Função                                         |
|---------------|-------------------------------------------------|
| **GLPI_Agent**| API REST — chamados, SLAs, atualização status  |
| **SEI_Agent** | Playwright — automação web, caixa, PDFs        |
| **Email_Agent**| IMAP/SMTP — monitorar caixa, enviar alertas  |
| **Notes_Agent**| Diretório local — parse Markdown (Obsidian)   |
| **Telegram_Agent** | Bot — receber comandos, enviar alertas |
| **Calendar_Agent**| .ics/CalDAV — leitura de eventos            |

---

## Quick Start

### Pré-requisitos

- Docker & Docker Compose
- (Opcional) GPU NVIDIA para Ollama

### Rodar com Docker

```bash
# Clone e entre no projeto
cd Jarvis

# Subir todos os serviços
docker compose up -d

# Baixar modelo no Ollama (primeira vez)
docker exec jarvis-ollama ollama pull llama3.2
```

- **API FastAPI:** http://localhost:9992
- **Dashboard:** http://localhost:9992/dashboard
- **Docs:** http://localhost:9992/docs
- **Health:** http://localhost:9992/health

### Variáveis de Ambiente

Copie `.env.example` para `.env` e configure:

```bash
cp .env.example .env
```

---

## Estrutura do Projeto

```
Jarvis/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
├── README.md
├── docs/
│   └── ARCHITECTURE.md
├── data/                 # Dados persistentes (ChromaDB, etc.)
└── src/
    ├── main.py           # FastAPI app
    ├── config.py         # Settings
    ├── celery_app.py     # Celery config
    ├── api/              # Endpoints
    ├── domain/           # Entidades e contratos
    ├── infrastructure/   # LLM, vector store
    ├── integrations/     # Agentes (GLPI, SEI, Email, Notes, Telegram, Calendar)
    └── tasks/            # Celery tasks
```

---

## Notes_Agent (Obsidian)

O vault padrão é `./data/obsidian_vault`. Para usar seu vault do Obsidian:

1. Aponte `OBSIDIAN_VAULT_PATH` no `.env` para o caminho do seu vault
2. Ou monte o volume no `docker-compose.yml` (ex.: `./meu_vault:/app/data/obsidian_vault`)

### Embeddings (obrigatório)

Para indexar no ChromaDB, baixe o modelo de embeddings no Ollama:

```bash
docker exec jarvis-ollama ollama pull nomic-embed-text
```

## Telegram Bot

1. Crie um bot em [@BotFather](https://t.me/BotFather) e obtenha o token
2. Configure `TELEGRAM_BOT_TOKEN` no `.env`
3. Registre o webhook (substitua pela URL pública e porta exposta):

```bash
curl -X POST "http://localhost:9992/webhooks/telegram/set-webhook" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://SEU_DOMINIO/webhooks/telegram"}'
```

Comandos: `/start`, `/help`, `/status`

## Email (IMAP + SMTP)

- **IMAP**: leitura (imap.gmail.com:993)
- **SMTP**: envio (smtp.gmail.com:465 ou 587)
- Gmail: use senha de app em vez da senha normal

## SEI

- `SEI_ORGANIZATION`: valor do `<option value="X">` (ex: "8" para HMMG)
- Para Playwright em Docker: adicione `playwright install chromium` no Dockerfile

## GLPI

- **Basic Auth**: `GLPI_USER` + `GLPI_PASSWORD` (como no Postman)
- **Alternativo**: `GLPI_APP_TOKEN` + `GLPI_USER_TOKEN`
- Endpoints: `GET /glpi/ticket/{id}`, `GET /glpi/tickets/open`
- Se o GLPI estiver em rede interna (`centralrmg.hmmg.local`), o container precisa acessá-lo. Em redes corporativas, use `network_mode: host` ou `extra_hosts` no docker-compose.

## Próximos Passos

1. Implementar alertas proativos com base em chamados GLPI
