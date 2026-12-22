"""Écrit les pages du rapport Power BI (format PBIR) et le thème."""
import json, shutil
from pathlib import Path
R = Path(__file__).resolve().parent.parent
RP = R / "PilotageAuto.Report"; D = RP / "definition"
shutil.rmtree(RP, ignore_errors=True)
SCH = "https://developer.microsoft.com/json-schemas/fabric/item/report/"
def w(p, o): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(o, ensure_ascii=False, indent=2), encoding="utf-8")
MARINE, BLEU, SARCELLE, ORANGE, VIOLET = "#0B2A5B", "#1F5FBF", "#0E9AA7", "#E07B00", "#8E5BC0"
ENCRE, GRIS, FILET, FOND, ROUGE = "#1B2430", "#5B6775", "#E4E8ED", "#F4F6F9", "#C0322B"
POL = "Segoe UI"

# ---------- Expressions ----------
def lit(v):
    if isinstance(v, bool): v = "true" if v else "false"
    elif isinstance(v, (int, float)): v = f"{v}D"
    else: v = "'" + v.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": v}}}
def ent(v): return {"expr": {"Literal": {"Value": f"{v}L"}}}
def mexp(n): return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Mesures"}}, "Property": n}}
def mes(n): return {"expr": mexp(n)}
def coul(c): return {"solid": {"color": mes(c[1:]) if c.startswith("@") else lit(c)}}
def P(sel=None, **k):
    o = {"properties": {a: (v if isinstance(v, dict) else lit(v)) for a, v in k.items()}}
    if sel: o["selector"] = sel
    return o
def champ(f):
    if "." in f and not f.startswith("S/P"):
        t, c = f.split(".", 1)
        return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, "queryRef": f, "nativeQueryRef": c}
    return {"field": mexp(f), "queryRef": f"_Mesures.{f}", "nativeQueryRef": f}
def proj(L):
    r = []
    for x in L:
        f, nom = x if isinstance(x, tuple) else (x, None)
        p = champ(f)
        if nom: p["displayName"] = nom
        r.append(p)
    return {"projections": r}

class Page:
    def __init__(s, nom, titre, long=None): s.nom, s.titre, s.long, s.v, s.i = nom, titre, long or titre, [], []
    def add(s, id_, typ, x, y, l, h, roles=None, objets=None, titre=None, sous=None, cont=None, tri=None, sync=None, extra=None):
        z = len(s.v) * 100
        vis = {"visualType": typ}
        if roles:
            vis["query"] = {"queryState": {k: proj(v) for k, v in roles.items()}}
            if tri: vis["query"]["sortDefinition"] = {"sort": [{"field": champ(tri[0])["field"], "direction": tri[1]}], "isDefaultSort": False}
        if objets: vis["objects"] = objets
        c = dict(cont or {})
        if titre: c["title"] = [P(show=True, text=titre)]
        if sous: c["subTitle"] = [P(show=True, text=sous)]
        if c: vis["visualContainerObjects"] = c
        if sync: vis["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
        vis["drillFilterOtherVisuals"] = True
        s.v.append({"$schema": SCH + "definition/visualContainer/2.0.0/schema.json", "name": id_, "position": {"x": x, "y": y, "z": z, "width": l, "height": h, "tabOrder": z}, "visual": vis, **(extra or {})})
        return id_
NU = {"padding": [P(top=0, bottom=0, left=0, right=0)], "background": [P(show=False)], "border": [P(show=False)], "title": [P(show=False)], "visualHeader": [P(show=False)]}
def texte(t, taille, c, gras=False):
    st = {"fontSize": f"{taille}pt", "color": c, "fontFamily": POL}
    if gras: st["fontWeight"] = "bold"
    return {"general": [{"properties": {"paragraphs": [{"textRuns": [{"value": t, "textStyle": st}]}]}}]}
X0, LG, GAP = 196, 1068, 12

def socle(pg, message, kpis):
    pg.add("fond", "shape", 0, 0, 180, 720, objets={"shape": [P(tileShape="rectangle")], "fill": [P(show=True), P({"id": "default"}, fillColor=coul(MARINE), transparency=0)], "outline": [P(show=False)]}, cont=NU)
    pg.add("marque", "textbox", 14, 14, 156, 62, objets=texte("Pilotage Auto Direct", 15, "#FFFFFF", True), cont=NU)
    e = lambda i: {"id": i}
    pg.add("nav", "pageNavigator", 8, 84, 164, 210, objets={
        "layout": [P(orientation=ent(1), cellPadding=ent(4))], "shape": [P(e("default"), tileShape="rectangleRounded", roundEdge=ent(6))],
        "outline": [P(e("default"), show=False)],
        "fill": [P(show=True), P(e("default"), fillColor=coul(MARINE), transparency=0), P(e("hover"), fillColor=coul("#24457C"), transparency=0), P(e("selected"), fillColor=coul("#FFFFFF"), transparency=0)],
        "text": [P(show=True), P(e("default"), fontColor=coul("#DCE6F5"), fontSize=11, horizontalAlignment="left", leftMargin=ent(8)), P(e("hover"), fontColor=coul("#FFFFFF")), P(e("selected"), fontColor=coul(MARINE), bold=True)]}, cont=NU)
    y = 318
    for id_, f, lab in (("s_annee", "Calendrier.Année", "Année"), ("s_canal", "Canal.Canal", "Canal"), ("s_formule", "Formule.Formule", "Formule"), ("s_region", "Région.Région", "Région"), ("s_energie", "Énergie.Énergie", "Énergie")):
        o = {"data": [P(mode="Dropdown")], "header": [P(show=True, text=lab, fontColor=coul("#DCE6F5"), textSize=10)], "items": [P(fontColor=coul(ENCRE), background=coul("#FFFFFF"), textSize=10)],
             "selection": [P(singleSelect=(lab == "Année"), strictSingleSelect=(lab == "Année"))]}
        if lab == "Année":
            o["general"] = [{"properties": {"filter": {"filter": {"Version": 2, "From": [{"Name": "c", "Entity": "Calendrier", "Type": 0}], "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": "Année"}}], "Values": [[{"Literal": {"Value": "2026L"}}]]}}}]}}}}]
        pg.add(id_, "slicer", 8, y, 164, 62, {"Values": [f]}, o, cont=NU, sync=lab); y += 66
    pg.add("mention", "textbox", 12, 650, 160, 64, objets=texte("Données simulées, sans lien avec un assureur réel. Période : janv. 2024 à nov. 2026.", 8, "#B9C8E0"), cont=NU)
    pg.add("titre", "textbox", X0, 4, 700, 44, objets=texte(pg.long, 20, ENCRE, True), cont=NU)
    pg.add("message", "textbox", X0, 48, LG, 34, objets=texte("", 8, ENCRE), cont={"background": [P(show=True, color=coul("#E3ECF9"), transparency=0)], "border": [P(show=False)], "visualHeader": [P(show=False)],
        "title": [P(show=True, text=mes(message), fontSize=12, bold=False, fontColor=coul(MARINE), titleWrap=True)]})
    l = (LG - GAP * (len(kpis) - 1)) / len(kpis)
    for i, k in enumerate(kpis):
        k, unite = k if isinstance(k, tuple) else (k, None)
        val = P({"id": "default"}, fontSize=22, fontFamily="Segoe UI Semibold", fontColor=coul(ENCRE), horizontalAlignment="left")
        val["properties"]["labelDisplayUnits"] = lit({"M": 1000000, "k": 1000}.get(unite, 1))
        if unite: val["properties"]["labelPrecision"] = ent(1 if unite == "M" else 0)
        pg.add(f"kpi{i+1}", "cardVisual", round(X0 + i * (l + GAP), 1), 92, round(l, 1), 104, {"Data": [k]},
               {"value": [val], "label": [P({"id": "default"}, show=False)], "outline": [P({"id": "default"}, show=False)], "layout": [P(paddingUniform=ent(0)), P({"id": "default"}, paddingUniform=ent(0))],
                "padding": [P({"id": "default"}, paddingSelection="Custom", leftMargin=ent(0), topMargin=ent(0), bottomMargin=ent(0), rightMargin=ent(0))], "fillCustom": [P({"id": "default"}, show=False)]},
               cont={"title": [P(show=True, text={"Hausse tarifaire moyenne": "Hausse tarifaire", "Résiliations (nb)": "Résiliations", "Sinistres (nb)": "Sinistres"}.get(k, k), fontSize=10, bold=False, fontColor=coul(GRIS))], "subTitle": [P(show=True, text=mes(f"Écart {k}"), fontSize=10, fontColor=coul(f"@Couleur {k}"))]})

m = lambda n: {"metadata": f"_Mesures.{n}"}
AXE0 = {"categoryAxis": [P(show=True, showAxisTitle=False, fontSize=10, labelColor=coul(GRIS), concatenateLabels=False, maxMarginFactor=ent(50))],
        "valueAxis": [P(show=True, showAxisTitle=False, fontSize=10, labelColor=coul(GRIS), gridlineShow=True, gridlineColor=coul(FILET), gridlineStyle="solid")]}
def axes(cache=False, debut=None, fin=None, cat=None):
    o = json.loads(json.dumps(AXE0)); v = o["valueAxis"][0]["properties"]
    if cache: v["show"] = lit(False); v["gridlineShow"] = lit(False)
    if debut is not None: v["start"] = lit(debut)
    if fin is not None: v["end"] = lit(fin)
    if cat: o["categoryAxis"][0]["properties"].update({a: lit(b) for a, b in cat.items()})
    return o
ETI = lambda **k: {"labels": [P(show=True, fontSize=10, color=coul(ENCRE), **k)]}
LEG = {"legend": [P(show=True, position="Top", showTitle=False, fontSize=10, labelColor=coul(GRIS))]}
def bas(pg, id_, x, y, l, h, cat, val, titre, sous=None, tri=True, couleur=BLEU, unite=1, prec=None, typ="clusteredBarChart", fx=None):
    lab = {"labelDisplayUnits": unite}
    if prec is not None: lab["labelPrecision"] = ent(prec)
    dp = [P(fill=coul(couleur))]
    if fx: dp = [P({"data": [{"dataViewWildcard": {"matchingOption": 1}}]}, fill=coul(fx))]
    return pg.add(id_, typ, x, y, l, h, {"Category": [cat], "Y": [val]}, {**axes(cache=True, debut=None if fx else 0, cat={"innerPadding": 35} if typ == "clusteredBarChart" else None), **ETI(**lab), "dataPoint": dp, "legend": [P(show=False)]},
                  titre, sous, tri=(val, "Descending") if tri else (cat, "Ascending"))
def lignes(pg, id_, x, y, l, h, cat, series, titre, sous=None, **ax):
    """series : (mesure, libellé, couleur, épaisseur, tirets)"""
    return pg.add(id_, "lineChart", x, y, l, h, {"Category": [cat], "Y": [(s[0], s[1]) for s in series]},
        {**axes(**ax), **LEG, "dataPoint": [P(m(s[0]), fill=coul(s[2])) for s in series],
         "lineStyles": [P(showMarker=False, strokeWidth=ent(2))] + [P(m(s[0]), strokeWidth=ent(s[3]), lineStyle="dashed" if s[4] else "solid") for s in series]}, titre, sous, tri=(cat, "Ascending"))
def fondfx(mesure, fx): return P({"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": f"_Mesures.{mesure}"}, backColor=coul("@" + fx))
GR = {"grid": [P(gridVertical=False, gridHorizontal=True, gridHorizontalColor=coul(FILET), rowPadding=ent(1), textSize=10)],
      "columnHeaders": [P(fontColor=coul(GRIS), backColor=coul("#FFFFFF"), bold=False, fontSize=10, autoSizeColumnWidth=True, columnAdjustment="growToFit", wordWrap=True)]}
def matrice(pg, id_, x, y, l, h, lig, colo, val, fx, titre, sous=None, tot=True, totcol=True):
    return pg.add(id_, "pivotTable", x, y, l, h, {"Rows": [lig], "Columns": [colo], "Values": [val]},
        {**GR, "rowHeaders": [P(fontColor=coul(ENCRE), fontSize=10)], "values": [P(backColorPrimary=coul("#FFFFFF"), backColorSecondary=coul("#FFFFFF"), fontColorPrimary=coul(ENCRE), fontColorSecondary=coul(ENCRE)), fondfx(val, fx)],
         "subTotals": [P(rowSubtotals=tot, columnSubtotals=totcol)]}, titre, sous)
Y1, H1, Y2, H2 = 208, 244, 464, 244
MOIS = "Calendrier.Début mois"
def hist(pg, *ids): pg.i += [{"source": "s_annee", "target": t, "type": "NoFilter"} for t in ids]
def larg(*parts, total=LG):
    tot = total - GAP * (len(parts) - 1); x = X0; r = []
    for p in parts: l = round(tot * p / sum(parts), 1); r.append((round(x, 1), l)); x += l + GAP
    return r

# Colonne régions pleine hauteur à droite : les 13 régions tiennent sans défilement
LD = 286; XD = X0 + LG - LD; LGG = LG - LD - GAP; HD = Y2 + H2 - Y1
# ---------- 1. Synthèse ----------
p1 = Page("synthese", "Synthèse")
socle(p1, "Message synthèse", [("Prime acquise", "M"), "Contrats actifs", "Résultat technique", "Ratio combiné", "S/P", "Taux de résiliation"])
(a, la), (b, lb) = larg(62, 38)
hist(p1, lignes(p1, "evol_rc", a, Y1, la, H1, MOIS, [("Ratio combiné", "Mensuel", "#A9BCD6", 1, False), ("Ratio combiné 12 mois", "12 mois glissants", BLEU, 3, False), ("Seuil d'équilibre", "Équilibre (100 %)", ROUGE, 1, True)],
     "Ratio combiné mensuel et glissant", "Tout l'historique, indépendant du filtre Année", debut=.6))
bas(p1, "res_canal", b, Y1, lb, H1, "Canal.Canal", "Résultat technique", "Résultat technique par canal", "En euros ; rouge = perte", fx="@Couleur résultat")
(a, la), (b, lb) = larg(42, 58)
lignes(p1, "prime_n1", a, Y2, la, H2, "Calendrier.Mois", [("Prime acquise", "Année sélectionnée", BLEU, 3, False), ("Prime acquise N-1", "Année précédente", "#8A97A8", 2, True)], "Prime acquise mensuelle", "Comparaison avec l'année précédente")
p1.add("tab_formule", "tableEx", b, Y2, lb, H2, {"Values": ["Formule.Formule", ("Contrats actifs", "Contrats"), ("Prime acquise", "Prime acquise"), ("Prime moyenne", "Prime moy."), ("S/P", "S/P"), ("Ratio de frais", "Frais"), ("Ratio combiné", "Ratio combiné"), ("Résultat technique", "Résultat")]},
       {**GR, "values": [P(backColorPrimary=coul("#FFFFFF"), backColorSecondary=coul("#FFFFFF"), fontColorPrimary=coul(ENCRE), fontColorSecondary=coul(ENCRE)), fondfx("Ratio combiné", "Fond ratio combiné")], "total": [P(totals=True)]}, "Rentabilité par formule", "Fond rouge : ratio combiné au-dessus de 100 %")

# ---------- 2. Commercial ----------
p2 = Page("commercial", "Commercial", "Performance commerciale")
socle(p2, "Message commercial", ["Devis émis", "Taux de transformation", "Affaires nouvelles", "Atteinte objectif", "Coût d'acquisition", "Solde net"])
(a, la), (b, lb) = larg(56, 44, total=LGG)
lignes(p2, "an_obj", a, Y1, la, H1, "Calendrier.Mois", [("Affaires nouvelles", "Réalisé", BLEU, 3, False), ("Objectif affaires nouvelles", "Objectif", "#8A97A8", 2, True)], "Affaires nouvelles et objectif", "Par mois ; l'objectif n'existe que par canal", debut=0)
bas(p2, "transfo_canal", b, Y1, lb, H1, "Canal.Canal", "Taux de transformation", "Taux de transformation par canal", "Devis transformés en contrats")
p2.add("transfo_trim", "lineChart", a, Y2, la, H2, {"Category": ["Calendrier.Début trimestre"], "Y": ["Taux de transformation"], "Series": ["Canal.Canal"]},
       {**axes(debut=0), **LEG, "lineStyles": [P(showMarker=False, strokeWidth=ent(2))]}, "Transformation trimestrielle par canal", "Tout l'historique", tri=("Calendrier.Début trimestre", "Ascending"))
hist(p2, "transfo_trim")
bas(p2, "cac_canal", b, Y2, lb, H2, "Canal.Canal", "Coût d'acquisition", "Coût d'acquisition par canal", "Euros par affaire nouvelle")
bas(p2, "an_region", XD, Y1, LD, HD, "Région.Région", "Affaires nouvelles", "Affaires nouvelles par région")

# ---------- 3. Rentabilité ----------
p3 = Page("rentabilite", "Rentabilité", "Rentabilité technique")
socle(p3, "Message rentabilité", ["Résultat technique", "Ratio combiné", "S/P", "Ratio de frais", "Prime moyenne", "Prime pure"])
(a, la), (b, lb) = larg(50, 50, total=LGG)
def pile(pg, id_, x, y, l, h, cat, titre, sous):
    pg.add(id_, "barChart", x, y, l, h, {"Category": [cat], "Y": [("S/P", "S/P"), ("Ratio de frais", "Frais")]}, {**axes(cache=True, debut=0, cat={"innerPadding": 35}), **LEG,
        "labels": [P(show=True, fontSize=10, color=coul("#FFFFFF"))], "totals": [P(show=True, fontSize=10, color=coul(ENCRE), bold=True)],
        "dataPoint": [P(m("S/P"), fill=coul(BLEU)), P(m("Ratio de frais"), fill=coul("#6B7788"))]}, titre, sous, tri=(cat, "Ascending"))
pile(p3, "rc_canal", a, Y1, la, H1, "Canal.Canal", "Ratio combiné par canal", "S/P + frais ; équilibre à 100 %")
matrice(p3, "rc_age_formule", b, Y1, lb, H1, "Conducteur.Tranche d'âge", "Formule.Formule", "Ratio combiné", "Fond ratio combiné", "Ratio combiné par âge et formule", "Rouge : déficitaire ; bleu : bénéficiaire", totcol=False)
pile(p3, "rc_energie", a, Y2, la, H2, "Énergie.Énergie", "Ratio combiné par motorisation", "S/P + frais ; équilibre à 100 %")
bas(p3, "res_region", XD, Y1, LD, HD, "Région.Région", "Résultat technique", "Résultat technique par région", "En milliers d'euros ; rouge = perte", unite=1000, prec=0, fx="@Couleur résultat")
bas(p3, "res_age", b, Y2, lb, H2, "Conducteur.Tranche d'âge", "Résultat technique", "Résultat technique par âge", "En euros ; rouge = perte", tri=False, fx="@Couleur résultat")

# ---------- 4. Sinistralité ----------
p4 = Page("sinistralite", "Sinistralité")
socle(p4, "Message sinistralité", ["Sinistres (nb)", "Fréquence", "Coût moyen", ("Charge sinistres", "M"), "Prime pure", "S/P"])
(a, la), (b, lb) = larg(55, 45, total=LGG)
lignes(p4, "freq_mois", a, Y1, la, H1, MOIS, [("Fréquence", "Mensuelle", "#A9BCD6", 1, False), ("Fréquence 12 mois", "12 mois glissants", BLEU, 3, False)], "Fréquence des sinistres", "Annualisée ; tout l'historique, indépendant du filtre Année")
hist(p4, "freq_mois")
bas(p4, "charge_nature", b, Y1, lb, H1, "Nature sinistre.Nature", "Charge sinistres", "Charge par nature de sinistre", "En euros")
p4.add("tab_nature", "tableEx", a, Y2, la, H2, {"Values": ["Nature sinistre.Nature", ("Fréquence", "Fréquence"), ("Coût moyen", "Coût moyen"), ("Coût moyen N-1", "Coût N-1")]},
       {**GR, "values": [P(backColorPrimary=coul("#FFFFFF"), backColorSecondary=coul("#FFFFFF"), fontColorPrimary=coul(ENCRE), fontColorSecondary=coul(ENCRE))], "total": [P(totals=True)]}, "Fréquence et coût par nature", "Coût moyen comparé à l'année précédente")
bas(p4, "freq_age", b, Y2, lb, H2, "Conducteur.Tranche d'âge", "Fréquence", "Fréquence par âge", "Sinistres par année-contrat", tri=False)
bas(p4, "freq_region", XD, Y1, LD, HD, "Région.Région", "Fréquence", "Fréquence par région")

# ---------- 5. Fidélisation ----------
p5 = Page("fidelisation", "Fidélisation")
socle(p5, "Message fidélisation", ["Taux de résiliation", "Résiliations (nb)", "Rétention à l'échéance", "Hausse tarifaire moyenne", "Prime moyenne", "Solde net"])
(a, la), (b, lb) = larg(42, 58)
bas(p5, "depart_hausse", a, Y1, la, H1, "Renouvellements.Tranche de hausse", "Départs à l'échéance", "Départs selon la hausse tarifaire", "Part des contrats non renouvelés à l'échéance", tri=False, typ="clusteredColumnChart")
matrice(p5, "depart_canal", b, Y1, lb, H1, "Canal.Canal", "Renouvellements.Tranche de hausse", "Départs à l'échéance", "Fond départs", "Départs par canal et tranche de hausse", "Plus le bleu est soutenu, plus les départs sont fréquents")
(a, la), (b, lb), (c, lc) = larg(42, 30, 28)
lignes(p5, "resil_mois", a, Y2, la, H2, "Calendrier.Mois", [("Taux de résiliation", "Année sélectionnée", BLEU, 3, False), ("Taux de résiliation N-1", "Année précédente", "#8A97A8", 2, True)], "Taux de résiliation mensuel", "Annualisé, comparé à l'année précédente", debut=0)
bas(p5, "motifs", b, Y2, lb, H2, "Résiliations.Motif", "Résiliations par motif", "Motifs de résiliation", "Nombre de contrats")
bas(p5, "resil_age", c, Y2, lc, H2, "Conducteur.Tranche d'âge", "Taux de résiliation", "Résiliation par âge", "Taux annualisé", tri=False)

PAGES = [p1, p2, p3, p4, p5]
for p in PAGES:
    w(D / "pages" / p.nom / "page.json", {"$schema": SCH + "definition/page/2.0.0/schema.json", "name": p.nom, "displayName": p.titre, "displayOption": "FitToPage", "height": 720, "width": 1280,
      "objects": {"background": [P(color=coul(FOND), transparency=0)]}, "visualInteractions": p.i})
    for v in p.v: w(D / "pages" / p.nom / "visuals" / v["name"] / "visual.json", v)
w(D / "pages/pages.json", {"$schema": SCH + "definition/pagesMetadata/1.0.0/schema.json", "pageOrder": [p.nom for p in PAGES], "activePageName": "synthese"})
w(D / "version.json", {"$schema": SCH + "definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
T = "PilotageTheme.json"
w(D / "report.json", {"$schema": SCH + "definition/report/3.0.0/schema.json", "themeCollection": {"customTheme": {"name": T, "reportVersionAtImport": {"visual": "2.0.0", "report": "3.0.0", "page": "2.0.0"}, "type": "RegisteredResources"}},
   "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": T, "path": T, "type": "CustomTheme"}]}],
   "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True, "useEnhancedTooltips": True}})
s = lambda c: {"solid": {"color": c}}
w(RP / "StaticResources/RegisteredResources" / T, {"name": "Pilotage Auto", "dataColors": [BLEU, SARCELLE, ORANGE, VIOLET, "#4C7A34", "#B0457B", "#6B7788", "#7A5B2E"], "foreground": ENCRE, "background": "#FFFFFF", "tableAccent": BLEU,
   "good": "#0B7A3B", "neutral": "#8A97A8", "bad": ROUGE, "textClasses": {"label": {"fontFace": POL, "fontSize": 10, "color": ENCRE}, "title": {"fontFace": POL, "fontSize": 12, "color": ENCRE}, "callout": {"fontFace": "Segoe UI Semibold", "fontSize": 22, "color": ENCRE}},
   "visualStyles": {"*": {"*": {"background": [{"show": True, "color": s("#FFFFFF"), "transparency": 0}], "border": [{"show": True, "color": s(FILET), "radius": 8}], "dropShadow": [{"show": False}],
     "title": [{"show": True, "fontSize": 12, "bold": True, "fontFamily": POL, "fontColor": s(ENCRE), "alignment": "left"}], "subTitle": [{"fontSize": 9, "fontColor": s(GRIS), "fontFamily": POL}],
     "padding": [{"top": 8, "bottom": 8, "left": 12, "right": 12}]}}}})
w(RP / "definition.pbir", {"$schema": SCH + "definitionProperties/2.0.0/schema.json", "version": "4.0", "datasetReference": {"byPath": {"path": "../PilotageAuto.SemanticModel"}}})
print(sum(len(p.v) for p in PAGES), "visuels sur", len(PAGES), "pages")
