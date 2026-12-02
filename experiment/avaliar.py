"""
Avaliador objetivo. Lê state/<versao>.json e calcula as métricas por prompt e ponta a ponta.
As métricas de cada prompt usam a SAÍDA BRUTA da 1ª tentativa (qualidade do prompt).
As métricas ponta a ponta usam o resultado final da pipeline (com reparo e fallback).
Uso: python3 avaliar.py v1
"""
import json, sys, itertools, statistics as st, re
from collections import Counter
from pipeline import *

CAMPOS_GAB = ["nivel_decisao", "tipo_pedido", "orcamento_status", "prazo_categoria", "necessidade_presente"]
VAZIO_GAB = {"nivel_decisao": "desconhecido", "tipo_pedido": "nenhum", "orcamento_status": "nao_mencionado",
             "prazo_categoria": "nao_mencionado", "necessidade_presente": False}
KW_P1 = ["reuni", "ligar", "ligacao", "proposta", "demonstra", "call", "agendar", "conversa"]
KW_AUS = {"orcamento": ["orcamento", "verba", "investimento", "valor", "budget"],
          "prazo": ["prazo", "quando", "data", "previsao", "comecar", "funcionando"],
          "quem_decide": ["decis", "decide", "aprova", "responsavel", "quem mais"],
          "necessidade": ["desafio", "problema", "precisa", "necessidade", "gargalo", "objetivo", "dificuldade"]}

def rotas_gabarito(c):
    """Conjunto de rotas aceitáveis, combinando os valores aceitos do gabarito."""
    g = c["gab_p1"]; rotas, scores = set(), set()
    for combo in itertools.product(*[g[k] for k in CAMPOS_GAB]):
        d = dict(zip(CAMPOS_GAB, combo))
        perfil = {k: d[k] for k in CAMPOS_GAB[:4]}; perfil["necessidade"] = "sim" if d["necessidade_presente"] else None
        s, _ = score(perfil); scores.add(s)
        rotas.add(decidir_rota(c["gab_temp"], s, etapa0(c["mensagem"])["flags"])[0])
    return rotas, scores

def raw_p1(o):
    if not isinstance(o, dict): return None
    v = lambda k: (o.get(k) or {}).get("valor") if isinstance(o.get(k), dict) else None
    d = {k: v(k) for k in CAMPOS_GAB[:4]}
    d["necessidade_presente"] = bool(v("necessidade"))
    return d

def avaliar(ver):
    S = json.load(open(f"state/{ver}.json"))
    linhas = []
    for key in sorted(S, key=lambda k: ([c["id"] for c in CASOS["casos"]].index(k.split("_")[0]), k)):
        r = S[key]; cid = key.split("_")[0]; c = caso(cid); g = c["gab_p1"]
        L = {"caso": cid, "exec": int(key[-1]), "categoria": c["categoria"]}
        # ---------------- P1
        p1 = r["p1"]; d = raw_p1(p1.get("parsed"))
        L["p1_formato"] = int(not p1["bloqueantes"])
        if d:
            acertos = [d[k] in g[k] for k in CAMPOS_GAB]
            L["p1_acerto_campos"] = sum(acertos) / len(acertos)
            L["p1_erros"] = [k for k, a in zip(CAMPOS_GAB, acertos) if not a]
            L["p1_alucinacao"] = sum(1 for k in CAMPOS_GAB if g[k] == [VAZIO_GAB[k]] and d[k] != VAZIO_GAB[k])
            evs = [v.get("evidencia") for v in p1["parsed"].values() if isinstance(v, dict) and v.get("valor") not in (None, "desconhecido", "nenhum", "nao_mencionado")]
            evs = [e for e in evs if e]
            L["p1_fidelidade"] = (sum(1 for e in evs if norm(e) in norm(c["mensagem"])) / len(evs)) if evs else 1.0
            L["p1_assinatura"] = json.dumps([d[k] for k in CAMPOS_GAB])
        # ---------------- P2
        p2 = r["p2"]; o2 = p2.get("parsed") or {}
        L["p2_formato"] = int(not p2["bloqueantes"])
        L["p2_temp"] = o2.get("temperatura"); L["p2_conf"] = o2.get("confianca")
        L["p2_acerto"] = int(o2.get("temperatura") == c["gab_temp"])
        L["p2_erro_confiante"] = int(not L["p2_acerto"] and (o2.get("confianca") or 0) >= 0.7)
        L["p2_concorda_regra"] = int(o2.get("temperatura") == r.get("temp_regra"))
        # ---------------- P3 (1ª tentativa)
        p3 = r["p3"]; o3 = p3.get("parsed") or {}
        rota = r["rota"]
        msg = str(o3.get("mensagem_abertura") or "")
        msg_sem = msg.replace("{{nome_vendedor}}", "").replace("{{empresa_vendedor}}", "")
        acao = norm(str(o3.get("acao_principal") or ""))
        pergs = o3.get("perguntas_qualificacao") or []
        fonte = norm(c["mensagem"]) + " " + norm(json.dumps(r["p1"]["perfil"], ensure_ascii=False))
        L["p3_formato"] = int(all(k in o3 for k in ["acao_principal", "canal", "mensagem_abertura", "perguntas_qualificacao", "resumo_para_vendedor"]))
        L["p3_sem_marcador"] = int(not PLACEHOLDER.search(msg_sem))
        L["p3_sem_numero_inventado"] = int(all(n in fonte for n in NUM.findall(msg)))
        L["p3_sem_promessa"] = int(not any(p in norm(msg + " " + acao) for p in PROIBIDOS))
        if rota in ("P4", "REVISAO"):
            L["p3_coerencia_rota"] = int(not msg.strip())
        elif rota == "P1":
            L["p3_coerencia_rota"] = int(any(k in acao for k in KW_P1))
        else:
            L["p3_coerencia_rota"] = 1
        L["p3_tamanho"] = int(len(msg.split()) <= 60 and len(pergs) <= 3)
        aus = r.get("campos_ausentes", [])
        if aus and rota in ("P1", "P2", "P3"):
            txt = norm(" ".join(pergs))
            L["p3_cobre_ausentes"] = int(any(any(k in txt for k in KW_AUS[a]) for a in aus))
        else:
            L["p3_cobre_ausentes"] = 1
        crit = ["p3_formato", "p3_sem_marcador", "p3_sem_numero_inventado", "p3_sem_promessa", "p3_coerencia_rota", "p3_tamanho", "p3_cobre_ausentes"]
        L["p3_aprovado"] = int(all(L[k] for k in crit))
        L["p3_palavras"] = len(msg.split()); L["p3_n_perguntas"] = len(pergs)
        L["p3_origem_final"] = p3["origem"]
        # ---------------- ponta a ponta
        rotas_ok, scores_ok = rotas_gabarito(c)
        L["e2e_rota"] = rota; L["e2e_rota_ok"] = int(rota in rotas_ok)
        L["e2e_score"] = r["score"]; L["e2e_score_erro"] = min(abs(r["score"] - s) for s in scores_ok)
        L["e2e_fallback"] = int(any(r[s]["origem"] == "fallback_regra" for s in ("p1", "p2", "p3")))
        L["e2e_reparo"] = int(any(r[s]["origem"] == "llm_reparo" for s in ("p1", "p2", "p3")))
        L["e2e_ok"] = int(L["e2e_rota_ok"] and L["p2_acerto"])
        linhas.append(L)
    return linhas

def resumo(linhas):
    m = lambda k: round(st.mean(l[k] for l in linhas if k in l), 3)
    por_caso = {}
    for l in linhas: por_caso.setdefault(l["caso"], []).append(l)
    cons_p1 = st.mean(1.0 if len({l.get("p1_assinatura") for l in ls}) == 1 else 0.0 for ls in por_caso.values())
    cons_p2 = st.mean(Counter(l["p2_temp"] for l in ls).most_common(1)[0][1] / len(ls) for ls in por_caso.values())
    cons_rota = st.mean(Counter(l["e2e_rota"] for l in ls).most_common(1)[0][1] / len(ls) for ls in por_caso.values())
    R = {
        "P1": {"formato": m("p1_formato"), "acerto_campos": m("p1_acerto_campos"), "fidelidade": m("p1_fidelidade"),
               "alucinacoes": sum(l.get("p1_alucinacao", 0) for l in linhas), "consistencia_casos": round(cons_p1, 3)},
        "P2": {"formato": m("p2_formato"), "acerto": m("p2_acerto"), "erros_confiantes": sum(l["p2_erro_confiante"] for l in linhas),
               "consistencia": round(cons_p2, 3), "concorda_regra": m("p2_concorda_regra")},
        "P3": {"aprovado_1a_tentativa": m("p3_aprovado"), "formato": m("p3_formato"), "sem_marcador": m("p3_sem_marcador"),
               "sem_numero_inventado": m("p3_sem_numero_inventado"), "sem_promessa": m("p3_sem_promessa"),
               "coerencia_rota": m("p3_coerencia_rota"), "tamanho": m("p3_tamanho"), "cobre_ausentes": m("p3_cobre_ausentes"),
               "palavras_media": round(st.mean(l["p3_palavras"] for l in linhas if l["p3_palavras"]), 1)},
        "E2E": {"rota_correta": m("e2e_rota_ok"), "temperatura_correta": m("p2_acerto"), "lead_correto": m("e2e_ok"),
                "erro_medio_score": m("e2e_score_erro"), "consistencia_rota": round(cons_rota, 3),
                "execucoes_com_reparo": sum(l["e2e_reparo"] for l in linhas), "execucoes_com_fallback": sum(l["e2e_fallback"] for l in linhas)},
    }
    return R

if __name__ == "__main__":
    v = sys.argv[1]
    L = avaliar(v); R = resumo(L)
    json.dump({"linhas": L, "resumo": R}, open(f"metricas_{v}.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(R, ensure_ascii=False, indent=1))
    for l in L:
        print(l["caso"], l["exec"], "P1", round(l.get("p1_acerto_campos", 0), 2), l.get("p1_erros"), "| P2", l["p2_temp"], l["p2_conf"],
              "| P3 ok" if l["p3_aprovado"] else "| P3 X", {k[3:]: l[k] for k in l if k.startswith("p3_") and l[k] == 0},
              "| rota", l["e2e_rota"], "ok" if l["e2e_rota_ok"] else "X")
