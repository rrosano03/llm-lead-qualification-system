"""
Orquestrador do experimento: gera os jobs de cada etapa, lê as respostas,
valida, cria jobs de reparo e aplica fallback. Estado salvo em state/<versao>.json.

Uso:
  python3 orq.py jobs  <versao> <p1|p2|p3>      # gera prompts renderizados para as 36 execuções
  python3 orq.py ingest <versao> <p1|p2|p3>     # valida respostas; lista reparos pendentes
  python3 orq.py final <versao> <p1|p2|p3>      # aplica fallback onde o reparo também falhou
"""
import json, os, sys
from pipeline import *

RUNS = [int(x) for x in os.environ.get("RUNS", "1,2,3").split(",")]

def st_path(v): return os.path.join(BASE, "state", f"{v}.json")
def load(v):
    p = st_path(v)
    return json.load(open(p)) if os.path.exists(p) else {}
def save(v, s):
    os.makedirs(os.path.dirname(st_path(v)), exist_ok=True)
    json.dump(s, open(st_path(v), "w"), ensure_ascii=False, indent=1)

def jpath(v, step, key, rep=False):
    return os.path.join(BASE, "jobs", v, step, key + ("_rep" if rep else "") + ".txt")
def opath(v, step, key, rep=False):
    return os.path.join(BASE, "out", v, step, key + ("_rep" if rep else "") + ".txt")

PROMPT_FILES = {"p1": "p1_extrator.txt", "p2": "p2_classificador.txt", "p3": "p3_acao.txt"}

def render_step(v, step, key, s):
    cid = key.split("_")[0]
    c = caso(cid)
    e0 = s[key]["etapa0"]
    pf = os.path.join(BASE, "prompts", v.split("_")[0], PROMPT_FILES[step])  # v1_holdout usa prompts/v1
    if step == "p1":
        return render(pf, data=DATA_REF, mensagem=e0["mensagem"])
    if step == "p2":
        return render(pf, perfil=s[key]["p1"]["perfil"], mensagem=e0["mensagem"])
    if step == "p3":
        r = s[key]
        resp, sla = ROTAS[r["rota"]]
        return render(pf, rota=r["rota"], responsavel=resp, sla=sla, temperatura=r["p2"]["temperatura"],
                      score=str(r["score"]), perfil=r["p1"]["perfil"],
                      campos_ausentes=", ".join(r["campos_ausentes"]) or "nenhuma", mensagem=e0["mensagem"])

def cmd_jobs(v, step):
    s = load(v)
    criados = []
    for c in CASOS["casos"]:
        for n in RUNS:
            key = f"{c['id']}_r{n}"
            if step == "p1":
                s.setdefault(key, {})["etapa0"] = etapa0(c["mensagem"])
                if s[key]["etapa0"]["status"] != "ok":
                    continue
            prompt = render_step(v, step, key, s)
            s[key].setdefault("prompts", {})[step] = prompt
            p = jpath(v, step, key); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w").write(WRAPPER.format(prompt=prompt))
            os.makedirs(os.path.dirname(opath(v, step, key)), exist_ok=True)
            criados.append(key)
    save(v, s)
    print(" ".join(criados))

def validar(step, o, key, s):
    msg = s[key]["etapa0"]["mensagem"]
    if step == "p1":
        b, a, perfil = validar_p1(o, msg); return b, a, {"perfil": perfil}
    if step == "p2":
        b, a = validar_p2(o); return b, a, ({"temperatura": o["temperatura"], "confianca": o["confianca"]} if not b else {})
    if step == "p3":
        b, a, o2 = validar_p3(o, msg, s[key]["p1"]["perfil"], s[key]["rota"]); return b, a, {"acao": o2}

def tentar(step, txt, key, s):
    try:
        o = parse_json(txt)
    except Exception as e:
        return None, [f"JSON inválido: {e}"], [], {}
    b, a, res = validar(step, o, key, s)
    return o, b, a, res

def cmd_ingest(v, step):
    s = load(v); reparos = []
    for key in sorted(s):
        if "prompts" not in s[key] or step not in s[key]["prompts"]:
            continue
        out = opath(v, step, key)
        raw = open(out).read() if os.path.exists(out) else None
        o, b, a, res = tentar(step, raw, key, s) if raw else (None, ["sem resposta"], [], {})
        reg = {"raw": raw, "parsed": o, "bloqueantes": b, "avisos": a, "origem": "llm", **res}
        if b:  # cria job de reparo
            prompt = s[key]["prompts"][step] + REPARO.format(anterior=(raw or "")[:3000], erro="; ".join(b))
            open(jpath(v, step, key, True), "w").write(WRAPPER.format(prompt=prompt))
            reparos.append(key)
        s[key][step] = reg
        if step == "p2" and not b: pos_p2(s, key)
    save(v, s)
    print("REPAROS:", " ".join(reparos) if reparos else "nenhum")

def pos_p2(s, key):
    r = s[key]
    sc, pts = score(r["p1"]["perfil"])
    r["score"], r["score_pts"] = sc, pts
    r["campos_ausentes"] = campos_ausentes(r["p1"]["perfil"])
    r["rota"], r["divergencia"] = decidir_rota(r["p2"]["temperatura"], sc, r["etapa0"]["flags"])
    r["temp_regra"] = regra_temperatura(r["p1"]["perfil"])

def cmd_final(v, step):
    s = load(v)
    for key in sorted(s):
        reg = s[key].get(step)
        if not reg or not reg["bloqueantes"]:
            continue
        out = opath(v, step, key, True)
        raw = open(out).read() if os.path.exists(out) else None
        o, b, a, res = tentar(step, raw, key, s) if raw else (None, ["sem resposta"], [], {})
        reg["reparo"] = {"raw": raw, "bloqueantes": b, "avisos": a}
        if not b:
            reg.update(res); reg["origem"] = "llm_reparo"; reg["avisos"] = a
        else:
            reg["origem"] = "fallback_regra"
            if step == "p1": reg["perfil"] = fallback_p1(s[key]["etapa0"]["mensagem"])
            if step == "p2":
                t = regra_temperatura(s[key]["p1"]["perfil"]); reg.update(temperatura=t, confianca=0.4)
            if step == "p3": reg["acao"] = fallback_p3(s[key]["p1"]["perfil"], s[key]["rota"])
        if step == "p2": pos_p2(s, key)
    save(v, s)
    print("ok")

if __name__ == "__main__":
    cmd, v, step = sys.argv[1:4]
    {"jobs": cmd_jobs, "ingest": cmd_ingest, "final": cmd_final}[cmd](v, step)
