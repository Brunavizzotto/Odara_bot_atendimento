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

# Memória de sessão por cliente (em produção, use banco de dados ou Redis)
sessoes = {}

class MensagemEntrada(BaseModel):
    user_id: str
    conteudo: str
    tipo: str = "texto"  # "botao" ou "texto"

BOTOES_MENU = [
    {"id": "ver_cardapio", "label": "📋 Ver Cardápio"},
    {"id": "fazer_pedido", "label": "🛍️ Fazer Pedido"},
    {"id": "falar_humano", "label": "👩🏻‍💻 Falar com Atendente"},
]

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
        return "Desculpe, tive um probleminha para responder agora. Pode tentar de novo ou falar com nossa atendente?"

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
        sessoes[uid] = {"estado": "MENU", "pedido": {}, "historico": []}

    sessao = sessoes[uid]
    estado = sessao["estado"]

    # Atalho global: voltar ao início a qualquer momento
    if entrada in ("inicio", "voltar_menu"):
        sessao["estado"] = "MENU"
        sessao["pedido"] = {}
        return {
            "texto": "Olá! Bem-vindo à Odara 🍫 Escolha uma opção abaixo ou digite sua dúvida:",
            "botoes": BOTOES_MENU,
        }

    # --- FLUXO DE BOTÕES (MÁQUINA DE ESTADOS) ---

    if estado == "MENU" and msg.tipo == "botao":
        if entrada == "ver_cardapio":
            return {
                "texto": (
                    "Nossos alfajores artesanais:\n"
                    "• Doce de Leite — R$ 10\n"
                    "• Ninho com Nutella — R$ 12\n"
                    "• Meio Amargo c/ Frutas Vermelhas — R$ 12\n"
                    "• Caixa Presente (6 un.) — R$ 65"
                ),
                "botoes": [
                    {"id": "fazer_pedido", "label": "🛍️ Fazer Pedido"},
                    {"id": "voltar_menu", "label": "⬅️ Menu Principal"},
                ],
            }

        if entrada == "fazer_pedido":
            sessao["estado"] = "ESCOLHENDO_ENTREGA"
            return {
                "texto": "Como você prefere receber seus alfajores?",
                "botoes": [
                    {"id": "Entrega (Delivery)", "label": "🛵 Entrega"},
                    {"id": "Retirada no local", "label": "🏪 Retirada"},
                    {"id": "voltar_menu", "label": "⬅️ Cancelar"},
                ],
            }

        if entrada == "falar_humano":
            return {
                "texto": "Certo! Nossa equipe já foi avisada e continuará seu atendimento em instantes.",
                "botoes": [{"id": "voltar_menu", "label": "⬅️ Voltar ao Início"}],
            }

    elif estado == "ESCOLHENDO_ENTREGA":
        sessao["pedido"]["modalidade"] = entrada
        sessao["estado"] = "AGUARDANDO_SABORES"
        return {
            "texto": "Perfeito! Agora digite os sabores e quantidades desejadas (ex: 3 Doce de Leite, 2 Ninho):",
            "botoes": [{"id": "voltar_menu", "label": "⬅️ Cancelar"}],
        }

    elif estado == "AGUARDANDO_SABORES":
        sessao["pedido"]["itens"] = entrada
        sessao["estado"] = "CONFIRMACAO"
        mod = sessao["pedido"]["modalidade"]
        return {
            "texto": f"Confira seu pedido:\n• Modalidade: {mod}\n• Itens: {entrada}\n\nPodemos confirmar?",
            "botoes": [
                {"id": "confirmar", "label": "✅ Confirmar Pedido"},
                {"id": "voltar_menu", "label": "✏️ Cancelar"},
            ],
        }

    elif estado == "CONFIRMACAO" and entrada == "confirmar":
        # Aqui você pode salvar o pedido no banco ou disparar um aviso/WhatsApp para a loja
        sessao["estado"] = "MENU"
        return {
            "texto": "Pedido recebido! Nossa equipe vai confirmar o valor final e o pagamento com você.",
            "botoes": [{"id": "voltar_menu", "label": "⬅️ Novo Atendimento"}],
        }

    # --- ROTA DA LLM (TEXTO LIVRE FORA DO PEDIDO) ---
    resposta_ia = perguntar_llm(entrada, sessao["historico"])
    return {
        "texto": resposta_ia,
        "botoes": [
            {"id": "fazer_pedido", "label": "🛍️ Fazer Pedido"},
            {"id": "voltar_menu", "label": "⬅️ Menu Principal"},
        ],
    }