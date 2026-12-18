# 🍫 Odara Bot de Atendimento

Chatbot de atendimento da **Odara Alfajores**. Ele responde dúvidas frequentes dos clientes com inteligência artificial (Google Gemini) e direciona cada pessoa para o canal certo: o site para compras e o WhatsApp para atendimento humano.

## Contexto do projeto

Este projeto nasceu nas atividades práticas da **Residência de Software HBR**, com foco em inovação, desenvolvimento de software e soluções para o mercado real.

## Objetivo

Criar um canal de atendimento inteligente, ágil e humanizado que tire as dúvidas frequentes dos clientes, oriente as compras e reduza a demanda repetitiva da equipe de atendimento.

## Funcionalidades

- **Menu de botões** com respostas rápidas:
  - **Ver Sabores**: envia o link do site com todas as linhas e sabores.
  - **Como Comprar**: explica como comprar pelo site.
  - **Falar com Atendente**: envia o link do WhatsApp oficial.
- **Perguntas em texto livre** respondidas pelo Gemini, usando somente a base de conhecimento da Odara.
- **Base de conhecimento** com tom de voz, regras de atendimento, canais oficiais e 60 perguntas frequentes em 9 categorias.
- **Histórico da conversa:** o bot lembra das últimas 20 mensagens de cada cliente, para manter o contexto.
- **Respostas seguras:** temperatura baixa no modelo e regras explícitas para que o bot não invente preços, sabores ou prazos.

## Como funciona

```mermaid
flowchart TD
    A(["Cliente abre o chat"]) --> B["Menu inicial"]
    B --> C{"Botão ou texto livre?"}
    C -->|Botão| D{"Qual botão?"}
    C -->|Texto livre| E["Gemini + base de conhecimento"]
    D -->|Ver Sabores| F["Link do site"]
    D -->|Como Comprar| G["Orientação + link do site"]
    D -->|Falar com Atendente| H["Link do WhatsApp"]
    E --> I{"Sabe responder?"}
    I -->|Sim| J["Resposta ao cliente"]
    I -->|Não| H
```

## Tecnologias

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3 |
| Backend | [FastAPI](https://fastapi.tiangolo.com/) + Uvicorn |
| Inteligência artificial | Google Gemini (`gemini-3.5-flash-lite`) via `google-genai` |
| Frontend | HTML, CSS e JavaScript puros |
| Controle de versão | Git e GitHub |

## Estrutura do projeto

```
Odara_bot_atendimento/
├── backend/
│   ├── main.py            # Servidor FastAPI: botões, rota /chat e integração com o Gemini
│   ├── odara_info.txt     # Base de conhecimento usada como instrução do modelo
│   ├── requirements.txt   # Dependências Python
│   └── .env               # Chave da API (não vai para o Git)
├── frontend/
│   └── index.html         # Tela do chat
└── README.md
```

## Como rodar localmente

### 1. Pré-requisitos

- Python 3.10 ou superior
- Uma chave da API do Gemini, que pode ser gerada gratuitamente no [Google AI Studio](https://aistudio.google.com/apikey)

### 2. Instalar as dependências

```bash
git clone https://github.com/Brunavizzotto/Odara_bot_atendimento.git
cd Odara_bot_atendimento

python -m venv .venv
source .venv/bin/activate      # No Windows: .venv\Scripts\activate

pip install -r backend/requirements.txt
```

### 3. Configurar a chave da API

Crie o arquivo `backend/.env` com o conteúdo abaixo:

```env
GEMINI_API_KEY=sua_chave_aqui
```

> ⚠️ Nunca faça commit do arquivo `.env`. Ele já está listado no `.gitignore`.

### 4. Iniciar o servidor

```bash
cd backend
uvicorn main:app --reload
```

Depois, abra **http://127.0.0.1:8000** no navegador.

## API

### `POST /chat`

Recebe uma mensagem do cliente e devolve a resposta do bot.

**Corpo da requisição:**

```json
{
  "user_id": "cliente_abc123",
  "conteudo": "Vocês têm alfajor sem açúcar?",
  "tipo": "texto"
}
```

| Campo | Descrição |
|---|---|
| `user_id` | Identificador da conversa do cliente |
| `conteudo` | Texto digitado ou `id` do botão clicado |
| `tipo` | `"texto"` para mensagem digitada ou `"botao"` para clique em botão |

**Resposta:**

```json
{
  "texto": "Sim! Nossa Linha Zero possui alfajores com zero adição de açúcares e zero lactose. 💛",
  "botoes": [{ "id": "voltar_menu", "label": "⬅️ Menu Principal" }]
}
```

### `GET /`

Serve a página do chat (`frontend/index.html`).

## Como atualizar as respostas do bot

Todo o conhecimento do bot fica em [`backend/odara_info.txt`](backend/odara_info.txt). Para incluir ou mudar uma resposta, edite esse arquivo seguindo o padrão das FAQs existentes e reinicie o servidor.

Os links do site e do WhatsApp usados nos botões ficam nas constantes `SITE_URL` e `WHATSAPP_URL`, no início do [`backend/main.py`](backend/main.py).

## Próximos passos

- [ ] Salvar as conversas em banco de dados (hoje elas ficam só na memória e se perdem quando o servidor reinicia)
- [ ] Registrar métricas de atendimento para montar um dashboard de indicadores
- [ ] Coletar a satisfação do cliente com 👍/👎 após as respostas
- [ ] Restringir o CORS ao domínio oficial da Odara antes de ir para produção
- [ ] Tornar a URL da API configurável no frontend
- [ ] Publicar o bot em um servidor e integrar ao site da Odara

## 👥 Equipe

- **Bruna Vizzotto**
- **Kauane Carvalho**

Projeto realizado por iniciativa da **Residência de Software HBR**.
