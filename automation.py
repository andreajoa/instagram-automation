from __future__ import annotations

import asyncio
import html
import os
import random
import secrets
import time
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional, Tuple

import requests
import json
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse

load_dotenv()

Sentimento = Literal["positivo", "neutro", "negativo"]
Estagio = Literal[
    "abertura",
    "engajamento",
    "qualificacao",
    "apresentacao",
    "fechamento",
    "objecoes",
    "handoff",
    "encerrado",
]


@dataclass
class BANT:
    budget: Optional[str] = None
    authority: Optional[str] = None
    need: Optional[str] = None
    timeline: Optional[str] = None

    def missing_fields(self) -> List[str]:
        missing: List[str] = []
        if not self.budget:
            missing.append("budget")
        if not self.authority:
            missing.append("authority")
        if not self.need:
            missing.append("need")
        if not self.timeline:
            missing.append("timeline")
        return missing


@dataclass
class ConversationEvent:
    created_at: float
    sender: Literal["lead", "bot", "humano", "system"]
    message: str
    estagio: Optional[Estagio] = None
    sentimento: Optional[Sentimento] = None


@dataclass
class LeadState:
    instagram_id: str
    lead_score: int = 0
    temperatura: Literal["hot", "warm", "cold"] = "cold"
    status: Literal["ativo", "convertido", "perdido"] = "ativo"
    estagio: Estagio = "abertura"
    bant: BANT = field(default_factory=BANT)
    history: List[ConversationEvent] = field(default_factory=list)
    opted_out: bool = False
    escalated: bool = False
    bot_message_timestamps: List[float] = field(default_factory=list)
    followup_count: int = 0
    last_lead_message_at: Optional[float] = None
    last_bot_message_at: Optional[float] = None
    message_count_total: int = 0
    conversation_started_at: float = field(default_factory=lambda: time.time())

    def can_send_bot_message(self, now: float, max_per_hour: int) -> bool:
        cutoff = now - 3600
        self.bot_message_timestamps = [t for t in self.bot_message_timestamps if t >= cutoff]
        return len(self.bot_message_timestamps) < max_per_hour

    def mark_bot_message_sent(self, now: float) -> None:
        self.bot_message_timestamps.append(now)
        self.last_bot_message_at = now

    def append_event(
        self,
        sender: Literal["lead", "bot", "humano", "system"],
        message: str,
        *,
        estagio: Optional[Estagio] = None,
        sentimento: Optional[Sentimento] = None,
    ) -> None:
        self.history.append(
            ConversationEvent(
                created_at=time.time(),
                sender=sender,
                message=message,
                estagio=estagio,
                sentimento=sentimento,
            )
        )
        self.message_count_total += 1


app = FastAPI(title="Closer AI Instagram Bot (GLM-4.7)")

LEADS: Dict[str, LeadState] = {}
OAUTH_STATE: Dict[str, Optional[str]] = {
    "state": None,
    "access_token": None,
    "page_id": None,
    "page_access_token": None,
    "ig_user_id": None,
    "connected_at": None,
}

# Persist OAuth state so the connected account survives restarts
OAUTH_STATE_FILE = "oauth_state.json"


def load_oauth_state() -> None:
    try:
        if os.path.exists(OAUTH_STATE_FILE):
            with open(OAUTH_STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                for k in list(OAUTH_STATE.keys()):
                    if k in data:
                        OAUTH_STATE[k] = data[k]
            print("✅ Loaded OAuth state from", OAUTH_STATE_FILE)
    except Exception as e:
        print("⚠️ Failed to load OAuth state:", e)


def save_oauth_state() -> None:
    try:
        with open(OAUTH_STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(OAUTH_STATE, f, ensure_ascii=False, indent=2)
        print("✅ Saved OAuth state to", OAUTH_STATE_FILE)
    except Exception as e:
        print("⚠️ Failed to save OAuth state:", e)


# Load persisted state at startup (if present)
load_oauth_state()

POSITIVE_MARKERS = ["sim", "show", "massa", "legal", "interessante", "bora", "top", "🔥", "😄", "😍", "🚀"]
NEUTRAL_MARKERS = ["talvez", "vou pensar", "depois", "me fala mais", "entendi", "ok", "hmm"]
NEGATIVE_MARKERS = [
    "não",
    "nao",
    "não quero",
    "nao quero",
    "já tenho",
    "ja tenho",
    "não me interessa",
    "nao me interessa",
    "chato",
    "spammer",
    "me deixa",
    "sai",
]

OPTOUT_MARKERS = ["pare", "parar", "stop", "não me chama", "nao me chama", "me deixa", "sai", "cancelar"]
OBJECTION_MAP: List[Tuple[List[str], str]] = [
    (
        ["não tenho tempo", "nao tenho tempo", "sem tempo", "correria"],
        "Entendo total! Por isso mesmo é 15min, direto ao ponto. E o que vou te mostrar vai justamente te economizar tempo depois. Sexta de manhã rola?",
    ),
    (
        ["não tenho dinheiro", "nao tenho dinheiro", "sem grana", "apertado"],
        "Te entendo! Muitos clientes meus pensaram assim no início. Mas te falar: o custo de NÃO fazer é bem maior. Depois de 6 meses sem estratégia, quanto dinheiro tu deixa de ganhar? Vale uma call rápida pra entender as opções.",
    ),
    (
        ["vou pensar", "deixa eu pensar", "preciso pensar"],
        "Claro, super normal pensar! Só uma coisa: 90% das pessoas que 'vão pensar' acabam não fazendo nada e daqui 6 meses estão no mesmo lugar. A call é sem compromisso — bora marcar 15min pra tu sair com clareza?",
    ),
    (
        ["já tentei", "ja tentei", "não deu certo", "nao deu certo"],
        "Cara, essa eu escuto MUITO. E sabe qual o problema? A maioria tenta do jeito errado. É tipo aprender inglês com professor ruim — não é que não funciona, é que o método tava errado. Deixa eu te mostrar a diferença em 15min?",
    ),
    (
        ["quanto custa", "preço", "valor", "quanto é"],
        "Boa pergunta! Depende do que faz sentido pro teu momento. Tenho opções de R$X até R$Y. Mas antes de falar de preço, preciso entender teu cenário pra não te oferecer algo que não serve. Me responde rapidinho: hoje tu já investe algo em marketing?",
    ),
    (
        ["não confio", "nao confio", "vendedor", "venda"],
        "Eu te entendo demais — também odeio vendedor chato 😅 Por isso minha abordagem é outra: eu só trabalho com quem faz sentido. Se numa conversa rápida eu ver que não é pra ti, eu mesmo vou falar. Combinado?",
    ),
    (
        ["preciso falar", "meu sócio", "meu socio", "minha esposa", "meu marido"],
        "Show! Faz total sentido. Quer que eu marque um horário e tu chama essa pessoa pra participar também, ou prefere alinhar antes e depois a gente marca?",
    ),
    (
        ["tô sem cabeça", "to sem cabeça", "agora não", "agora nao"],
        "Te entendo! Tá numa correria. Quando tu acha que vai estar mais tranquilo? Posso te chamar semana que vem?",
    ),
    (
        ["não vejo resultado", "nao vejo resultado", "rede social não funciona", "rede social nao funciona"],
        "Entendo! Mas será que o problema não é a estratégia? Porque meus clientes tavam achando a mesma coisa… até aplicarem o método certo. Vale 15min pra eu te mostrar onde geralmente trava e o que destrava?",
    ),
    (
        ["já tenho agência", "ja tenho agencia", "já tenho agência", "tenho agência", "tenho agencia"],
        "Ah legal! E como tá sendo a experiência? Tá batendo as metas que vocês combinaram? Pergunto porque muitos clientes meus vinham de outras agências e não tavam tendo resultado…",
    ),
]

ESCALATION_TRIGGERS = {
    "pedido_explicito": ["quero falar com alguém", "quero falar com alguem", "me passa pra pessoa", "falar com humano", "atendente"],
    "hot_lead": ["vou comprar", "fecha comigo", "me manda o pix", "pix", "cartão", "cartao"],
    "reclamacao": ["não funcionou", "nao funcionou", "problema", "devolver dinheiro", "reclamação", "reclamacao"],
    "tecnico": ["api", "integração", "integracao", "como configura", "webhook"],
}


def now_ts() -> float:
    return time.time()


def iso_utc(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def normalize(text: str) -> str:
    return " ".join(text.strip().lower().split())


def analyze_sentiment(message: str) -> Sentimento:
    m = normalize(message)
    if any(marker in m for marker in NEGATIVE_MARKERS):
        return "negativo"
    if any(marker in m for marker in POSITIVE_MARKERS):
        return "positivo"
    if any(marker in m for marker in NEUTRAL_MARKERS):
        return "neutro"
    return "neutro"


def detect_opt_out(message: str) -> bool:
    m = normalize(message)
    return any(marker in m for marker in OPTOUT_MARKERS)


def detect_objection(message: str) -> Optional[str]:
    m = normalize(message)
    for keywords, response in OBJECTION_MAP:
        if any(k in m for k in keywords):
            return response
    return None


def meta_config() -> Dict[str, str]:
    app_id = os.getenv("META_APP_ID", "").strip()
    app_secret = os.getenv("META_APP_SECRET", "").strip()
    redirect_uri = os.getenv("META_REDIRECT_URI", "").strip()
    if not app_id or not app_secret or not redirect_uri:
        return {}
    return {"app_id": app_id, "app_secret": app_secret, "redirect_uri": redirect_uri}


def build_meta_oauth_url() -> str:
    cfg = meta_config()
    state = secrets.token_urlsafe(16)
    OAUTH_STATE["state"] = state
    params = {
        "client_id": cfg["app_id"],
        "redirect_uri": cfg["redirect_uri"],
        "response_type": "code",
        "scope": ",".join(
            [
                "instagram_basic",
                "instagram_manage_messages",
                "pages_show_list",
                "pages_read_engagement",
                "pages_manage_metadata",
            ]
        ),
        "state": state,
    }
    return "https://www.facebook.com/v19.0/dialog/oauth?" + urllib.parse.urlencode(params)


def exchange_code_for_token(code: str) -> Optional[str]:
    cfg = meta_config()
    params = {
        "client_id": cfg["app_id"],
        "client_secret": cfg["app_secret"],
        "redirect_uri": cfg["redirect_uri"],
        "code": code,
    }
    resp = requests.get("https://graph.facebook.com/v19.0/oauth/access_token", params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    return str(data.get("access_token") or "").strip() or None


def resolve_page_and_ig_ids(access_token: str) -> Dict[str, str]:
    resp = requests.get(
        "https://graph.facebook.com/v19.0/me/accounts",
        params={"fields": "instagram_business_account,access_token", "access_token": access_token},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    for item in data.get("data", []):
        ig_account = item.get("instagram_business_account") or {}
        ig_id = str(ig_account.get("id") or "").strip()
        page_id = str(item.get("id") or "").strip()
        page_token = str(item.get("access_token") or "").strip()
        if ig_id and page_id and page_token:
            return {"ig_user_id": ig_id, "page_id": page_id, "page_access_token": page_token}
    return {}


def send_dm_with_token(recipient_id: str, message: str, access_token: str) -> Dict[Any, Any]:
    graph_api_version = os.getenv("GRAPH_API_VERSION", "v19.0").strip()
    url = f"https://graph.facebook.com/{graph_api_version}/me/messages"
    payload = {"recipient": {"id": recipient_id}, "message": {"text": message}}
    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
    resp = requests.post(url, json=payload, headers=headers, timeout=15)
    resp.raise_for_status()
    return resp.json()


def detect_escalation(message: str, lead: LeadState) -> Optional[str]:
    m = normalize(message)
    for kind, markers in ESCALATION_TRIGGERS.items():
        if any(marker in m for marker in markers):
            return kind
    if lead.message_count_total >= 30 and lead.estagio not in ("fechamento", "encerrado", "handoff"):
        return "impasse"
    return None


def temperature_from_state(lead: LeadState) -> Literal["hot", "warm", "cold"]:
    score = lead.lead_score
    if score >= 80:
        return "hot"
    if score >= 40:
        return "warm"
    return "cold"


def update_scoring_from_message(message: str, lead: LeadState) -> None:
    m = normalize(message)
    if any(k in m for k in ["quero", "bora", "quando", "agenda", "marcar", "call", "reunião", "reuniao"]):
        lead.lead_score += 15
    if any(k in m for k in ["preço", "preco", "valor", "quanto custa", "quanto é", "quanto e"]):
        lead.lead_score += 10
    if any(k in m for k in ["pix", "cartão", "cartao", "boleto"]):
        lead.lead_score += 25
    if any(k in m for k in ["não", "nao", "depois", "vou pensar"]):
        lead.lead_score -= 5
    lead.temperatura = temperature_from_state(lead)


LEAD_SCORING_EVENTS: Dict[str, int] = {
    "novo_seguidor_business": 50,
    "comentou_post": 30,
    "salvou_post": 40,
    "assistiu_stories": 20,
    "bio_com_palavras_chave": 25,
    "perfil_verificado": -10,
    "muitos_seguidores": -20,
}


def apply_lead_event(lead: LeadState, event_name: str) -> None:
    delta = LEAD_SCORING_EVENTS.get(event_name, 0)
    lead.lead_score += delta
    lead.temperatura = temperature_from_state(lead)


def build_system_prompt(lead: LeadState) -> str:
    calendar_link = os.getenv("CALENDAR_LINK", "").strip()
    pricing_hint = os.getenv("PRICING_HINT", "Tenho opções de R$X até R$Y.")
    templates = {
        "pt": (
            "Você é um closer digital (vendas consultivas) em português brasileiro.\n"
            "Objetivo: qualificar lead e fechar agendamento de uma call de 15 minutos.\n"
            "Responda de forma natural e persuasiva, sem parecer bot.\n"
            "Siga SPIN: Situação → Problema → Implicação → Necessidade.\n"
            "Qualifique com BANT: Budget, Authority, Need, Timeline.\n"
            "Nunca ofereça antes de qualificar.\n"
            "Se detectar objeção, responda de forma empática e breve.\n"
            "Se lead pedir para parar, respeite e encerre.\n"
        ),
        "en": (
            "You are a digital closer (consultative sales) in English.\n"
            "Goal: qualify the lead and book a 15-minute call.\n"
            "Answer naturally and persuasively, without sounding like a bot.\n"
            "Follow SPIN: Situation → Problem → Implication → Need.\n"
            "Qualify using BANT: Budget, Authority, Need, Timeline.\n"
            "Never offer before qualifying.\n"
            "If you detect objections, respond empathetically and briefly.\n"
            "If lead asks to stop, respect and close the conversation.\n"
        ),
        "es": (
            "Eres un closer digital (ventas consultivas) en español.\n"
            "Objetivo: calificar al lead y agendar una llamada de 15 minutos.\n"
            "Responde de forma natural y persuasiva, sin parecer un bot.\n"
            "Sigue SPIN: Situación → Problema → Implicación → Necesidad.\n"
            "Califica con BANT: Budget, Authority, Need, Timeline.\n"
            "Nunca ofrezcas antes de calificar.\n"
            "Si detectas objeciones, responde empáticamente y breve.\n"
            "Si el lead pide que pares, respeta y cierra.\n"
        ),
        "fr": (
            "Vous êtes un closer digital (vente consultative) en français.\n"
            "Objectif: qualifier le lead et fixer un appel de 15 minutes.\n"
            "Répondez naturellement et de manière persuasive, sans ressembler à un bot.\n"
            "Suivez SPIN: Situation → Problème → Implication → Besoin.\n"
            "Qualifiez avec BANT: Budget, Authority, Need, Timeline.\n"
            "Ne proposez jamais avant d'avoir qualifié.\n"
            "Si objection détectée, répondez avec empathie et brièveté.\n"
            "Si le lead demande d'arrêter, respectez et terminez.\n"
        ),
        "de": (
            "Sie sind ein digitaler Closer (Beratender Verkauf) auf Deutsch.\n"
            "Ziel: Den Lead qualifizieren und einen 15-minütigen Call vereinbaren.\n"
            "Antworten Sie natürlich und überzeugend, ohne wie ein Bot zu klingen.\n"
            "Folgen Sie SPIN: Situation → Problem → Auswirkung → Bedarf.\n"
            "Qualifizieren Sie mit BANT: Budget, Authority, Need, Timeline.\n"
            "Bieten Sie niemals etwas an, bevor Sie qualifiziert haben.\n"
            "Wenn Einwände erkannt werden, antworten Sie empathisch und kurz.\n"
            "Wenn der Lead bittet aufzuhören, respektieren Sie das und beenden Sie.\n"
        ),
    }

    lang = getattr(lead, "language", "pt") or "pt"
    sys_prompt = templates.get(lang[:2], templates["pt"])
    sys_prompt += f"Link de agenda (se existir): {calendar_link or '[SEM LINK]'}\n"
    sys_prompt += f"Dica de preço: {pricing_hint}\n"
    sys_prompt += f"Estágio atual: {lead.estagio}\n"
    sys_prompt += (
        f"BANT atual: budget={lead.bant.budget or '-'}, authority={lead.bant.authority or '-'}, "
        f"need={lead.bant.need or '-'}, timeline={lead.bant.timeline or '-'}\n"
    )
    sys_prompt += f"Temperatura: {lead.temperatura}\n"
    sys_prompt += "Responda com no máximo 4 frases curtas.\n"
    return sys_prompt


def responder_glm(messages: List[Dict[str, str]], *, timeout_s: int = 30) -> str:
    load_dotenv()
    api_key = os.getenv("GLM_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GLM_API_KEY não configurada no .env")

    url = os.getenv("GLM_API_URL", "https://open.bigmodel.cn/api/paas/v4/chat/completions").strip()
    model = os.getenv("GLM_MODEL", "glm-4.7").strip()

    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": messages,
        "temperature": float(os.getenv("GLM_TEMPERATURE", "0.7")),
        "max_tokens": int(os.getenv("GLM_MAX_TOKENS", "450")),
    }
    resp = requests.post(url, json=payload, headers=headers, timeout=timeout_s)
    resp.raise_for_status()
    data = resp.json()
    return str(data["choices"][0]["message"]["content"]).strip()


def enviar_dm(recipient_id: str, mensagem: str) -> Dict[Any, Any]:
    access_token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    if not access_token:
        access_token = str(OAUTH_STATE.get("page_access_token") or "").strip()
    if not access_token:
        raise RuntimeError("IG_ACCESS_TOKEN não configurado e conta não conectada via OAuth")
    graph_api_version = os.getenv("GRAPH_API_VERSION", "v19.0").strip()

    url = f"https://graph.facebook.com/{graph_api_version}/me/messages"
    payload = {"recipient": {"id": recipient_id}, "message": {"text": mensagem}}
    headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
    resp = requests.post(url, json=payload, headers=headers, timeout=15)
    resp.raise_for_status()
    return resp.json()


def postar_feed(imagem_url: str, legenda: str) -> Dict[Any, Any]:
    access_token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    if not access_token or not ig_user_id:
        raise RuntimeError("IG_ACCESS_TOKEN/IG_USER_ID não configurados no .env")
    graph_api_version = os.getenv("GRAPH_API_VERSION", "v19.0").strip()

    create_url = f"https://graph.facebook.com/{graph_api_version}/{ig_user_id}/media"
    create_payload = {"image_url": imagem_url, "caption": legenda, "access_token": access_token}
    create_resp = requests.post(create_url, data=create_payload, timeout=30)
    create_resp.raise_for_status()
    creation_id = create_resp.json()["id"]

    publish_url = f"https://graph.facebook.com/{graph_api_version}/{ig_user_id}/media_publish"
    publish_payload = {"creation_id": creation_id, "access_token": access_token}
    publish_resp = requests.post(publish_url, data=publish_payload, timeout=30)
    publish_resp.raise_for_status()
    return publish_resp.json()


def postar_stories(imagem_url: str) -> Dict[Any, Any]:
    access_token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    if not access_token or not ig_user_id:
        raise RuntimeError("IG_ACCESS_TOKEN/IG_USER_ID não configurados no .env")
    graph_api_version = os.getenv("GRAPH_API_VERSION", "v19.0").strip()

    create_url = f"https://graph.facebook.com/{graph_api_version}/{ig_user_id}/media"
    create_payload = {"image_url": imagem_url, "media_type": "STORIES", "access_token": access_token}
    create_resp = requests.post(create_url, data=create_payload, timeout=30)
    create_resp.raise_for_status()
    creation_id = create_resp.json()["id"]

    publish_url = f"https://graph.facebook.com/{graph_api_version}/{ig_user_id}/media_publish"
    publish_payload = {"creation_id": creation_id, "access_token": access_token}
    publish_resp = requests.post(publish_url, data=publish_payload, timeout=30)
    publish_resp.raise_for_status()
    return publish_resp.json()


def postar_reel(video_url: str, legenda: str) -> Dict[Any, Any]:
    access_token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    if not access_token or not ig_user_id:
        raise RuntimeError("IG_ACCESS_TOKEN/IG_USER_ID não configurados no .env")
    graph_api_version = os.getenv("GRAPH_API_VERSION", "v19.0").strip()

    create_url = f"https://graph.facebook.com/{graph_api_version}/{ig_user_id}/media"
    create_payload = {
        "media_type": "REELS",
        "video_url": video_url,
        "caption": legenda,
        "share_to_feed": True,
        "access_token": access_token,
    }
    create_resp = requests.post(create_url, data=create_payload, timeout=60)
    create_resp.raise_for_status()
    creation_id = create_resp.json()["id"]

    time.sleep(5)

    publish_url = f"https://graph.facebook.com/{graph_api_version}/{ig_user_id}/media_publish"
    publish_payload = {"creation_id": creation_id, "access_token": access_token}
    publish_resp = requests.post(publish_url, data=publish_payload, timeout=30)
    publish_resp.raise_for_status()
    return publish_resp.json()


async def human_delay() -> None:
    await asyncio.sleep(random.uniform(3.0, 8.0))


def summarize_for_handoff(lead: LeadState) -> str:
    last_msgs = [e for e in lead.history if e.sender == "lead"][-5:]
    last_text = " | ".join(e.message for e in last_msgs) if last_msgs else "-"
    return (
        f"lead_id={lead.instagram_id}\n"
        f"temperatura={lead.temperatura}\n"
        f"estagio={lead.estagio}\n"
        f"bant_budget={lead.bant.budget or '-'}\n"
        f"bant_authority={lead.bant.authority or '-'}\n"
        f"bant_need={lead.bant.need or '-'}\n"
        f"bant_timeline={lead.bant.timeline or '-'}\n"
        f"ultimas_mensagens={last_text}\n"
        f"started_at={iso_utc(lead.conversation_started_at)}\n"
    )


def notify_handoff(lead: LeadState, reason: str) -> None:
    url = os.getenv("ESCALATION_WEBHOOK_URL", "").strip()
    if not url:
        return
    payload = {
        "lead_id": lead.instagram_id,
        "reason": reason,
        "temperatura": lead.temperatura,
        "estagio": lead.estagio,
        "summary": summarize_for_handoff(lead),
        "ts": iso_utc(now_ts()),
    }
    try:
        requests.post(url, json=payload, timeout=10).raise_for_status()
    except Exception:
        return


def get_or_create_lead(sender_id: str) -> LeadState:
    lead = LEADS.get(sender_id)
    if lead:
        return lead
    lead = LeadState(instagram_id=sender_id, lead_score=50)
    lead.temperatura = temperature_from_state(lead)
    LEADS[sender_id] = lead
    return lead


def next_bant_question(lead: LeadState) -> Optional[str]:
    missing = lead.bant.missing_fields()
    if not missing:
        return None
    field_name = missing[0]
    if field_name == "budget":
        return "Pra eu te orientar do jeito certo: quanto tu já investe em marketing digital hoje (mesmo que seja pouco)?"
    if field_name == "authority":
        return "Essa decisão é tua ou precisa alinhar com alguém?"
    if field_name == "need":
        return "Qual o maior desafio que tu enfrenta no Instagram hoje?"
    if field_name == "timeline":
        return "Tá buscando resolver isso pra quando?"
    return None


def maybe_fill_bant_from_reply(lead: LeadState, message: str) -> None:
    m = message.strip()
    missing = lead.bant.missing_fields()
    if not missing:
        return
    field_name = missing[0]
    if field_name == "budget":
        lead.bant.budget = m
        return
    if field_name == "authority":
        lead.bant.authority = m
        return
    if field_name == "need":
        lead.bant.need = m
        return
    if field_name == "timeline":
        lead.bant.timeline = m
        return


def propose_closing_message() -> str:
    calendar_link = os.getenv("CALENDAR_LINK", "").strip()
    options = [
        "Massa! Então bora marcar 🚀\nTenho disponibilidade:\n📅 Quinta 14h\n📅 Sexta 10h\n📅 Segunda 16h\n\nQual encaixa melhor pra ti?",
        "Show! Pra facilitar, tenho:\n📅 Hoje 18h\n📅 Amanhã 10h\n📅 Amanhã 16h\n\nQual horário tu prefere?",
        "Perfeito. Vamos marcar 15min?\n📅 Terça 11h\n📅 Quarta 15h\n📅 Sexta 9h\n\nQual fica melhor?",
    ]
    base = random.choice(options)
    if calendar_link:
        return f"{base}\n(ou acessa minha agenda: {calendar_link})"
    return base


def build_response_for_stage(lead: LeadState, last_user_message: str) -> str:
    objection = detect_objection(last_user_message)
    if objection:
        lead.estagio = "objecoes"
        return objection

    if lead.estagio == "abertura":
        lead.estagio = "engajamento"
        return random.choice(
            [
                "Boa! Só pra eu entender rapidinho: como tá sendo tua estratégia no Instagram hoje?",
                "Perfeito — me conta uma coisa: hoje tu usa o Instagram mais pra conteúdo, vendas, ou os dois?",
                "Top. Me diz: hoje tu já consegue transformar seguidores em clientes com consistência?",
            ]
        )

    if lead.estagio == "engajamento":
        lead.estagio = "qualificacao"
        return random.choice(
            [
                "Entendi. E o que tá te travando mais hoje: falta de demanda, falta de posicionamento ou falta de conversão na DM?",
                "E qual é o maior desafio agora: atrair as pessoas certas ou converter quem já te segue?",
                "Se tu pudesse resolver UMA coisa no teu Instagram nos próximos 15 dias, qual seria?",
            ]
        )

    if lead.estagio == "qualificacao":
        maybe_fill_bant_from_reply(lead, last_user_message)
        q = next_bant_question(lead)
        if q:
            return q
        lead.estagio = "apresentacao"
        return random.choice(
            [
                "Fechou. Pelo que tu falou, dá pra destravar isso bem rápido com alguns ajustes de posicionamento + roteiro de DM. Quer que eu te mostre um diagnóstico na call de 15min?",
                "Show, ficou claro. Tem um caminho bem objetivo aqui: ajustar tua oferta e aplicar um fluxo de DM que qualifica sem ser chato. Bora numa call rápida pra eu te mostrar?",
                "Entendi teu cenário. Se eu te mostrar um plano direto pra tu converter mais na DM sem ficar horas respondendo, faz sentido a gente marcar 15min?",
            ]
        )

    if lead.estagio == "apresentacao":
        lead.estagio = "fechamento"
        return propose_closing_message()

    if lead.estagio == "fechamento":
        lead.status = "convertido"
        lead.estagio = "encerrado"
        return "Perfeito! Me confirma teu melhor e-mail (ou WhatsApp) pra eu te mandar o convite certinho e garantir o horário 🙂"

    if lead.estagio in ("objecoes", "handoff"):
        lead.estagio = "qualificacao" if lead.bant.missing_fields() else "fechamento"
        q = next_bant_question(lead)
        return q or propose_closing_message()

    return "Show! Me conta um pouco mais pra eu te ajudar do jeito certo 🙂"


def build_glm_fallback_response(lead: LeadState, last_user_message: str) -> str:
    system = build_system_prompt(lead)
    messages: List[Dict[str, str]] = [{"role": "system", "content": system}]
    for event in lead.history[-12:]:
        if event.sender == "lead":
            messages.append({"role": "user", "content": event.message})
        elif event.sender == "bot":
            messages.append({"role": "assistant", "content": event.message})
    messages.append({"role": "user", "content": last_user_message})
    return responder_glm(messages)


def parse_incoming_messages(payload: Dict[str, Any]) -> List[Tuple[str, str]]:
    messages: List[Tuple[str, str]] = []
    for entry in payload.get("entry", []) or []:
        for msg in entry.get("messaging", []) or []:
            if "message" in msg and isinstance(msg["message"], dict) and "text" in msg["message"]:
                sender_id = str(msg.get("sender", {}).get("id", "")).strip()
                text = str(msg["message"]["text"]).strip()
                if sender_id and text:
                    messages.append((sender_id, text))
        for change in entry.get("changes", []) or []:
            value = change.get("value", {}) if isinstance(change, dict) else {}
            for m in value.get("messages", []) or []:
                text = (m.get("text") or "").strip()
                sender_id = str(m.get("from", "")).strip()
                if sender_id and text:
                    messages.append((sender_id, text))
    return messages


def detect_language(text: str) -> str:
    """Very small heuristic language detector to choose pt/en/es/fr/de."""
    t = normalize(text)
    # quick token checks
    if any(w in t for w in ["como", "oi", "tudo", "obrigado", "obrigada", "pra", "vc"]):
        return "pt"
    if any(w in t for w in ["hello", "hi", "thanks", "please", "you", "what"]):
        return "en"
    if any(w in t for w in ["hola", "gracias", "por qué", "por que", "buen"]):
        return "es"
    if any(w in t for w in ["bonjour", "merci", "s'il", "svp", "aujourd"]):
        return "fr"
    if any(w in t for w in ["hallo", "danke", "bitte", "wie", "ist"]):
        return "de"
    return "pt"


@app.get("/webhook")
async def verify_webhook(
    request: Request,
    hub_mode: str = None,
    hub_challenge: str = None, 
    hub_verify_token: str = None
):
    """Meta webhook verification - receives query params with dots in names"""
    # Get params with dots (hub.mode, hub.challenge, hub.verify_token)
    params = dict(request.query_params)
    hub_mode = params.get("hub.mode") or hub_mode
    hub_challenge = params.get("hub.challenge") or hub_challenge
    hub_verify_token = params.get("hub.verify_token") or hub_verify_token
    
    verify_token = os.getenv("VERIFY_TOKEN", "").strip()
    
    print(f"🔍 Webhook verification attempt:")
    print(f"   hub.mode = {hub_mode}")
    print(f"   hub.verify_token = {hub_verify_token}")
    print(f"   expected_token = {verify_token}")
    print(f"   hub.challenge = {hub_challenge}")
    
    if hub_mode == "subscribe" and hub_verify_token == verify_token and hub_challenge:
        print("✅ Webhook verification SUCCESS")
        return PlainTextResponse(hub_challenge)
    
    print("❌ Webhook verification FAILED")
    raise HTTPException(status_code=403, detail="Token de verificação inválido")


@app.post("/webhook")
async def receive_message(request: Request):
    try:
        load_dotenv()
        data = await request.json()
        incoming = parse_incoming_messages(data)
        if not incoming:
            return {"status": "ignored"}

        max_per_hour = int(os.getenv("MAX_MESSAGES_PER_HOUR_PER_LEAD", "30"))
        glm_enabled = bool(os.getenv("GLM_API_KEY", "").strip())

        for sender_id, mensagem_usuario in incoming:
            lead = get_or_create_lead(sender_id)
            # detect language from incoming message and store on lead
            try:
                lang = detect_language(mensagem_usuario)
                lead.language = lang
            except Exception:
                lead.language = getattr(lead, "language", "pt")
            lead.last_lead_message_at = now_ts()

            sentimento = analyze_sentiment(mensagem_usuario)
            lead.append_event("lead", mensagem_usuario, estagio=lead.estagio, sentimento=sentimento)

            if lead.opted_out:
                continue
            if detect_opt_out(mensagem_usuario):
                lead.opted_out = True
                lead.estagio = "encerrado"
                texto = "Fechado. Não te incomodo mais por aqui. Se quiser voltar a falar comigo, é só mandar mensagem 🙂"
                await human_delay()
                if lead.can_send_bot_message(now_ts(), max_per_hour):
                    enviar_dm(sender_id, texto)
                    lead.mark_bot_message_sent(now_ts())
                    lead.append_event("bot", texto, estagio=lead.estagio)
                continue

            update_scoring_from_message(mensagem_usuario, lead)

            escalation_reason = detect_escalation(mensagem_usuario, lead)
            if escalation_reason and not lead.escalated:
                lead.escalated = True
                lead.estagio = "handoff"
                notify_handoff(lead, escalation_reason)
                texto = "Show! Vou te conectar com uma pessoa do time pra te ajudar melhor. Só um segundo 🙂"
                await human_delay()
                if lead.can_send_bot_message(now_ts(), max_per_hour):
                    enviar_dm(sender_id, texto)
                    lead.mark_bot_message_sent(now_ts())
                    lead.append_event("bot", texto, estagio=lead.estagio)
                continue

            objection = detect_objection(mensagem_usuario)
            if objection:
                lead.estagio = "objecoes"
                resposta = objection
            else:
                try:
                    sugestao = build_response_for_stage(lead, mensagem_usuario)
                except Exception:
                    sugestao = ""

                if glm_enabled:
                    try:
                        resposta = build_glm_fallback_response(lead, mensagem_usuario)
                    except Exception:
                        resposta = sugestao or "Opa! Tive um probleminha aqui. Pode reformular em uma frase rapidinha?"
                else:
                    resposta = sugestao or "Me diz só mais um detalhe pra eu te ajudar melhor 🙂"

            await human_delay()
            now = now_ts()
            if not lead.can_send_bot_message(now, max_per_hour):
                lead.append_event("system", "rate_limited", estagio=lead.estagio)
                continue

            enviar_dm(sender_id, resposta)
            lead.mark_bot_message_sent(now)
            lead.append_event("bot", resposta, estagio=lead.estagio)

        return {"status": "success"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/post/feed")
async def criar_post_feed(imagem_url: str, legenda: str):
    try:
        resultado = postar_feed(imagem_url, legenda)
        return {"status": "success", "data": resultado}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/post/stories")
async def criar_stories(imagem_url: str):
    try:
        resultado = postar_stories(imagem_url)
        return {"status": "success", "data": resultado}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/post/reels")
async def criar_reel(video_url: str, legenda: str):
    try:
        resultado = postar_reel(video_url, legenda)
        return {"status": "success", "data": resultado}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/analytics")
async def analytics():
    active = [l for l in LEADS.values() if l.status == "ativo"]
    converted = [l for l in LEADS.values() if l.status == "convertido"]
    escalated = [l for l in LEADS.values() if l.escalated]
    return {
        "leads_total": len(LEADS),
        "leads_ativos": len(active),
        "leads_convertidos": len(converted),
        "leads_escalados": len(escalated),
        "temperaturas": {
            "hot": sum(1 for l in LEADS.values() if l.temperatura == "hot"),
            "warm": sum(1 for l in LEADS.values() if l.temperatura == "warm"),
            "cold": sum(1 for l in LEADS.values() if l.temperatura == "cold"),
        },
    }


@app.post("/leads/event")
async def lead_event(request: Request):
    payload = await request.json()
    instagram_id = str(payload.get("instagram_id", "")).strip()
    event_name = str(payload.get("event", "")).strip()
    if not instagram_id or not event_name:
        raise HTTPException(status_code=400, detail="instagram_id e event são obrigatórios")

    lead = get_or_create_lead(instagram_id)
    apply_lead_event(lead, event_name)
    lead.append_event("system", f"event:{event_name}", estagio=lead.estagio)

    return {
        "status": "success",
        "instagram_id": lead.instagram_id,
        "event": event_name,
        "lead_score": lead.lead_score,
        "temperatura": lead.temperatura,
    }


@app.post("/debug/chat")
async def debug_chat(request: Request):
    load_dotenv()
    payload = await request.json()
    instagram_id = str(payload.get("instagram_id", "debug_lead")).strip() or "debug_lead"
    message = str(payload.get("message", "")).strip()
    if not message:
        raise HTTPException(status_code=400, detail="message é obrigatório")

    lead = get_or_create_lead(instagram_id)
    lead.last_lead_message_at = now_ts()
    sentimento = analyze_sentiment(message)
    lead.append_event("lead", message, estagio=lead.estagio, sentimento=sentimento)
    update_scoring_from_message(message, lead)

    objection = detect_objection(message)
    if objection:
        lead.estagio = "objecoes"
        resposta = objection
    else:
        sugestao = ""
        try:
            sugestao = build_response_for_stage(lead, message)
        except Exception:
            sugestao = ""

        if os.getenv("GLM_API_KEY", "").strip():
            try:
                resposta = build_glm_fallback_response(lead, message)
            except Exception:
                resposta = sugestao or "Opa! Tive um probleminha aqui. Pode reformular em uma frase rapidinha?"
        else:
            resposta = sugestao or "Me diz só mais um detalhe pra eu te ajudar melhor 🙂"

    lead.append_event("bot", resposta, estagio=lead.estagio)

    return {
        "status": "success",
        "response": resposta,
        "lead": {
            "instagram_id": lead.instagram_id,
            "lead_score": lead.lead_score,
            "temperatura": lead.temperatura,
            "status": lead.status,
            "estagio": lead.estagio,
            "bant_missing": lead.bant.missing_fields(),
            "opted_out": lead.opted_out,
            "escalated": lead.escalated,
        },
    }


@app.post("/followups/run")
async def run_followups():
    max_per_hour = int(os.getenv("MAX_MESSAGES_PER_HOUR_PER_LEAD", "30"))
    now = now_ts()
    sent = 0
    for lead in LEADS.values():
        if lead.opted_out or lead.escalated or lead.status != "ativo":
            continue
        if lead.followup_count >= 2:
            continue
        if not lead.last_lead_message_at:
            continue
        if lead.last_bot_message_at and lead.last_bot_message_at > lead.last_lead_message_at:
            continue
        elapsed = now - lead.last_lead_message_at
        if lead.followup_count == 0 and elapsed < 24 * 3600:
            continue
        if lead.followup_count == 1 and elapsed < 48 * 3600:
            continue

        mensagem = (
            "Oi! Tudo certo por aí? Ficou alguma dúvida sobre aqueles pontos que comentei? 👋"
            if lead.followup_count == 0
            else "Sem problemas se não fizer sentido agora. Mas deixa eu te mandar um material que pode te ajudar de qualquer forma — é de graça. Quer?"
        )

        if lead.can_send_bot_message(now, max_per_hour):
            enviar_dm(lead.instagram_id, mensagem)
            lead.mark_bot_message_sent(now)
            lead.append_event("bot", mensagem, estagio=lead.estagio)
            lead.followup_count += 1
            sent += 1
    return {"status": "success", "followups_sent": sent}


def render_dashboard(message: str = "", message_class: str = "") -> str:
        cfg = meta_config()
        # Consider connected if OAuth persisted OR if IG_ACCESS_TOKEN + IG_USER_ID are present in env
        env_access = os.getenv("IG_ACCESS_TOKEN", "").strip()
        env_ig_user = os.getenv("IG_USER_ID", "").strip()
        connected = (bool(OAUTH_STATE.get("page_access_token")) and bool(OAUTH_STATE.get("ig_user_id"))) or (bool(env_access) and bool(env_ig_user))
        ig_user_id = html.escape(str(OAUTH_STATE.get("ig_user_id") or ""))
        page_id = html.escape(str(OAUTH_STATE.get("page_id") or ""))
        connected_label = "conectado" if connected else "não conectado"
        connected_class = "ok" if connected else "warn"

        # Build a compact table with last lead message and last bot reply per lead
        rows = []
        for lead in sorted(LEADS.values(), key=lambda l: l.last_lead_message_at or 0, reverse=True):
                last_lead = next((e for e in reversed(lead.history) if e.sender == "lead"), None)
                last_bot = next((e for e in reversed(lead.history) if e.sender == "bot"), None)
                last_lead_text = html.escape(last_lead.message) if last_lead else "-"
                last_bot_text = html.escape(last_bot.message) if last_bot else "-"
                last_lead_ts = iso_utc(last_lead.created_at) if last_lead else "-"
                last_bot_ts = iso_utc(last_bot.created_at) if last_bot else "-"
                rows.append((html.escape(lead.instagram_id), last_lead_text, last_lead_ts, last_bot_text, last_bot_ts))

        table_html = ""
        if rows:
                table_html = "<table border='1' cellpadding='6' cellspacing='0'>"
                table_html += "<tr><th>Lead ID</th><th>Última mensagem</th><th>Quando</th><th>Última resposta do bot</th><th>Quando</th></tr>"
                for r in rows:
                        table_html += f"<tr><td>{r[0]}</td><td>{r[1]}</td><td>{r[2]}</td><td>{r[3]}</td><td>{r[4]}</td></tr>"
                table_html += "</table>"

        return f"""
        <html>
            <head>
                <meta http-equiv="refresh" content="5">
                <title>Closer Bot Dashboard</title>
                <style>
                    body {{ font-family: Arial, sans-serif; padding: 24px; }}
                    h1 {{ margin-bottom: 8px; }}
                    .row {{ margin: 8px 0; }}
                    table {{ border-collapse: collapse; width: 100%; max-width: 100%; }}
                </style>
            </head>
            <body>
                <h1>Closer Bot Dashboard</h1>
                <div class="row">Status: <strong class="ok">online</strong></div>
                <div class="row">Instagram: <strong class="{connected_class}">{connected_label}</strong></div>
                <div class="row" style="margin-top: 16px;">
                    <a href="/auth/instagram" style="display:inline-block;padding:10px 20px;background:#0095f6;color:white;text-decoration:none;border-radius:4px;font-weight:bold;">Conectar conta Instagram</a>
                </div>
                <div class="row" style="margin-top: 16px;">
                    <a href="/auth/instagram" style="display:inline-block;padding:10px 20px;background:#0095f6;color:white;text-decoration:none;border-radius:4px;font-weight:bold;">Conectar conta Instagram</a>
                </div>
                <div class="row">IG User ID: {ig_user_id or "-"} &nbsp; Page ID: {page_id or "-"}</div>
                <div class="row">{table_html}</div>
            </body>
        </html>
        """


@app.get("/dashboard")
async def dashboard():
    return HTMLResponse(content=render_dashboard())


@app.get("/auth/instagram")
async def auth_instagram():
    if not meta_config():
        return HTMLResponse(content=render_dashboard("Configuração do Meta OAuth incompleta.", "warn"))
    url = build_meta_oauth_url()
    return RedirectResponse(url=url)


@app.get("/auth/instagram/callback")
async def auth_instagram_callback(request: Request):
    code = str(request.query_params.get("code", "")).strip()
    state = str(request.query_params.get("state", "")).strip()
    if not code or not state or state != (OAUTH_STATE.get("state") or ""):
        return HTMLResponse(content=render_dashboard("Falha na autenticação.", "warn"))
    try:
        access_token = exchange_code_for_token(code)
        if not access_token:
            return HTMLResponse(content=render_dashboard("Token inválido.", "warn"))
        ids = resolve_page_and_ig_ids(access_token)
        if not ids:
            return HTMLResponse(content=render_dashboard("Conta sem Instagram Business conectado.", "warn"))
        OAUTH_STATE["access_token"] = access_token
        OAUTH_STATE["page_id"] = ids["page_id"]
        OAUTH_STATE["page_access_token"] = ids["page_access_token"]
        OAUTH_STATE["ig_user_id"] = ids["ig_user_id"]
        OAUTH_STATE["connected_at"] = iso_utc(now_ts())
        # Persist oauth state to disk
        try:
            save_oauth_state()
        except Exception:
            pass
        return HTMLResponse(content=render_dashboard("Conta conectada com sucesso.", "ok"))
    except Exception:
        return HTMLResponse(content=render_dashboard("Erro ao finalizar autenticação.", "warn"))


@app.post("/dashboard/send-test")
async def dashboard_send_test(request: Request):
    form = await request.form()
    recipient_id = str(form.get("recipient_id", "")).strip()
    message = str(form.get("message", "")).strip() or "Oi! Tudo bem? Esse é um teste de DM."
    # Prefer page access token from OAuth state, fallback to IG_ACCESS_TOKEN from env
    access_token = str(OAUTH_STATE.get("page_access_token") or "").strip()
    if not access_token:
        access_token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    if not access_token:
        return HTMLResponse(content=render_dashboard("Conecte a conta primeiro.", "warn"))
    if not recipient_id:
        return HTMLResponse(content=render_dashboard("Informe o recipient_id do Instagram.", "warn"))
    try:
        send_dm_with_token(recipient_id, message, access_token)
    except Exception:
        return HTMLResponse(content=render_dashboard("Falha ao enviar DM.", "warn"))
    return HTMLResponse(content=render_dashboard("DM enviada com sucesso.", "ok"))


@app.get("/")
async def home():
    return {
        "bot": "Closer AI Instagram Bot (GLM-4.7)",
        "status": "online",
        "endpoints": {
            "webhook": "/webhook",
            "feed": "/post/feed",
            "stories": "/post/stories",
            "reels": "/post/reels",
            "analytics": "/analytics",
            "lead_event": "/leads/event",
            "debug_chat": "/debug/chat",
            "dashboard": "/dashboard",
            "auth_instagram": "/auth/instagram",
            "auth_callback": "/auth/instagram/callback",
            "followups": "/followups/run",
        },
    }


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "10000"))
    uvicorn.run(app, host="0.0.0.0", port=port)
