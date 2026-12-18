import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from google import genai
from google.genai import types

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = FastAPI()

# Permite que o HTML do site converse com o servidor Python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Em produção, troque pelo domínio da Odara
    allow_methods=["*"],
    allow_headers=["*"],
)

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
CONTEXTO_ODARA = (BASE_DIR / "odara_info.txt").read_text(encoding="utf-8")

# Canais oficiais (os mesmos da base de conhecimento odara_info.txt)
SITE_URL = "https://www.alfajoresodara.com.br/"
WHATSAPP_URL = "https://wa.me/555195983800"

# Memória de sessão por cliente (em produção, use banco de dados ou Redis)
sessoes = {}

class MensagemEntrada(BaseModel):
    user_id: str
    conteudo: str
    tipo: str = "texto"  # "botao" ou "texto"

BOTAO_MENU = {"id": "voltar_menu", "label": "⬅️ Menu Principal"}

BOTOES_MENU = [
    {"id": "ver_produtos", "label": "📋 Ver Sabores"},
    {"id": "como_comprar", "label": "🛍️ Como Comprar"},
    {"id": "falar_humano", "label": "👩🏻‍💻 Falar com Atendente"},
]

# Respostas fixas dos botões, alinhadas com a base de conhecimento
RESPOSTAS_BOTOES = {
    "ver_produtos": {
        "texto": f"Confira todas as nossas linhas e sabores em nosso site 💛\n{SITE_URL}",
        "botoes": [{"id": "como_comprar", "label": "🛍️ Como Comprar"}, BOTAO_MENU],
    },
    "como_comprar": {
        "texto": (
            "É bem simples, Odaralover! Acesse nosso site, escolha seus produtos, "
            "adicione ao carrinho e siga as etapas de finalização 💛\n"
            f"{SITE_URL}"
        ),
        "botoes": [BOTAO_MENU],
    },
    "falar_humano": {
        "texto": (
            "Para falar com nossa equipe, entre em contato pelo nosso WhatsApp oficial:\n"
            f"{WHATSAPP_URL}"
        ),
        "botoes": [BOTAO_MENU],
    },
}

# Quantas mensagens antigas (cliente + bot) mandamos para a LLM.
# Limitar evita que conversas longas fiquem lentas e caras.
MAX_HISTORICO = 20

def perguntar_llm(pergunta: str, historico: list) -> str:
    # Monta a conversa: mensagens anteriores + a pergunta nova
    conversa = [
        types.Content(role=m["role"], parts=[types.Part(text=m["texto"])])
        for m in historico
    ]
    conversa.append(types.Content(role="user", parts=[types.Part(text=pergunta)]))

    try:
        resposta = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=conversa,
            config=types.GenerateContentConfig(
                system_instruction=CONTEXTO_ODARA,
                temperature=0.3,  # Baixa criatividade para evitar inventar dados
            ),
        )
        texto = resposta.text
    except Exception as erro:
        print(f"Erro ao chamar o Gemini: {erro}")
        texto = None

    if not texto:
        # Não salva no histórico, para não "ensinar" a falha ao modelo
        return (
            "Desculpe, tive um probleminha para responder agora. Pode tentar de novo "
            f"ou falar com nossa equipe pelo WhatsApp: {WHATSAPP_URL}"
        )

    # Guarda a troca no histórico do cliente
    historico.append({"role": "user", "texto": pergunta})
    historico.append({"role": "model", "texto": texto})
    del historico[:-MAX_HISTORICO]  # mantém só as mensagens mais recentes
    return texto

@app.get("/")
def pagina_chat():
    # Serve a página do chat em http://127.0.0.1:8000
    return FileResponse(BASE_DIR.parent / "frontend" / "index.html")

@app.post("/chat")
def responder(msg: MensagemEntrada):
    uid = msg.user_id
    entrada = msg.conteudo.strip()

    if uid not in sessoes:
        sessoes[uid] = {"historico": []}

    sessao = sessoes[uid]

    # Atalho global: voltar ao início a qualquer momento
    if entrada in ("inicio", "voltar_menu"):
        return {
            "texto": "Olá, Odaralover! Bem-vindo à Odara 💛 Escolha uma opção abaixo ou digite sua dúvida:",
            "botoes": BOTOES_MENU,
        }

    # --- BOTÕES: respostas fixas que direcionam aos canais oficiais ---
    if msg.tipo == "botao" and entrada in RESPOSTAS_BOTOES:
        return RESPOSTAS_BOTOES[entrada]

    # --- ROTA DA LLM (TEXTO LIVRE) ---
    resposta_ia = perguntar_llm(entrada, sessao["historico"])
    return {"texto": resposta_ia, "botoes": [BOTAO_MENU]}
