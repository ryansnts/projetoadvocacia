"""
LEXFLOW — Sistema de Gestão Jurídica
Distribuição inteligente de processos com pontuação, agenda e relatórios
"""

from flask import Flask, render_template, request, jsonify, send_file
import json, os, io, math, random
from datetime import datetime, date, timedelta
from collections import defaultdict

app = Flask(__name__)
random.seed(42)

DB_FILE = os.path.join(os.path.dirname(__file__), "dados.json")

# ──────────────────────────────────────────────────────────
#  CONFIGURAÇÃO GLOBAL
# ──────────────────────────────────────────────────────────
COMPLEXIDADE_CFG = {
    "alta":  {"pontos": 3, "idas_semana": 4, "semanas": [1,2,3,4], "cor": "#ef4444"},
    "media": {"pontos": 2, "idas_semana": 3, "semanas": [1,2,3],   "cor": "#f59e0b"},
    "baixa": {"pontos": 1, "idas_semana": 1, "semanas": [1],        "cor": "#10b981"},
}
DIST_IDEAL = {"alta": 350, "media": 150, "baixa": 500}
CAP_DIARIA = 50

TIPOS = ["Cobrança","Divórcio","Trabalhista","Criminal","Inventário",
         "Pensão Alimentícia","Revisional","Reintegração de Posse",
         "Usucapião","Indenização","Execução Fiscal","Habeas Corpus",
         "Mandado de Segurança","Ação Popular","Tutela Antecipada"]
VARAS = ["1ª Vara Cível","2ª Vara Cível","3ª Vara Cível",
         "Vara Trabalhista","Vara Criminal","Vara de Família e Sucessões",
         "Juizado Especial Cível","Vara da Fazenda Pública"]
STATUS_VALIDOS = ["Aguardando","Em Andamento","Diligência Pendente",
                  "Concluso","Suspenso","Concluído","Arquivado"]
SEMANAS = ["1ª Semana","2ª Semana","3ª Semana","4ª Semana"]
PRIORIDADES = ["Normal","Alta","Urgente"]

# ──────────────────────────────────────────────────────────
#  BANCO DE DADOS
# ──────────────────────────────────────────────────────────
def db_load():
    if os.path.exists(DB_FILE):
        with open(DB_FILE,"r",encoding="utf-8") as f:
            return json.load(f)
    data = _gerar_db_inicial()
    db_save(data)
    return data

def db_save(data):
    with open(DB_FILE,"w",encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)

def _gerar_db_inicial():
    advogados = [
        {"id":1,"nome":"Dr. Carlos Mendes","oab":"AM-12345",
         "especialidade":"Direito Cível","email":"carlos@lexflow.com",
         "telefone":"(92) 99999-0001","ativo":True,"meta_mensal":400},
        {"id":2,"nome":"Dra. Ana Lima","oab":"AM-23456",
         "especialidade":"Direito Trabalhista","email":"ana@lexflow.com",
         "telefone":"(92) 99999-0002","ativo":True,"meta_mensal":380},
        {"id":3,"nome":"Dr. Pedro Souza","oab":"AM-34567",
         "especialidade":"Direito Criminal","email":"pedro@lexflow.com",
         "telefone":"(92) 99999-0003","ativo":True,"meta_mensal":360},
    ]
    processos = _gerar_processos()
    alertas = _gerar_alertas(processos)
    return {
        "advogados": advogados,
        "processos": processos,
        "alertas": alertas,
        "historico": [],
        "meta": {"versao":"2.0","criado_em": str(datetime.now())}
    }

def _gerar_processos():
    complexidades = (["alta"]*350 + ["media"]*150 + ["baixa"]*500)
    random.shuffle(complexidades)
    processos = []
    ano_base = 2024
    for i, comp in enumerate(complexidades, 1):
        adv_id = ((i-1) % 3) + 1
        mes = random.randint(1,12)
        dia = random.randint(1,28)
        data_c = f"{ano_base}-{mes:02d}-{dia:02d}"
        dias_add = random.randint(0,180)
        data_p = (datetime(ano_base,mes,dia)+timedelta(days=dias_add)).strftime("%Y-%m-%d")
        status = random.choices(
            STATUS_VALIDOS,
            weights=[15,30,20,10,5,15,5], k=1)[0]
        processos.append({
            "id": i,
            "numero": f"{10000+i}-{random.randint(10,99)}.{ano_base}.8.04.{random.randint(1,9):04d}",
            "tipo": random.choice(TIPOS),
            "complexidade": comp,
            "advogado_id": adv_id,
            "vara": random.choice(VARAS),
            "status": status,
            "pontos": COMPLEXIDADE_CFG[comp]["pontos"],
            "semana_programada": random.choice(SEMANAS),
            "prioridade": random.choices(PRIORIDADES, weights=[70,20,10], k=1)[0],
            "diligencias_realizadas": random.randint(0, COMPLEXIDADE_CFG[comp]["idas_semana"]),
            "diligencias_total": COMPLEXIDADE_CFG[comp]["idas_semana"],
            "data_criacao": data_c,
            "data_prazo": data_p,
            "impresso": random.random() > 0.7,
            "scaneado": random.random() > 0.8,
            "observacoes": "",
            "parte_autora": _nome_ficticio(),
            "parte_reu": _nome_ficticio(),
            "valor_causa": round(random.uniform(500, 500000), 2),
            "tags": random.sample(["urgente","recurso","liminar","audiência","perícia"], k=random.randint(0,2)),
        })
    return processos

def _gerar_alertas(processos):
    alertas = []
    hoje = date.today()
    for p in random.sample(processos, 30):
        prazo = datetime.strptime(p["data_prazo"], "%Y-%m-%d").date()
        diff = (prazo - hoje).days
        if diff < 0:
            tipo = "vencido"
            msg = f"Prazo vencido há {abs(diff)} dias"
        elif diff <= 7:
            tipo = "critico"
            msg = f"Prazo em {diff} dias"
        else:
            tipo = "atencao"
            msg = f"Prazo em {diff} dias"
        alertas.append({
            "id": len(alertas)+1,
            "processo_id": p["id"],
            "numero": p["numero"],
            "tipo": tipo,
            "msg": msg,
            "lido": False,
            "data": str(hoje)
        })
    return alertas

def _nome_ficticio():
    prenomes = ["João","Maria","Carlos","Ana","Pedro","Lucia","José","Fernanda","Paulo","Clara"]
    sobrenomes = ["Silva","Santos","Oliveira","Souza","Lima","Costa","Ferreira","Alves","Pereira","Rocha"]
    return f"{random.choice(prenomes)} {random.choice(sobrenomes)}"

# ──────────────────────────────────────────────────────────
#  HELPERS
# ──────────────────────────────────────────────────────────
def _stats_advogado(adv, processos):
    procs = [p for p in processos if p["advogado_id"] == adv["id"]]
    pts = sum(p["pontos"] for p in procs)
    por_comp = defaultdict(int)
    por_status = defaultdict(int)
    for p in procs:
        por_comp[p["complexidade"]] += 1
        por_status[p["status"]] += 1
    concluidos = sum(1 for p in procs if p["status"] in ("Concluído","Arquivado"))
    dilig_semana = sum(COMPLEXIDADE_CFG[p["complexidade"]]["idas_semana"] for p in procs)
    urgentes = sum(1 for p in procs if p["prioridade"] == "Urgente")
    vencidos = sum(1 for p in procs
                   if datetime.strptime(p["data_prazo"],"%Y-%m-%d").date() < date.today()
                   and p["status"] not in ("Concluído","Arquivado"))
    return {
        **adv,
        "total_processos": len(procs),
        "pontuacao": pts,
        "por_complexidade": dict(por_comp),
        "por_status": dict(por_status),
        "diligencias_semana": dilig_semana,
        "concluidos": concluidos,
        "pendentes": len(procs) - concluidos,
        "urgentes": urgentes,
        "vencidos": vencidos,
        "produtividade_pct": round(concluidos/len(procs)*100 if procs else 0, 1),
        "meta_pct": round(pts/adv.get("meta_mensal",400)*100 if adv.get("meta_mensal") else 0, 1),
    }

def _calcular_agenda(processos):
    contagem = defaultdict(lambda: defaultdict(int))
    for p in processos:
        for idx in COMPLEXIDADE_CFG[p["complexidade"]]["semanas"]:
            semana = SEMANAS[idx-1]
            contagem[semana][p["advogado_id"]] += 1
    return {s: {str(k):v for k,v in m.items()} for s,m in contagem.items()}

def _log(db, acao, detalhe):
    db["historico"].append({
        "id": len(db["historico"])+1,
        "acao": acao,
        "detalhe": detalhe,
        "data": str(datetime.now())[:19]
    })
    db["historico"] = db["historico"][-200:]  # mantém últimas 200

# ──────────────────────────────────────────────────────────
#  ROTAS PRINCIPAIS
# ──────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/dashboard")
def api_dashboard():
    db = db_load()
    processos = db["processos"]
    advogados = db["advogados"]
    hoje = date.today()

    por_comp = defaultdict(int)
    por_status = defaultdict(int)
    por_semana = defaultdict(int)
    pontos_total = vencidos_total = urgentes_total = 0
    valores_total = 0

    for p in processos:
        por_comp[p["complexidade"]] += 1
        por_status[p["status"]] += 1
        por_semana[p["semana_programada"]] += 1
        pontos_total += p["pontos"]
        valores_total += p.get("valor_causa", 0)
        if p.get("prioridade") == "Urgente":
            urgentes_total += 1
        prazo = datetime.strptime(p["data_prazo"],"%Y-%m-%d").date()
        if prazo < hoje and p["status"] not in ("Concluído","Arquivado"):
            vencidos_total += 1

    adv_stats = [_stats_advogado(a, processos) for a in advogados]

    # tendência (simulada por semana de criação)
    meses = defaultdict(lambda: {"processos":0,"pontos":0})
    for p in processos:
        m = p["data_criacao"][:7]
        meses[m]["processos"] += 1
        meses[m]["pontos"] += p["pontos"]
    tendencia = [{"mes":k,"processos":v["processos"],"pontos":v["pontos"]}
                 for k,v in sorted(meses.items())[-6:]]

    alertas_nao_lidos = sum(1 for a in db.get("alertas",[]) if not a["lido"])

    return jsonify({
        "resumo": {
            "total_processos": len(processos),
            "pontos_total": pontos_total,
            "por_complexidade": dict(por_comp),
            "por_status": dict(por_status),
            "por_semana": dict(por_semana),
            "cap_diaria_total": CAP_DIARIA * 3,
            "vencidos": vencidos_total,
            "urgentes": urgentes_total,
            "valor_total": round(valores_total, 2),
            "concluidos": por_status.get("Concluído",0) + por_status.get("Arquivado",0),
        },
        "advogados": adv_stats,
        "agenda": _calcular_agenda(processos),
        "tendencia": tendencia,
        "alertas_count": alertas_nao_lidos,
    })

@app.route("/api/processos")
def api_processos():
    db = db_load()
    f = processos = db["processos"]

    busca      = request.args.get("busca","").lower()
    comp       = request.args.get("complexidade","")
    adv_id     = request.args.get("advogado_id","")
    status     = request.args.get("status","")
    semana     = request.args.get("semana","")
    prioridade = request.args.get("prioridade","")
    vencidos   = request.args.get("vencidos","")
    ordenar    = request.args.get("ordenar","id")
    pagina     = int(request.args.get("pagina",1))
    por_pagina = int(request.args.get("por_pagina",25))

    if busca:
        f = [p for p in f if busca in p["numero"].lower()
             or busca in p["tipo"].lower()
             or busca in p.get("parte_autora","").lower()
             or busca in p.get("parte_reu","").lower()]
    if comp:       f = [p for p in f if p["complexidade"] == comp]
    if adv_id:     f = [p for p in f if p["advogado_id"] == int(adv_id)]
    if status:     f = [p for p in f if p["status"] == status]
    if semana:     f = [p for p in f if p["semana_programada"] == semana]
    if prioridade: f = [p for p in f if p.get("prioridade") == prioridade]
    if vencidos == "1":
        hoje = date.today()
        f = [p for p in f
             if datetime.strptime(p["data_prazo"],"%Y-%m-%d").date() < hoje
             and p["status"] not in ("Concluído","Arquivado")]

    # ordenação
    rev = ordenar.startswith("-")
    key = ordenar.lstrip("-")
    try:
        f = sorted(f, key=lambda p: p.get(key,"") or "", reverse=rev)
    except: pass

    total = len(f)
    inicio = (pagina-1)*por_pagina
    return jsonify({
        "processos": f[inicio:inicio+por_pagina],
        "total": total,
        "pagina": pagina,
        "total_paginas": max(1, math.ceil(total/por_pagina))
    })

@app.route("/api/processos/<int:pid>", methods=["GET"])
def get_processo(pid):
    db = db_load()
    p = next((x for x in db["processos"] if x["id"]==pid), None)
    return jsonify(p) if p else (jsonify({"erro":"não encontrado"}),404)

@app.route("/api/processos/<int:pid>", methods=["PATCH"])
def patch_processo(pid):
    db = db_load()
    dados = request.json
    for p in db["processos"]:
        if p["id"] == pid:
            old_status = p["status"]
            for k,v in dados.items():
                if k in p: p[k] = v
            # recalcula pontos se complexidade mudou
            if "complexidade" in dados:
                p["pontos"] = COMPLEXIDADE_CFG[dados["complexidade"]]["pontos"]
            _log(db, "editar_processo", f"Processo #{pid} editado: {list(dados.keys())}")
            db_save(db)
            return jsonify({"ok":True,"processo":p})
    return jsonify({"erro":"não encontrado"}),404

@app.route("/api/processos", methods=["POST"])
def criar_processo():
    db = db_load()
    dados = request.json
    comp = dados.get("complexidade","baixa")
    novo_id = max((p["id"] for p in db["processos"]), default=0) + 1
    novo = {
        "id": novo_id,
        "numero": dados.get("numero", f"99{novo_id:05d}-00.2024.8.04.0001"),
        "tipo": dados.get("tipo",""),
        "complexidade": comp,
        "advogado_id": dados.get("advogado_id", 1),
        "vara": dados.get("vara",""),
        "status": "Aguardando",
        "pontos": COMPLEXIDADE_CFG[comp]["pontos"],
        "semana_programada": dados.get("semana_programada","1ª Semana"),
        "prioridade": dados.get("prioridade","Normal"),
        "diligencias_realizadas": 0,
        "diligencias_total": COMPLEXIDADE_CFG[comp]["idas_semana"],
        "data_criacao": str(date.today()),
        "data_prazo": dados.get("data_prazo", str(date.today()+timedelta(days=90))),
        "impresso": False, "scaneado": False,
        "observacoes": dados.get("observacoes",""),
        "parte_autora": dados.get("parte_autora",""),
        "parte_reu": dados.get("parte_reu",""),
        "valor_causa": float(dados.get("valor_causa",0)),
        "tags": dados.get("tags",[]),
    }
    db["processos"].append(novo)
    _log(db, "criar_processo", f"Processo #{novo_id} criado")
    db_save(db)
    return jsonify({"ok":True,"processo":novo}), 201

@app.route("/api/processos/<int:pid>", methods=["DELETE"])
def deletar_processo(pid):
    db = db_load()
    antes = len(db["processos"])
    db["processos"] = [p for p in db["processos"] if p["id"] != pid]
    if len(db["processos"]) < antes:
        _log(db,"deletar_processo",f"Processo #{pid} removido")
        db_save(db)
        return jsonify({"ok":True})
    return jsonify({"erro":"não encontrado"}),404

@app.route("/api/advogados")
def api_advogados():
    db = db_load()
    return jsonify(db["advogados"])

@app.route("/api/advogados/<int:aid>", methods=["PATCH"])
def patch_advogado(aid):
    db = db_load()
    dados = request.json
    for a in db["advogados"]:
        if a["id"] == aid:
            for k,v in dados.items(): a[k] = v
            _log(db,"editar_advogado",f"Advogado #{aid} editado")
            db_save(db)
            return jsonify({"ok":True,"advogado":a})
    return jsonify({"erro":"não encontrado"}),404

@app.route("/api/redistribuir", methods=["POST"])
def redistribuir():
    db = db_load()
    processos = db["processos"]
    modo = (request.json or {}).get("modo","balanceado")

    ordem = {"alta":0,"media":1,"baixa":2}
    processos.sort(key=lambda p: ordem[p["complexidade"]])

    if modo == "balanceado":
        pontos = {1:0, 2:0, 3:0}
        for p in processos:
            adv = min(pontos, key=pontos.get)
            p["advogado_id"] = adv
            pontos[adv] += p["pontos"]
        detalhe = f"Balanceado por pontos: {pontos}"
    else:  # round-robin
        for i, p in enumerate(processos):
            p["advogado_id"] = (i % 3) + 1
        detalhe = "Round-robin igualitário"

    _log(db,"redistribuir",detalhe)
    db_save(db)
    return jsonify({"ok":True,"detalhe":detalhe})

@app.route("/api/alertas")
def api_alertas():
    db = db_load()
    return jsonify(db.get("alertas",[]))

@app.route("/api/alertas/<int:aid>/lido", methods=["POST"])
def marcar_lido(aid):
    db = db_load()
    for a in db.get("alertas",[]):
        if a["id"] == aid:
            a["lido"] = True
            db_save(db)
            return jsonify({"ok":True})
    return jsonify({"erro":"não encontrado"}),404

@app.route("/api/historico")
def api_historico():
    db = db_load()
    h = db.get("historico",[])
    return jsonify(list(reversed(h))[:50])

@app.route("/api/reset", methods=["POST"])
def reset():
    if os.path.exists(DB_FILE): os.remove(DB_FILE)
    db_load()
    return jsonify({"ok":True})

# ──────────────────────────────────────────────────────────
#  PDF — IMPRESSÃO & SCANNER
# ──────────────────────────────────────────────────────────
def _filtrar_para_pdf(db, dados):
    ps = db["processos"]
    if dados.get("advogado_id"): ps=[p for p in ps if p["advogado_id"]==int(dados["advogado_id"])]
    if dados.get("complexidade"): ps=[p for p in ps if p["complexidade"]==dados["complexidade"]]
    if dados.get("semana"): ps=[p for p in ps if p["semana_programada"]==dados["semana"]]
    if dados.get("status"): ps=[p for p in ps if p["status"]==dados["status"]]
    return ps

@app.route("/api/pdf/impressao", methods=["POST"])
def pdf_impressao():
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import (SimpleDocTemplate, Table, TableStyle,
                                     Paragraph, Spacer, HRFlowable, KeepTogether)
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

    try:
        dados = request.json or {}
        db = db_load()
        processos = _filtrar_para_pdf(db, dados)
        advs = {a["id"]:a for a in db["advogados"]}

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4,
            leftMargin=1.4*cm, rightMargin=1.4*cm,
            topMargin=1.8*cm, bottomMargin=1.8*cm)

        NAVY = colors.HexColor("#0f2744")
        GOLD = colors.HexColor("#c9a84c")
        COR = {"alta":colors.HexColor("#fef2f2"),
               "media":colors.HexColor("#fffbeb"),
               "baixa":colors.HexColor("#f0fdf4")}
        COR2= {"alta":colors.HexColor("#fee2e2"),
               "media":colors.HexColor("#fef9c3"),
               "baixa":colors.HexColor("#dcfce7")}

        sT = ParagraphStyle("t", fontSize=15, fontName="Helvetica-Bold",
                            textColor=NAVY, alignment=TA_CENTER, spaceAfter=2)
        sS = ParagraphStyle("s", fontSize=8, fontName="Helvetica",
                            textColor=colors.HexColor("#64748b"), alignment=TA_CENTER)
        sC = ParagraphStyle("c", fontSize=6.5, fontName="Helvetica", leading=8)
        sB = ParagraphStyle("b", fontSize=6.5, fontName="Helvetica-Bold", leading=8)

        els = []
        els.append(Paragraph("LEXFLOW — Sistema de Rotas Programadas", sT))
        els.append(Paragraph(
            f"Relatório de Processos  ·  Emitido em {datetime.now().strftime('%d/%m/%Y às %H:%M')}  ·  {len(processos)} processos",sS))
        els.append(Spacer(1,0.3*cm))
        els.append(HRFlowable(width="100%", thickness=2, color=NAVY))
        els.append(Spacer(1,0.25*cm))

        # Resumo
        pts = sum(p["pontos"] for p in processos)
        alta = sum(1 for p in processos if p["complexidade"]=="alta")
        media= sum(1 for p in processos if p["complexidade"]=="media")
        baixa= sum(1 for p in processos if p["complexidade"]=="baixa")
        conc = sum(1 for p in processos if p["status"] in ("Concluído","Arquivado"))

        sr = [
            [Paragraph("TOTAL",sB),Paragraph("PONTUAÇÃO",sB),Paragraph("ALTA",sB),
             Paragraph("MÉDIA",sB),Paragraph("BAIXA",sB),Paragraph("CONCLUÍDOS",sB)],
            [Paragraph(str(len(processos)),sT),Paragraph(str(pts),sT),
             Paragraph(str(alta),sT),Paragraph(str(media),sT),
             Paragraph(str(baixa),sT),Paragraph(str(conc),sT)],
        ]
        tr = Table(sr, colWidths=[2.9*cm]*6)
        tr.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
            ("BACKGROUND",(0,1),(-1,1),colors.HexColor("#f8fafc")),
            ("ALIGN",(0,0),(-1,-1),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("FONTSIZE",(0,0),(-1,-1),7),("ROWHEIGHT",(0,0),(-1,-1),0.6*cm),
            ("GRID",(0,0),(-1,-1),0.3,colors.HexColor("#e2e8f0")),
            ("LINEBELOW",(0,0),(-1,0),1.5,GOLD),
        ]))
        els.append(tr)
        els.append(Spacer(1,0.35*cm))

        # Tabela principal
        cab = ["#","Nº PROCESSO","TIPO","ADVOGADO","COMPLEXIDADE","STATUS","PTS","PRAZO","✓"]
        rows = [cab]
        for i,p in enumerate(processos,1):
            adv = advs.get(p["advogado_id"],{})
            nm = adv.get("nome","—").replace("Dr. ","").replace("Dra. ","")
            prazo = p.get("data_prazo","")[-5:] if p.get("data_prazo") else "—"
            rows.append([
                Paragraph(str(i),sC),
                Paragraph(p["numero"][:30],sC),
                Paragraph(p["tipo"],sC),
                Paragraph(nm,sC),
                Paragraph(p["complexidade"].upper(),sB),
                Paragraph(p["status"],sC),
                Paragraph(str(p["pontos"]),sB),
                Paragraph(prazo,sC),
                "□"
            ])
        cw=[0.55*cm,4.6*cm,2.7*cm,2.9*cm,1.9*cm,2.6*cm,0.75*cm,1.1*cm,0.6*cm]
        tab = Table(rows, colWidths=cw, repeatRows=1)
        st = TableStyle([
            ("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
            ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
            ("FONTSIZE",(0,0),(-1,-1),6.5),
            ("ALIGN",(0,0),(-1,-1),"CENTER"),("ALIGN",(1,1),(3,-1),"LEFT"),
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("ROWHEIGHT",(0,0),(-1,-1),0.5*cm),
            ("GRID",(0,0),(-1,-1),0.2,colors.HexColor("#e2e8f0")),
            ("LINEBELOW",(0,0),(-1,0),1.5,GOLD),
        ])
        for idx,p in enumerate(processos,1):
            bg = COR2[p["complexidade"]] if idx%2==0 else COR[p["complexidade"]]
            st.add("BACKGROUND",(0,idx),(-1,idx),bg)
        tab.setStyle(st)
        els.append(tab)

        # Rodapé
        els.append(Spacer(1,0.4*cm))
        els.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbd5e1")))
        els.append(Paragraph(
            f"LEXFLOW — Documento gerado automaticamente · Confidencial · {datetime.now().year}",
            ParagraphStyle("r",fontSize=6,textColor=colors.HexColor("#94a3b8"),alignment=TA_CENTER,spaceBefore=4)))

        doc.build(els)
        buf.seek(0)
        return send_file(buf, mimetype="application/pdf", as_attachment=True,
                         download_name=f"lexflow_processos_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf")
    except Exception as e:
        return jsonify({"erro":str(e)}),500

@app.route("/api/pdf/scanner", methods=["POST"])
def pdf_scanner():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER

    try:
        dados = request.json or {}
        db = db_load()
        processos = _filtrar_para_pdf(db, dados)
        advs = {a["id"]:a for a in db["advogados"]}

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4,
            leftMargin=1.2*cm, rightMargin=1.2*cm,
            topMargin=1.5*cm, bottomMargin=1.5*cm)

        sT = ParagraphStyle("t",fontSize=13,fontName="Helvetica-Bold",alignment=TA_CENTER,spaceAfter=3)
        sS = ParagraphStyle("s",fontSize=9,fontName="Helvetica",alignment=TA_CENTER,spaceAfter=8)
        sC = ParagraphStyle("c",fontSize=8,fontName="Helvetica",leading=10)
        sB = ParagraphStyle("b",fontSize=8,fontName="Helvetica-Bold",leading=10)

        els = []
        els.append(Paragraph("LEXFLOW — LISTA PARA DIGITALIZAÇÃO / SCANNER", sT))
        els.append(Paragraph(
            f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M')}  |  Total: {len(processos)} processos  |  Operador: _______________",sS))
        els.append(HRFlowable(width="100%",thickness=2,color=colors.black))
        els.append(Spacer(1,0.3*cm))

        cab = ["Nº","PROCESSO","TIPO","ADVOGADO","COMPLEXIDADE","STATUS","PTS","PRAZO","OK"]
        rows = [cab]
        for i,p in enumerate(processos,1):
            adv = advs.get(p["advogado_id"],{})
            nm = adv.get("nome","—").replace("Dr. ","").replace("Dra. ","")
            prazo = p.get("data_prazo","")
            rows.append([
                str(i),p["numero"][:28],p["tipo"],nm,
                p["complexidade"].upper(),p["status"],str(p["pontos"]),prazo,"[ ]"
            ])

        cw=[0.65*cm,4.3*cm,2.8*cm,3.1*cm,2.2*cm,2.6*cm,0.75*cm,1.9*cm,0.75*cm]
        tab = Table(rows, colWidths=cw, repeatRows=1)
        tab.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),colors.black),
            ("TEXTCOLOR",(0,0),(-1,0),colors.white),
            ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
            ("FONTNAME",(0,1),(-1,-1),"Helvetica"),
            ("FONTSIZE",(0,0),(-1,-1),8),
            ("ALIGN",(0,0),(-1,-1),"CENTER"),
            ("ALIGN",(1,1),(3,-1),"LEFT"),
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("ROWHEIGHT",(0,0),(-1,-1),0.68*cm),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f5f5f5")]),
            ("GRID",(0,0),(-1,-1),0.5,colors.black),
            ("LINEBELOW",(0,0),(-1,0),2.5,colors.black),
        ]))
        els.append(tab)
        els.append(Spacer(1,0.5*cm))
        els.append(Paragraph(
            "Assinatura: _________________________________     Data: ___/___/______     Rubrica: ________",
            ParagraphStyle("r",fontSize=9,fontName="Helvetica",alignment=TA_CENTER)))

        doc.build(els)
        buf.seek(0)
        return send_file(buf, mimetype="application/pdf", as_attachment=True,
                         download_name=f"lexflow_scanner_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf")
    except Exception as e:
        return jsonify({"erro":str(e)}),500

@app.route("/api/pdf/advogado/<int:aid>", methods=["GET"])
def pdf_advogado(aid):
    """Relatório individual do advogado"""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_LEFT

    try:
        db = db_load()
        adv = next((a for a in db["advogados"] if a["id"]==aid), None)
        if not adv: return jsonify({"erro":"advogado não encontrado"}),404
        processos = [p for p in db["processos"] if p["advogado_id"]==aid]
        stats = _stats_advogado(adv, db["processos"])

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf,pagesize=A4,
            leftMargin=2*cm,rightMargin=2*cm,topMargin=2*cm,bottomMargin=2*cm)

        NAVY=colors.HexColor("#0f2744"); GOLD=colors.HexColor("#c9a84c")
        sT=ParagraphStyle("t",fontSize=16,fontName="Helvetica-Bold",textColor=NAVY,spaceAfter=4,alignment=TA_CENTER)
        sS=ParagraphStyle("s",fontSize=9,fontName="Helvetica",textColor=colors.HexColor("#64748b"),alignment=TA_CENTER)
        sH=ParagraphStyle("h",fontSize=11,fontName="Helvetica-Bold",textColor=NAVY,spaceBefore=12,spaceAfter=4)
        sC=ParagraphStyle("c",fontSize=8,fontName="Helvetica",leading=10)
        sB=ParagraphStyle("b",fontSize=8,fontName="Helvetica-Bold",leading=10)

        els=[]
        els.append(Paragraph("LEXFLOW — Relatório Individual", sT))
        els.append(Paragraph(f"Gerado em {datetime.now().strftime('%d/%m/%Y %H:%M')}", sS))
        els.append(Spacer(1,0.2*cm))
        els.append(HRFlowable(width="100%",thickness=2,color=NAVY))
        els.append(Spacer(1,0.3*cm))

        # Info advogado
        info=[
            [Paragraph("ADVOGADO",sB),Paragraph(adv["nome"],sC)],
            [Paragraph("OAB",sB),Paragraph(adv["oab"],sC)],
            [Paragraph("ESPECIALIDADE",sB),Paragraph(adv["especialidade"],sC)],
            [Paragraph("EMAIL",sB),Paragraph(adv.get("email","—"),sC)],
        ]
        ti=Table(info,colWidths=[4*cm,12*cm])
        ti.setStyle(TableStyle([
            ("ROWBACKGROUNDS",(0,0),(-1,-1),[colors.HexColor("#f8fafc"),colors.white]),
            ("GRID",(0,0),(-1,-1),0.3,colors.HexColor("#e2e8f0")),
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("ROWHEIGHT",(0,0),(-1,-1),0.6*cm),
            ("FONTSIZE",(0,0),(-1,-1),8),
        ]))
        els.append(ti)
        els.append(Spacer(1,0.3*cm))

        # Estatísticas
        els.append(Paragraph("Estatísticas de Desempenho", sH))
        sd=[
            ["Processos","Pontuação","Alta","Média","Baixa","Concluídos","Produtividade"],
            [str(stats["total_processos"]),str(stats["pontuacao"]),
             str(stats["por_complexidade"].get("alta",0)),
             str(stats["por_complexidade"].get("media",0)),
             str(stats["por_complexidade"].get("baixa",0)),
             str(stats["concluidos"]),f'{stats["produtividade_pct"]}%'],
        ]
        ts=Table(sd,colWidths=[2.28*cm]*7)
        ts.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
            ("BACKGROUND",(0,1),(-1,1),colors.HexColor("#f0f4ff")),
            ("ALIGN",(0,0),(-1,-1),"CENTER"),("VALIGN",(0,0),(-1,-1),"MIDDLE"),
            ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),8),
            ("ROWHEIGHT",(0,0),(-1,-1),0.65*cm),
            ("GRID",(0,0),(-1,-1),0.3,colors.HexColor("#e2e8f0")),
            ("LINEBELOW",(0,0),(-1,0),1.5,GOLD),
        ]))
        els.append(ts)
        els.append(Spacer(1,0.3*cm))

        # Lista de processos
        els.append(Paragraph(f"Processos Atribuídos ({len(processos)})", sH))
        cab=["#","Nº PROCESSO","TIPO","COMPLEXIDADE","STATUS","PRAZO","PTS"]
        rows=[cab]
        for i,p in enumerate(processos,1):
            rows.append([str(i),p["numero"][:28],p["tipo"],
                         p["complexidade"].capitalize(),p["status"],
                         p.get("data_prazo","—"),str(p["pontos"])])
        cw2=[0.6*cm,4.8*cm,3*cm,2.2*cm,2.8*cm,2.2*cm,0.8*cm]
        tab=Table(rows,colWidths=cw2,repeatRows=1)
        tab.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),NAVY),("TEXTCOLOR",(0,0),(-1,0),colors.white),
            ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),
            ("FONTSIZE",(0,0),(-1,-1),7),
            ("ALIGN",(0,0),(-1,-1),"CENTER"),("ALIGN",(1,1),(2,-1),"LEFT"),
            ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("ROWHEIGHT",(0,0),(-1,-1),0.5*cm),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#f8fafc")]),
            ("GRID",(0,0),(-1,-1),0.2,colors.HexColor("#e2e8f0")),
        ]))
        els.append(tab)

        doc.build(els)
        buf.seek(0)
        return send_file(buf,mimetype="application/pdf",as_attachment=True,
                         download_name=f"relatorio_{adv['nome'].replace(' ','_')}_{datetime.now().strftime('%Y%m%d')}.pdf")
    except Exception as e:
        return jsonify({"erro":str(e)}),500

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    print("⚖️  LEXFLOW — Sistema de Gestão Jurídica v2.0")
    print("=" * 48)
    print(f"🌐  Acesse: http://localhost:{port}")
    app.run(debug=False, host="0.0.0.0", port=port)
