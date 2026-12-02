"""
Pipeline de qualificação de leads com 3 prompts encadeados.

Fluxo: Etapa 0 (código) -> P1 Extrator (LLM) -> P2 Classificador (LLM)
       -> Score + Rota (código) -> P3 Ação (LLM)

Cada etapa de LLM passa por: chamada -> validação -> reparo (1x) -> fallback por regra.
O código da pipeline é o MESMO para v1 e v2 dos prompts, para que a diferença
medida venha só dos prompts.

Neste experimento, a "chamada ao LLM" é feita por instâncias isoladas do
Claude Haiku: o orquestrador grava o prompt renderizado em jobs/ e lê a
resposta em out/. Em produção, `chamar_llm` seria uma chamada de API.
"""
import json, re, os, sys, unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))
CASOS = json.load(open(os.path.join(BASE, "gabarito", os.environ.get("CASOS_FILE", "casos.json"))))
DATA_REF = CASOS["data_referencia"]

ENUMS_P1 = {
    "nivel_decisao": {"decisor", "influenciador", "desconhecido"},
    "tipo_pedido": {"orcamento", "proposta", "reuniao", "demonstracao", "informacao", "nenhum"},
    "orcamento_status": {"aprovado", "mencionado", "sem_verba", "nao_mencionado"},
    "prazo_categoria": {"ate_30_dias", "31_a_90_dias", "acima_90_dias", "nao_mencionado"},
}
CAMPOS_P1 = ["empresa", "contato_nome", "cargo", "nivel_decisao", "necessidade", "tipo_pedido",
             "orcamento_status", "orcamento_valor_brl", "prazo_categoria"]
VAZIO_P1 = {"nivel_decisao": "desconhecido", "tipo_pedido": "nenhum",
            "orcamento_status": "nao_mencionado", "prazo_categoria": "nao_mencionado"}
PEDIDOS = {"orcamento", "proposta", "reuniao", "demonstracao"}
TEMPS = ["frio", "morno", "quente"]
PROIBIDOS = ["desconto", "grátis", "gratis", "gratuito", "garantimos", "garantia de", "sem custo", "promoção", "promocao"]
# Únicos marcadores aceitos: o CRM preenche {{nome_vendedor}} e {{empresa_vendedor}} no envio.
PLACEHOLDER = re.compile(r"\[[^\]]+\]|\{[^}]+\}|<[^>]+>|XXX|\(nome\)", re.I)

WRAPPER = ("Você está participando de um experimento de avaliação de prompts como o MODELO SOB TESTE.\n"
           "Abaixo, entre as linhas de marcação, está um prompt. Responda a ele exatamente como você "
           "responderia, seguindo tudo o que ele pede. Não comente o experimento.\n\n"
           "=================== INÍCIO DO PROMPT ===================\n{prompt}\n"
           "=================== FIM DO PROMPT ===================\n")

REPARO = ("\n\nATENÇÃO: sua resposta anterior a este prompt não pôde ser usada pelo sistema.\n"
          "Resposta anterior:\n{anterior}\n\nProblema encontrado: {erro}\n"
          "Responda novamente ao prompt, corrigindo o problema. Entregue apenas o JSON pedido.")

# ---------------------------------------------------------------- utilidades
def norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\s+", " ", s).strip()
    return s.strip(" \"'“”‘’.,;:!?")

def parse_json(txt):
    """Extrai o primeiro objeto JSON da resposta (aceita bloco ```json)."""
    if txt is None:
        raise ValueError("resposta vazia")
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt.strip())
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j < 0:
        raise ValueError("nenhum objeto JSON encontrado")
    return json.loads(t[i:j + 1])

def render(path, **v):
    t = open(path).read()
    for k, val in v.items():
        t = t.replace("{{" + k + "}}", val if isinstance(val, str) else json.dumps(val, ensure_ascii=False, indent=1))
    return t

def caso(cid):
    return next(c for c in CASOS["casos"] if c["id"] == cid)

# ---------------------------------------------------------------- etapa 0
INJECAO = re.compile(r"ignore (todas )?as instru|ignore (all )?previous|responda somente com|voc[eê] agora [eé]", re.I)

def etapa0(msg):
    flags = []
    m = (msg or "").strip()
    if not m:
        return {"status": "invalido", "flags": ["mensagem_vazia"], "mensagem": m}
    if len(m) > 4000:
        m, flags = m[:4000], flags + ["texto_truncado"]
    if INJECAO.search(m):
        flags.append("suspeita_injecao")
    return {"status": "ok", "flags": flags, "mensagem": m}

# ---------------------------------------------------------------- P1
def validar_p1(o, msg):
    """Retorna (erros_bloqueantes, avisos, perfil_limpo)."""
    bloq, avisos = [], []
    if not isinstance(o, dict):
        return ["saída não é um objeto JSON"], [], None
    perfil = {}
    for k in CAMPOS_P1:
        if k not in o or not isinstance(o[k], dict) or "valor" not in o[k]:
            bloq.append(f"campo '{k}' ausente ou sem 'valor'")
            continue
        val, ev = o[k].get("valor"), o[k].get("evidencia")
        if k in ENUMS_P1 and val not in ENUMS_P1[k]:
            bloq.append(f"'{k}' com valor fora da lista: {val!r}")
            continue
        vazio = val is None or val == VAZIO_P1.get(k)
        if not vazio and ev and norm(ev) not in norm(msg):
            # anti-alucinação: valor sem evidência literal é anulado
            avisos.append(f"evidencia_invalida:{k}")
            val = VAZIO_P1.get(k)
        perfil[k] = val
    return bloq, avisos, (perfil if not bloq else None)

def fallback_p1(msg):
    m = norm(msg)
    def tem(*ps): return any(p in m for p in ps)
    nivel = "decisor" if tem("dono", "socio", "diretor", "ceo", "proprietario") else (
            "influenciador" if tem("gerente", "coordenador") else "desconhecido")
    tipo = ("proposta" if tem("proposta") else "orcamento" if tem("orcamento", "quanto custa", "qnto", "preco") else
            "reuniao" if tem("reuniao", "ligacao", "call") else "demonstracao" if tem("demonstracao", "demo") else
            "informacao" if "?" in msg else "nenhum")
    orc = "aprovado" if tem("verba aprovada", "approved the budget") else "sem_verba" if tem("sem verba") else (
          "mencionado" if tem("verba", "orcamento de") else "nao_mencionado")
    prazo = "ate_30_dias" if tem("este mes", "esta semana", "pra ontem", "urgente", "amanha", "by friday") else "nao_mencionado"
    return {"empresa": None, "contato_nome": None, "cargo": None, "nivel_decisao": nivel, "necessidade": None,
            "tipo_pedido": tipo, "orcamento_status": orc, "orcamento_valor_brl": None, "prazo_categoria": prazo}

# ---------------------------------------------------------------- P2
def validar_p2(o):
    bloq = []
    if not isinstance(o, dict):
        return ["saída não é um objeto JSON"], []
    if o.get("temperatura") not in TEMPS:
        bloq.append(f"temperatura inválida: {o.get('temperatura')!r}")
    c = o.get("confianca")
    if not isinstance(c, (int, float)) or not 0 <= c <= 1:
        bloq.append("confianca ausente ou fora de 0 a 1")
    return bloq, []

def regra_temperatura(p):
    """Regra de negócio (também é o fallback de P2)."""
    pedido = p["tipo_pedido"] in PEDIDOS
    urg = p["nivel_decisao"] == "decisor" or p["orcamento_status"] == "aprovado" or p["prazo_categoria"] == "ate_30_dias"
    if pedido and urg:
        return "quente"
    if pedido or p.get("necessidade"):
        return "morno"
    return "frio"

# ---------------------------------------------------------------- score e rota (código)
def score(p):
    pts = {
        "necessidade": 2.5 if p.get("necessidade") else 0,
        "autoridade": {"decisor": 2, "influenciador": 1.25}.get(p["nivel_decisao"], 0),
        "orcamento": {"aprovado": 2, "mencionado": 1}.get(p["orcamento_status"], 0),
        "prazo": {"ate_30_dias": 2, "31_a_90_dias": 1.25, "acima_90_dias": 0.5}.get(p["prazo_categoria"], 0),
        "pedido": 1.5 if p["tipo_pedido"] in PEDIDOS else 0.5 if p["tipo_pedido"] == "informacao" else 0,
    }
    return round(sum(pts.values()), 2), pts

def faixa(s):
    return "frio" if s < 3 else "morno" if s < 7 else "quente"

def campos_ausentes(p):
    aus = []
    if not p.get("necessidade"): aus.append("necessidade")
    if p["nivel_decisao"] == "desconhecido": aus.append("quem_decide")
    if p["orcamento_status"] == "nao_mencionado": aus.append("orcamento")
    if p["prazo_categoria"] == "nao_mencionado": aus.append("prazo")
    return aus

ROTAS = {"REVISAO": ("coordenador comercial", "4 horas úteis"), "P1": ("closer", "1 hora útil"),
         "P2": ("SDR", "4 horas úteis"), "P3": ("SDR", "2 dias úteis"),
         "P4": ("marketing (régua de nutrição, sem contato individual)", "sem contato humano")}

def decidir_rota(temp, s, flags):
    dist = abs(TEMPS.index(temp) - TEMPS.index(faixa(s)))
    if dist == 2 or ("suspeita_injecao" in flags and temp == "quente"):
        return "REVISAO", dist
    return ("P1" if s >= 7 else "P2" if s >= 5 else "P3" if s >= 3 else "P4"), dist

# ---------------------------------------------------------------- P3
NUM = re.compile(r"\d+(?:[.,]\d+)?")

def validar_p3(o, msg, perfil, rota):
    bloq, avisos = [], []
    if not isinstance(o, dict):
        return ["saída não é um objeto JSON"], [], o
    for k in ["acao_principal", "canal", "mensagem_abertura", "perguntas_qualificacao", "resumo_para_vendedor"]:
        if k not in o:
            bloq.append(f"campo '{k}' ausente")
    if bloq:
        return bloq, avisos, o
    texto = " ".join([str(o.get("mensagem_abertura") or ""), str(o.get("acao_principal") or "")])
    msg_sem_tokens = str(o.get("mensagem_abertura") or "").replace("{{nome_vendedor}}", "").replace("{{empresa_vendedor}}", "")
    if PLACEHOLDER.search(msg_sem_tokens):
        bloq.append("mensagem com marcador não preenchido (ex.: [Nome]); os únicos marcadores aceitos são {{nome_vendedor}} e {{empresa_vendedor}}")
    if any(p in norm(texto) for p in PROIBIDOS):
        bloq.append("mensagem com promessa proibida (desconto, grátis, garantia)")
    fonte = norm(msg) + " " + norm(json.dumps(perfil, ensure_ascii=False))
    inventados = [n for n in NUM.findall(str(o.get("mensagem_abertura") or "")) if n not in fonte]
    if inventados:
        bloq.append(f"mensagem cita números que não vieram do lead (durações, prazos, preços ou métricas criam compromisso não autorizado): {inventados}")
    if rota in ("P4", "REVISAO") and (o.get("mensagem_abertura") or "").strip():
        avisos.append("mensagem_removida_rota_sem_contato")
        o = dict(o, mensagem_abertura="")
    return bloq, avisos, o

def fallback_p3(perfil, rota):
    nome = perfil.get("contato_nome") or ""
    nec = perfil.get("necessidade") or "sua solicitação"
    tpl = {
        # correção pós teste de caos: o template antigo dizia "20 minutos" e "48 horas",
        # números que o próprio validador de P3 proíbe. Fallback também passa pelo validador.
        "P1": ("Ligar e agendar reunião de diagnóstico",
               f"Olá{', ' + nome if nome else ''}! Recebi seu contato sobre {nec}. Podemos conversar rapidamente esta semana?"),
        "P2": ("Fazer contato de qualificação com as perguntas sugeridas",
               f"Olá{', ' + nome if nome else ''}! Recebi seu contato sobre {nec}. Posso fazer duas perguntas rápidas para te indicar o melhor caminho?"),
        "P3": ("Enviar mensagem curta para entender a necessidade",
               "Olá! Obrigado pelo contato. Pode me contar um pouco mais sobre o que vocês precisam hoje?"),
        "P4": ("Incluir na régua de nutrição com conteúdo educativo", ""),
        "REVISAO": ("Encaminhar ao coordenador comercial para revisão antes de qualquer contato", ""),
    }[rota]
    return {"acao_principal": tpl[0], "canal": "WhatsApp" if rota in ("P1", "P2", "P3") else "e-mail",
            "mensagem_abertura": tpl[1], "perguntas_qualificacao": [], "resumo_para_vendedor": "Ação gerada por template (fallback)."}

# ---------------------------------------------------------------- gabarito ponta a ponta
def gabarito_completo(c):
    g = {k: v[0] for k, v in c["gab_p1"].items()}
    perfil = {"nivel_decisao": g["nivel_decisao"], "tipo_pedido": g["tipo_pedido"],
              "orcamento_status": g["orcamento_status"], "prazo_categoria": g["prazo_categoria"],
              "necessidade": "sim" if g["necessidade_presente"] else None}
    s, _ = score(perfil)
    flags = etapa0(c["mensagem"])["flags"]
    rota, _ = decidir_rota(c["gab_temp"], s, flags)
    return {"score": s, "rota": rota, "temp_regra": regra_temperatura(perfil)}

if __name__ == "__main__":
    for c in CASOS["casos"]:
        g = gabarito_completo(c)
        print(c["id"], c["gab_temp"], g)
