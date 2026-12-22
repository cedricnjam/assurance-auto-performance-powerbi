"""Simule un portefeuille d'assurance auto en vente directe (France).
AUCUNE donnée réelle : toutes les hypothèses sont inventées et modifiables ci-dessous.
Usage : python generer_donnees.py [dossier_sortie]
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(2026)
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "donnees"
OUT.mkdir(parents=True, exist_ok=True)
MOIS = pd.date_range("2024-01-01", "2026-11-01", freq="MS")
FIN = pd.Timestamp("2026-11-30")

# ---------- Hypothèses (index 0 = clé 1) ----------
CANAUX = ["Site web", "Comparateur", "Téléphone", "Appli mobile"]
C_TRANSFO = np.array([.150, .085, .215, .175])      # devis -> contrat
C_COUT_AN = np.array([95, 150, 175, 60])            # coût d'acquisition par affaire nouvelle (€)
C_FREQ = np.array([1.00, 1.14, .96, .95])
C_PRIX = np.array([1.00, .95, 1.04, .99])
C_CHURN = np.array([1.00, 1.45, .80, .85])
FORMULES = ["Tiers", "Tiers étendu", "Tous risques"]
F_PRIME = np.array([335, 440, 660])
F_PART = np.array([.27, .28, .45])
AGES = ["18-24 ans", "25-34 ans", "35-49 ans", "50-64 ans", "65 ans et +"]
A_PART = np.array([.10, .24, .32, .23, .11])
A_FREQ = np.array([1.95, 1.22, .95, .80, .95])
A_PRIX = np.array([1.62, 1.18, .97, .86, .92])
A_CHURN = np.array([1.35, 1.25, 1.0, .8, .6])
ENERGIES = ["Essence", "Diesel", "Hybride", "Électrique"]
E_COUT = np.array([1.0, 1.0, 1.06, 1.30])
E_PRIX = np.array([1.0, .99, 1.03, 1.05])
REGIONS = [("Île-de-France", .21, 1.13, 1.10), ("Auvergne-Rh.-Alpes", .13, 1.0, 1.0),
           ("PACA", .095, 1.24, 1.12), ("Occitanie", .095, 1.05, 1.0),
           ("Nouvelle-Aquitaine", .09, .95, .97), ("Hauts-de-France", .09, 1.06, 1.02),
           ("Grand Est", .08, .98, .99), ("Pays de la Loire", .055, .86, .94),
           ("Normandie", .045, .92, .96), ("Bretagne", .045, .82, .93),
           ("Bourgogne-Fr.-C.", .035, .93, .96), ("Centre-Val de Loire", .03, .92, .96),
           ("Corse", .005, 1.15, 1.10)]
R_PART = np.array([r[1] for r in REGIONS]); R_PART /= R_PART.sum()
R_FREQ = np.array([r[2] for r in REGIONS]); R_PRIX = np.array([r[3] for r in REGIONS])
# nature : fréquence annuelle selon la formule, coût moyen 2024 (€), dispersion lognormale
NATURES = [("RC matérielle", [.050, .050, .050], 1850, .6), ("RC corporelle", [.0045, .0045, .0045], 15500, 1.0),
           ("Dommages tous accidents", [0, 0, .072], 2450, .6), ("Bris de glace", [0, .068, .078], 560, .35),
           ("Vol et incendie", [0, .008, .010], 7000, .55), ("Événements climatiques", [0, .012, .014], 2400, .6)]
INFLATION_SIN = {2024: 1.0, 2025: 1.045, 2026: 1.085}
HAUSSE_MOY = {2024: .045, 2025: .075, 2026: .055}
TARIF_AN = {2024: 1.0, 2025: 1.06, 2026: 1.105}
FRAIS_GESTION = .145
MOTIFS = ["Concurrence / prix", "Vente du véhicule", "Non-paiement", "Résiliation assureur", "Autre"]
SAISON_DEVIS = np.array([1.08, 1.0, 1.06, 1.0, .97, 1.02, .98, .82, 1.16, 1.05, .95, .88])

def choix(p, n): return rng.choice(len(p), n, p=p / p.sum())
def p_energie(annee):
    return {y: np.array(v) for y, v in {2023: (.44, .41, .10, .05), 2024: (.43, .36, .13, .08),
            2025: (.41, .31, .17, .11), 2026: (.39, .27, .20, .14)}.items()}[annee]
def tarif(d, annee, n):
    return (F_PRIME[d["f"]] * A_PRIX[d["a"]] * E_PRIX[d["e"]] * R_PRIX[d["r"]] * C_PRIX[d["c"]]
            * TARIF_AN[annee] * rng.lognormal(0, .16, n))

# ---------- Stock initial ----------
N0 = 21000
stock = {"c": choix(np.array([.42, .33, .20, .05]), N0), "f": choix(F_PART, N0), "a": choix(A_PART, N0),
         "e": choix(p_energie(2023), N0), "r": choix(R_PART, N0)}
stock["prime"] = tarif(stock, 2024, N0) * .97
stock["debut"] = -rng.geometric(1 / 26, N0).clip(1, 96)       # mois relatif à janvier 2024
P = pd.DataFrame(stock)

devis, sinistres, resil, renouv, portef = [], [], [], [], []
CLES = ["c", "f", "a", "e", "r"]

for m, mois in enumerate(MOIS):
    an, nj = mois.year, mois.days_in_month
    # --- Devis et souscriptions
    n = int(4300 * (1 + .006 * m) * SAISON_DEVIS[mois.month - 1] * rng.normal(1, .025))
    pc = np.array([.38 - .0015 * m, .40, .15 - .0015 * m, .07 + .003 * m])
    d = {"c": choix(pc, n), "f": choix(F_PART, n), "a": choix(A_PART * [1.35, 1.2, 1, .8, .6], n),
         "e": choix(p_energie(an), n), "r": choix(R_PART, n)}
    d["prime"] = tarif(d, an, n)
    attendu = F_PRIME[d["f"]] * A_PRIX[d["a"]] * R_PRIX[d["r"]] * TARIF_AN[an]
    pt = C_TRANSFO[d["c"]] * (d["prime"] / attendu) ** -1.6 * np.array([.82, .95, 1.05, 1.1, 1.05])[d["a"]]
    pt *= 1 + .004 * m * (d["c"] == 3)                        # l'appli progresse
    if an == 2026 and mois.month >= 4: pt = np.where(d["c"] == 1, pt * .86, pt)  # concurrence accrue
    D = pd.DataFrame(d); D["souscrit"] = (rng.random(n) < pt).astype(int)
    D["date"] = mois + pd.to_timedelta(rng.integers(0, nj, n), "D")
    devis.append(D)
    # --- Renouvellements à l'échéance annuelle
    anc = m - P["debut"].to_numpy()
    ech = (anc > 0) & (anc % 12 == 0)
    hausse = np.where(ech, rng.normal(HAUSSE_MOY[an], .04, len(P)).clip(-.05, .22), 0)
    p_ech = np.where(ech, (.055 + 1.05 * np.clip(hausse, 0, None) + 5 * np.clip(hausse - .08, 0, None) ** 1.5)
                     * C_CHURN[P["c"]] * A_CHURN[P["a"]], 0).clip(0, .9)
    part_ech = rng.random(len(P)) < p_ech
    p_hors = .0055 * C_CHURN[P["c"]] * A_CHURN[P["a"]] * np.where(anc >= 12, 1.15, .55)
    part_hors = ~part_ech & (rng.random(len(P)) < p_hors)
    R = P.loc[ech, CLES].copy(); R["hausse"] = hausse[ech].round(4); R["resilie"] = part_ech[ech].astype(int)
    R["mois"] = mois; renouv.append(R)
    P["prime"] *= 1 + np.where(part_ech, 0, hausse)
    # --- Portefeuille : exposition au prorata
    part = part_ech | part_hors
    new = D.loc[D.souscrit == 1, CLES + ["prime"]].assign(debut=m)
    A = pd.concat([P, new], ignore_index=True)
    sorti = np.r_[part, np.zeros(len(new), bool)]
    A["expo"] = np.where(np.r_[np.zeros(len(P), bool), np.ones(len(new), bool)] | sorti, .5, 1) / 12
    A["prime_acquise"] = A["prime"] * A["expo"]
    A["an"] = np.r_[np.zeros(len(P), int), np.ones(len(new), int)]
    A["fin"] = (~sorti).astype(int); A["res"] = sorti.astype(int)
    A["acq"] = A["an"] * C_COUT_AN[A["c"]] * (1.03 ** (an - 2024))
    g = A.groupby(CLES, as_index=False).agg(contrats=("fin", "sum"), an=("an", "sum"), res=("res", "sum"),
            expo=("expo", "sum"), prime=("prime_acquise", "sum"), acq=("acq", "sum"))
    g["mois"] = mois; portef.append(g)
    # --- Résiliations
    X = A.loc[sorti, CLES + ["debut"]].copy()
    X["anciennete_mois"] = m - X.pop("debut")
    ech_x = part_ech[np.flatnonzero(part)]
    X["motif"] = np.where(ech_x, choix(np.array([.78, .07, .04, .06, .05]), len(X)),
                          choix(np.array([.38, .30, .15, .07, .10]), len(X)))
    X["date"] = mois + pd.to_timedelta(rng.integers(0, nj, len(X)), "D"); resil.append(X)
    # --- Sinistres
    jeune_contrat = np.where(m - A["debut"] < 12, 1.12, 1.0)
    base = A["expo"].to_numpy() * A_FREQ[A["a"]] * R_FREQ[A["r"]] * C_FREQ[A["c"]] * jeune_contrat
    for k, (nom, fr, cout, sig) in enumerate(NATURES):
        s = 1.0
        if nom == "Événements climatiques": s = {5: 1.6, 6: 3.2, 7: 2.2, 8: 1.4}.get(mois.month, .45) * (1.35 if an == 2025 else 1)
        elif nom in ("RC matérielle", "Dommages tous accidents"): s = {1: 1.12, 11: 1.12, 12: 1.15, 8: .85}.get(mois.month, .98)
        nb = rng.poisson(base * np.array(fr)[A["f"]] * s)
        idx = np.repeat(np.arange(len(A)), nb)
        if not len(idx): continue
        Z = A.loc[idx, CLES].copy(); q = len(Z); Z["n"] = k
        ch = 1.06 * cout * INFLATION_SIN[an] * E_COUT[Z["e"]] * rng.lognormal(-sig**2 / 2, sig, q)
        Z["charge"] = np.minimum(ch, 150000).round(2)
        Z["date"] = mois + pd.to_timedelta(rng.integers(0, nj, q), "D"); sinistres.append(Z)
    P = A.loc[~sorti, CLES + ["prime", "debut"]].reset_index(drop=True)

# ---------- Exports ----------
NOMS = {"c": "id_canal", "f": "id_formule", "a": "id_age", "e": "id_energie", "r": "id_region"}
def finir(L):
    T = pd.concat(L, ignore_index=True)
    T[CLES] += 1
    return T.rename(columns=NOMS)
def ecrire(T, nom):
    T.to_csv(OUT / f"{nom}.csv", index=False, encoding="utf-8", date_format="%Y-%m-%d", lineterminator="\n")
    print(f"{nom:24s}{len(T):>9,d} lignes")
K = list(NOMS.values())
T = finir(devis).sort_values("date"); T["prime"] = T.prime.round(2)
ecrire(T.rename(columns={"prime": "prime_proposee"})[["date", *K, "prime_proposee", "souscrit"]], "fait_devis")
T = finir(portef); T["gestion"] = (T.prime * FRAIS_GESTION).round(2)
T[["prime", "acq"]] = T[["prime", "acq"]].round(2); T["expo"] = T.expo.round(5)
ecrire(T.rename(columns={"contrats": "contrats_fin_mois", "an": "affaires_nouvelles", "res": "resiliations", "expo": "exposition",
       "prime": "prime_acquise", "acq": "frais_acquisition", "gestion": "frais_gestion"})
       [["mois", *K, "contrats_fin_mois", "affaires_nouvelles", "resiliations", "exposition", "prime_acquise", "frais_acquisition", "frais_gestion"]], "fait_portefeuille")
PF = T
T = finir(sinistres).sort_values("date").reset_index(drop=True); T["n"] += 1
age_j = (FIN - T.date).dt.days
delai = np.array([120, 700, 75, 20, 90, 100])[T.n - 1]
regle = (1 - np.exp(-(age_j + 5) / delai * 1.6)) * rng.uniform(.85, 1, len(T)); regle = np.where(regle > .9, 1, regle)
T["regle"] = (T.charge * regle).round(2); T["provision"] = (T.charge - T.regle).round(2)
T["statut"] = np.where(T.provision < .01, "Clos", "En cours"); T.insert(0, "id_sinistre", np.arange(1, len(T) + 1))
ecrire(T.rename(columns={"n": "id_nature", "regle": "montant_regle"})[["id_sinistre", "date", *K, "id_nature", "montant_regle", "provision", "charge", "statut"]], "fait_sinistres")
SI = T
T = finir(resil).sort_values("date"); T["motif"] = np.array(MOTIFS)[T.motif]
ecrire(T[["date", *K, "anciennete_mois", "motif"]], "fait_resiliations")
T = finir(renouv)
ecrire(T.rename(columns={"hausse": "hausse_tarif"})[["mois", *K, "hausse_tarif", "resilie"]], "fait_renouvellements")
O = PF.groupby(["mois", "id_canal"], as_index=False).an.sum()
lisse = O.groupby("id_canal").an.transform(lambda s: s.rolling(6, min_periods=1, center=True).mean())
O["objectif_affaires_nouvelles"] = (lisse * O.id_canal.map({1: 1.0, 2: 1.05, 3: 1.0, 4: .97}) * 1.01).round().astype(int)
ecrire(O.drop(columns="an"), "fait_objectifs")
def dim(nom, cle, lib, vals): ecrire(pd.DataFrame({cle: range(1, len(vals) + 1), lib: vals}), nom)
dim("dim_canal", "id_canal", "canal", CANAUX); dim("dim_formule", "id_formule", "formule", FORMULES)
dim("dim_age", "id_age", "tranche_age", AGES); dim("dim_energie", "id_energie", "energie", ENERGIES)
dim("dim_region", "id_region", "region", [r[0] for r in REGIONS]); dim("dim_nature", "id_nature", "nature", [x[0] for x in NATURES])

# ---------- Contrôle ----------
def bilan(p, s, by):
    a = p.groupby(by).agg(prime=("prime", "sum"), acq=("acq", "sum"), g=("gestion", "sum"), expo=("expo", "sum"), an=("an", "sum"), res=("res", "sum"))
    a["sin"] = s.groupby(by).charge.sum(); a["nb"] = s.groupby(by).size()
    return pd.DataFrame({"prime_k": a.prime / 1e3, "S/P": a.sin / a.prime, "frais": (a.acq + a.g) / a.prime,
        "RC": (a.sin + a.acq + a.g) / a.prime, "freq": a.nb / a.expo, "cout": a.sin / a.nb, "resil": a.res / a.expo, "an": a.an}).round(3)
PF["annee"] = PF.mois.dt.year; SI["annee"] = SI.date.dt.year
for by in ["annee", "id_canal", "id_formule", "id_age", "id_energie", "id_region"]: print(bilan(PF, SI, by), "\n")
print(PF.groupby("mois").contrats.sum().iloc[[0, 11, 23, 34]])
