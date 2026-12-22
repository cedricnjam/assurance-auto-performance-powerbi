"""Écrit le modèle sémantique Power BI (TMDL) : tables, relations, mesures DAX."""
import json, shutil
from pathlib import Path
R = Path(__file__).resolve().parent.parent
SM = R / "PilotageAuto.SemanticModel"; D = SM / "definition"
shutil.rmtree(D, ignore_errors=True); (D / "tables").mkdir(parents=True)
def w(p, t): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, encoding="utf-8", newline="\n")
q = lambda n: "'" + n.replace("'", "''") + "'"

w(R / "PilotageAuto.pbip", json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
  "version": "1.0", "artifacts": [{"report": {"path": "PilotageAuto.Report"}}], "settings": {"enableAutoRecovery": True}}, indent=2))
w(SM / "definition.pbism", json.dumps({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}}, indent=2))
w(D / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
w(D / "expressions.tmdl", f'expression DossierDonnees = "{R / "donnees"}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n\n\tannotation PBI_ResultType = Text\n')

MT = {"int64": "Int64.Type", "double": "type number", "dateTime": "type date", "string": "type text"}
def col(nom, typ, fmt=None, tri=None, cache=False, cle=False):
    s = f"\tcolumn {q(nom)}\n\t\tdataType: {typ}\n"
    if cle: s += "\t\tisKey\n"
    if cache: s += "\t\tisHidden\n"
    if fmt: s += f"\t\tformatString: {fmt}\n"
    s += f"\t\tsummarizeBy: none\n\t\tsourceColumn: {nom}\n"
    if tri: s += f"\t\tsortByColumn: {q(tri)}\n"
    return s + "\n"
def part(nom, m): return f"\tpartition {q(nom)} = m\n\t\tmode: import\n\t\tsource =\n" + "".join("\t\t\t\t" + l + "\n" for l in m.strip("\n").split("\n")) + "\n"
def table(nom, csv, cols, extra="", extra_cols=""):
    """cols : (colonne csv, nom affiché, type, format, tri, caché)"""
    types = ", ".join(f'{{"{c[0]}", {MT[c[2]]}}}' for c in cols)
    ren = ", ".join(f'{{"{c[0]}", "{c[1]}"}}' for c in cols if c[0] != c[1])
    m = f'''let
    Source = Csv.Document(File.Contents(DossierDonnees & "\\{csv}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Types = Table.TransformColumnTypes(Entetes, {{{types}}}, "en-US"),
    Renomme = Table.RenameColumns(Types, {{{ren}}}){extra}
in
    {"Final" if extra else "Renomme"}'''
    w(D / "tables" / f"{nom}.tmdl", f"table {q(nom)}\n\n" + "".join(col(c[1], c[2], c[3], c[4], c[5]) for c in cols) + extra_cols + part(nom, m))

# ---------- Dimensions ----------
def dim(nom, csv, cle, src, lib): table(nom, csv, [(cle, cle, "int64", "0", None, True), (src, lib, "string", None, cle, False)])
dim("Canal", "dim_canal", "id_canal", "canal", "Canal"); dim("Formule", "dim_formule", "id_formule", "formule", "Formule")
dim("Conducteur", "dim_age", "id_age", "tranche_age", "Tranche d'âge"); dim("Énergie", "dim_energie", "id_energie", "energie", "Énergie")
dim("Région", "dim_region", "id_region", "region", "Région"); dim("Nature sinistre", "dim_nature", "id_nature", "nature", "Nature")
cal = '''let
    Debut = #date(2024, 1, 1),
    Fin = #date(2026, 11, 30),
    Liste = List.Dates(Debut, Duration.Days(Fin - Debut) + 1, #duration(1, 0, 0, 0)),
    T0 = Table.FromList(Liste, Splitter.SplitByNothing(), type table [Date = date]),
    T1 = Table.AddColumn(T0, "Année", each Date.Year([Date]), Int64.Type),
    T2 = Table.AddColumn(T1, "Trimestre", each "T" & Text.From(Date.QuarterOfYear([Date])), type text),
    T3 = Table.AddColumn(T2, "MoisNum", each Date.Month([Date]), Int64.Type),
    T4 = Table.AddColumn(T3, "Mois", each {"janv.","févr.","mars","avr.","mai","juin","juil.","août","sept.","oct.","nov.","déc."}{Date.Month([Date]) - 1}, type text),
    T5 = Table.AddColumn(T4, "Début mois", each Date.StartOfMonth([Date]), type date),
    T6 = Table.AddColumn(T5, "Début trimestre", each Date.StartOfQuarter([Date]), type date)
in
    T6'''
w(D / "tables/Calendrier.tmdl", "table Calendrier\n\tdataCategory: Time\n\n" + col("Date", "dateTime", "dd/mm/yyyy", cle=True) + col("Année", "int64", "0")
  + col("Trimestre", "string") + col("MoisNum", "int64", "0", cache=True) + col("Mois", "string", tri="MoisNum") + col("Début mois", "dateTime", "mmm yyyy")
  + col("Début trimestre", "dateTime", "mmm yyyy") + part("Calendrier", cal))

# ---------- Faits ----------
CLES = [(k, k, "int64", "0", None, True) for k in ("id_canal", "id_formule", "id_age", "id_energie", "id_region")]
n = lambda c, a, t="double", f="#,0": (c, a, t, f, None, True)
table("Devis", "fait_devis", [n("date", "Date devis", "dateTime", "dd/mm/yyyy"), *CLES, n("prime_proposee", "Prime proposée"), n("souscrit", "Souscrit", "int64")])
table("Portefeuille", "fait_portefeuille", [n("mois", "Mois", "dateTime", "dd/mm/yyyy"), *CLES, n("contrats_fin_mois", "Contrats fin de mois", "int64"),
      n("affaires_nouvelles", "Nb affaires nouvelles", "int64"), n("resiliations", "Nb résiliations", "int64"), n("exposition", "Exposition"),
      n("prime_acquise", "Montant prime acquise"), n("frais_acquisition", "Frais d'acquisition"), n("frais_gestion", "Frais de gestion")])
table("Sinistres", "fait_sinistres", [n("id_sinistre", "id_sinistre", "int64", "0"), n("date", "Date survenance", "dateTime", "dd/mm/yyyy"), *CLES, n("id_nature", "id_nature", "int64", "0"),
      n("montant_regle", "Montant réglé"), n("provision", "Provision"), n("charge", "Charge"), n("statut", "Statut", "string", None)])
table("Résiliations", "fait_resiliations", [n("date", "Date résiliation", "dateTime", "dd/mm/yyyy"), *CLES, n("anciennete_mois", "Ancienneté (mois)", "int64"), ("motif", "Motif", "string", None, None, False)])
table("Renouvellements", "fait_renouvellements", [n("mois", "Mois échéance", "dateTime", "dd/mm/yyyy"), *CLES, n("hausse_tarif", "Hausse tarif", "double", "0.0%"), n("resilie", "Résilié", "int64")],
      extra=''',
    Ordre = Table.AddColumn(Renomme, "Ordre tranche", each if [Hausse tarif] < 0.02 then 1 else if [Hausse tarif] < 0.05 then 2 else if [Hausse tarif] < 0.08 then 3 else if [Hausse tarif] < 0.12 then 4 else 5, Int64.Type),
    Final = Table.AddColumn(Ordre, "Tranche de hausse", each {"moins de 2 %", "2 à 5 %", "5 à 8 %", "8 à 12 %", "12 % et plus"}{[Ordre tranche] - 1}, type text)''',
      extra_cols=col("Ordre tranche", "int64", "0", cache=True) + col("Tranche de hausse", "string", tri="Ordre tranche"))
table("Objectifs", "fait_objectifs", [n("mois", "Mois", "dateTime", "dd/mm/yyyy"), CLES[0], n("objectif_affaires_nouvelles", "Objectif", "int64")])

DATES = {"Devis": "Date devis", "Portefeuille": "Mois", "Sinistres": "Date survenance", "Résiliations": "Date résiliation", "Renouvellements": "Mois échéance", "Objectifs": "Mois"}
i = 0; rel = ""
def lien(f, fc, d, dc):
    global rel, i
    i += 1; rel += f"relationship rel{i:02d}\n\tfromColumn: {q(f)}.{q(fc)}\n\ttoColumn: {q(d)}.{q(dc)}\n\n"
for f, c in DATES.items():
    lien(f, c, "Calendrier", "Date"); lien(f, "id_canal", "Canal", "id_canal")
    if f != "Objectifs":
        for k, d in (("id_formule", "Formule"), ("id_age", "Conducteur"), ("id_energie", "Énergie"), ("id_region", "Région")): lien(f, k, d, k)
lien("Sinistres", "id_nature", "Nature sinistre", "id_nature")
w(D / "relationships.tmdl", rel)

# ---------- Mesures ----------
M = []   # (nom, dax, format, dossier, description)
EUR, NB, PCT, EUR2 = '#,0 "€"', "#,0", "0.0%", '#,0 "€"'
def m(nom, dax, fmt, dos, desc=""): M.append((nom, dax.strip("\n"), fmt, dos, desc))
V, T, S, F = "1 Commercial", "2 Rentabilité", "3 Sinistralité", "4 Fidélisation"
m("Prime acquise", "SUM ( Portefeuille[Montant prime acquise] )", EUR, T, "Part de la prime correspondant à la période de garantie écoulée")
m("Contrats actifs", "VAR DernierMois = MAX ( Calendrier[Début mois] )\nRETURN\n    CALCULATE ( SUM ( Portefeuille[Contrats fin de mois] ), Calendrier[Début mois] = DernierMois )", NB, V, "Contrats en portefeuille à la fin du dernier mois de la période")
m("Exposition", "SUM ( Portefeuille[Exposition] )", NB, S, "Nombre d'années-contrat")
m("Devis émis", "COUNTROWS ( Devis )", NB, V)
m("Affaires nouvelles", "SUM ( Portefeuille[Nb affaires nouvelles] )", NB, V)
m("Taux de transformation", "DIVIDE ( SUM ( Devis[Souscrit] ), [Devis émis] )", PCT, V, "Devis transformés en contrats / devis émis")
m("Objectif affaires nouvelles", "IF (\n    NOT ( ISCROSSFILTERED ( Formule ) || ISCROSSFILTERED ( Conducteur ) || ISCROSSFILTERED ( 'Énergie' ) || ISCROSSFILTERED ( 'Région' ) ),\n    SUM ( Objectifs[Objectif] )\n)", NB, V, "Défini par mois et par canal uniquement : vide si un autre axe est filtré")
m("Atteinte objectif", "DIVIDE ( [Affaires nouvelles], [Objectif affaires nouvelles] )", PCT, V)
m("Frais d'acquisition", "SUM ( Portefeuille[Frais d'acquisition] )", EUR, V)
m("Coût d'acquisition", "DIVIDE ( [Frais d'acquisition], [Affaires nouvelles] )", EUR, V, "Frais d'acquisition par affaire nouvelle")
m("Résiliations (nb)", "SUM ( Portefeuille[Nb résiliations] )", NB, F)
m("Solde net", "[Affaires nouvelles] - [Résiliations (nb)]", "+#,0;-#,0;0", V, "Affaires nouvelles moins résiliations")
m("Taux de résiliation", "DIVIDE ( [Résiliations (nb)], [Exposition] )", PCT, F, "Annualisé : résiliations / années-contrat")
m("Prime moyenne", "DIVIDE ( [Prime acquise], [Exposition] )", EUR, T, "Prime annuelle moyenne par contrat")
m("Frais", "[Frais d'acquisition] + SUM ( Portefeuille[Frais de gestion] )", EUR, T)
m("Charge sinistres", "SUM ( Sinistres[Charge] )", EUR, S, "Montants réglés + provisions")
m("Provisions", "SUM ( Sinistres[Provision] )", EUR, S)
m("Sinistres (nb)", "COUNTROWS ( Sinistres )", NB, S)
m("Fréquence", "DIVIDE ( [Sinistres (nb)], [Exposition] )", PCT, S, "Sinistres / années-contrat")
m("Coût moyen", "DIVIDE ( [Charge sinistres], [Sinistres (nb)] )", EUR, S)
m("Prime pure", "DIVIDE ( [Charge sinistres], [Exposition] )", EUR, S, "Fréquence × coût moyen")
m("S/P", "DIVIDE ( [Charge sinistres], [Prime acquise] )", PCT, T, "Charge sinistres / prime acquise")
m("Ratio de frais", "DIVIDE ( [Frais], [Prime acquise] )", PCT, T)
m("Ratio combiné", "[S/P] + [Ratio de frais]", PCT, T, "En dessous de 100 %, l'activité technique est bénéficiaire (avant réassurance et produits financiers)")
m("Résultat technique", "[Prime acquise] - [Charge sinistres] - [Frais]", EUR, T)
m("Ratio combiné 12 mois", "VAR Fin = MAX ( Calendrier[Date] )\nRETURN\n    IF (\n        Fin >= DATE ( 2024, 12, 1 ),\n        CALCULATE ( [Ratio combiné], DATESINPERIOD ( Calendrier[Date], Fin, -12, MONTH ) )\n    )", PCT, T, "Ratio combiné glissant : lisse la saisonnalité et les gros sinistres")
m("Seuil d'équilibre", "1", "0%", T)
m("Fréquence 12 mois", "VAR Fin = MAX ( Calendrier[Date] )\nRETURN\n    IF (\n        Fin >= DATE ( 2024, 12, 1 ),\n        CALCULATE ( [Fréquence], DATESINPERIOD ( Calendrier[Date], Fin, -12, MONTH ) )\n    )", PCT, S)
m("Contrats à l'échéance", "COUNTROWS ( Renouvellements )", NB, F)
m("Départs à l'échéance", "DIVIDE ( SUM ( Renouvellements[Résilié] ), [Contrats à l'échéance] )", PCT, F, "Part des contrats arrivés à échéance et non renouvelés")
m("Rétention à l'échéance", "1 - [Départs à l'échéance]", PCT, F)
m("Hausse tarifaire moyenne", "AVERAGE ( Renouvellements[Hausse tarif] )", PCT, F)
m("Résiliations par motif", "COUNTROWS ( 'Résiliations' )", NB, F)
# N-1, écart affiché et couleur ; sens : 1 = hausse favorable, -1 = hausse défavorable, 0 = neutre
KPI = [("Prime acquise", "%", 1), ("Contrats actifs", "%", 1), ("Résultat technique", "k", 1), ("Ratio combiné", "pt", -1), ("S/P", "pt", -1), ("Taux de résiliation", "pt", -1),
       ("Devis émis", "%", 1), ("Taux de transformation", "pt", 1), ("Affaires nouvelles", "%", 1), ("Coût d'acquisition", "%", -1), ("Solde net", "n", 1), ("Atteinte objectif", "pt", 1),
       ("Ratio de frais", "pt", -1), ("Prime moyenne", "%", 0), ("Prime pure", "%", -1), ("Sinistres (nb)", "%", -1), ("Fréquence", "pt", -1), ("Coût moyen", "%", -1),
       ("Charge sinistres", "%", -1), ("Provisions", "%", 0), ("Résiliations (nb)", "%", -1), ("Rétention à l'échéance", "pt", 1), ("Hausse tarifaire moyenne", "pt", 0)]
FMT = {x[0]: x[2] for x in M}
for k, u, sens in KPI:
    m(f"{k} N-1", f"CALCULATE ( [{k}], SAMEPERIODLASTYEAR ( Calendrier[Date] ) )", FMT[k], "5 Comparaison N-1")
    val = {"%": 'FORMAT ( ABS ( DIVIDE ( Ecart, ABS ( Prec ) ) ), "0.0%" )', "pt": 'FORMAT ( ABS ( Ecart ) * 100, "0.0" ) & " pt"',
           "k": 'FORMAT ( ABS ( Ecart ) / 1000, "#,0" ) & " k€"', "n": 'FORMAT ( ABS ( Ecart ), "#,0" )'}[u]
    m(f"Écart {k}", f'VAR Prec = [{k} N-1]\nVAR Ecart = [{k}] - Prec\nRETURN\n    IF ( ISBLANK ( Prec ), "pas de N-1", IF ( Ecart >= 0, "▲ ", "▼ " ) & {val} & " vs N-1" )', None, "6 Affichage")
    c = '"#5B6775"' if not sens else f'VAR Prec = [{k} N-1]\nVAR Ecart = ( [{k}] - Prec ) * {sens}\nRETURN\n    IF ( ISBLANK ( Prec ) || Ecart = 0, "#5B6775", IF ( Ecart > 0, "#0B7A3B", "#C0322B" ) )'
    m(f"Couleur {k}", c, None, "6 Affichage")
m("Fond ratio combiné", 'VAR x = [Ratio combiné]\nRETURN\n    SWITCH ( TRUE (), ISBLANK ( x ), "#FFFFFF", x >= 1.1, "#F2B8B5", x >= 1, "#FADEDC", x >= 0.95, "#F1F3F5", x >= 0.85, "#D6E4F7", "#AECBEF" )', None, "6 Affichage", "Rouge : déficitaire ; bleu : bénéficiaire")
m("Fond départs", 'VAR x = [Départs à l\'échéance]\nRETURN\n    SWITCH ( TRUE (), ISBLANK ( x ), "#FFFFFF", x >= 0.3, "#84B0E8", x >= 0.2, "#AECBEF", x >= 0.12, "#D6E4F7", "#F1F6FD" )', None, "6 Affichage")
m("Couleur résultat", 'IF ( [Résultat technique] >= 0, "#1F5FBF", "#C0322B" )', None, "6 Affichage")
P = "7 Messages clés"
def pire(t, c, me, sens="DESC"): return f"MAXX ( TOPN ( 1, VALUES ( {q(t)}[{c}] ), [{me}], {sens} ), {q(t)}[{c}] )"
m("Message synthèse", f'''VAR Pire = {pire("Canal","Canal","Ratio combiné")}
VAR RcPire = MAXX ( VALUES ( Canal[Canal] ), [Ratio combiné] )
RETURN
    "Ratio combiné de " & FORMAT ( [Ratio combiné], "0.0%" ) & IF ( [Ratio combiné] < 1, " : le portefeuille est bénéficiaire. ", " : le portefeuille est déficitaire. " )
        & "Canal le moins rentable : " & Pire & " (" & FORMAT ( RcPire, "0.0%" ) & ")."''', None, P)
m("Message commercial", f'''VAR Mieux = {pire("Canal","Canal","Taux de transformation")}
VAR Moins = {pire("Canal","Canal","Taux de transformation","ASC")}
RETURN
    "Meilleure transformation : " & Mieux & " (" & FORMAT ( MAXX ( VALUES ( Canal[Canal] ), [Taux de transformation] ), "0.0%" ) & "). Plus faible : "
        & Moins & " (" & FORMAT ( MINX ( VALUES ( Canal[Canal] ), [Taux de transformation] ), "0.0%" ) & "), pour un coût d'acquisition moyen de "
        & FORMAT ( [Coût d'acquisition], "0" ) & " €."''', None, P)
m("Message rentabilité", f'''VAR PireF = {pire("Formule","Formule","Ratio combiné")}
VAR PireE = {pire("Énergie","Énergie","Ratio combiné")}
RETURN
    "Formule la moins rentable : " & PireF & " (ratio combiné " & FORMAT ( MAXX ( VALUES ( Formule[Formule] ), [Ratio combiné] ), "0.0%" )
        & "). Motorisation la moins rentable : " & PireE & " (" & FORMAT ( MAXX ( VALUES ( 'Énergie'[Énergie] ), [Ratio combiné] ), "0.0%" ) & ")."''', None, P)
m("Message sinistralité", f'''VAR N1 = {pire("Nature sinistre","Nature","Charge sinistres")}
VAR Part = DIVIDE ( MAXX ( VALUES ( 'Nature sinistre'[Nature] ), [Charge sinistres] ), [Charge sinistres] )
RETURN
    "Premier poste de charge : " & N1 & " (" & FORMAT ( Part, "0%" ) & " du total). Fréquence de " & FORMAT ( [Fréquence], "0.0%" )
        & " pour un coût moyen de " & FORMAT ( [Coût moyen], "#,0" ) & " €."''', None, P)
m("Message fidélisation", '''VAR Forte = CALCULATE ( [Départs à l'échéance], Renouvellements[Ordre tranche] >= 4 )
VAR Faible = CALCULATE ( [Départs à l'échéance], Renouvellements[Ordre tranche] <= 2 )
RETURN
    "Au-delà de 8 % de hausse, " & FORMAT ( Forte, "0.0%" ) & " des clients partent à l'échéance, contre " & FORMAT ( Faible, "0.0%" ) & " en dessous de 5 %."''', None, P)

t = "table _Mesures\n\n"
for nom, dax, fmt, dos, desc in M:
    if desc: t += f"\t/// {desc}\n"
    t += f"\tmeasure {q(nom)} =\n" + "".join("\t\t\t" + l + "\n" for l in dax.split("\n"))
    if fmt: t += f"\t\tformatString: {fmt}\n"
    t += f"\t\tdisplayFolder: {dos}\n\n"
t += "\tcolumn Vide\n\t\tdataType: string\n\t\tisHidden\n\t\tsummarizeBy: none\n\t\tsourceColumn: Vide\n\n" + part("_Mesures", 'let\n    Source = #table(type table [Vide = text], {})\nin\n    Source')
w(D / "tables/_Mesures.tmdl", t)
noms = ["_Mesures", "Calendrier", "Canal", "Formule", "Conducteur", "Énergie", "Région", "Nature sinistre", "Portefeuille", "Devis", "Sinistres", "Résiliations", "Renouvellements", "Objectifs"]
w(D / "model.tmdl", "model Model\n\tculture: fr-FR\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: fr-FR\n\n\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n"
  + "".join(f"ref table {q(x)}\n" for x in noms))
print(len(M), "mesures")
