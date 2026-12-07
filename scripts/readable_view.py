"""Print the GDELT columns we can actually use, in a human-readable form."""
import sys
import pandas as pd

DATA = sys.argv[1] if len(sys.argv) > 1 else "FinalProject/data/gdelt_sample"
STAMP = "20261102223000"

EVENT_COLS = [
    "GLOBALEVENTID", "SQLDATE", "MonthYear", "Year", "FractionDate",
    "Actor1Code", "Actor1Name", "Actor1CountryCode", "Actor1KnownGroupCode", "Actor1EthnicCode",
    "Actor1Religion1Code", "Actor1Religion2Code", "Actor1Type1Code", "Actor1Type2Code", "Actor1Type3Code",
    "Actor2Code", "Actor2Name", "Actor2CountryCode", "Actor2KnownGroupCode", "Actor2EthnicCode",
    "Actor2Religion1Code", "Actor2Religion2Code", "Actor2Type1Code", "Actor2Type2Code", "Actor2Type3Code",
    "IsRootEvent", "EventCode", "EventBaseCode", "EventRootCode", "QuadClass",
    "GoldsteinScale", "NumMentions", "NumSources", "NumArticles", "AvgTone",
    "Actor1Geo_Type", "Actor1Geo_FullName", "Actor1Geo_CountryCode", "Actor1Geo_ADM1Code", "Actor1Geo_ADM2Code",
    "Actor1Geo_Lat", "Actor1Geo_Long", "Actor1Geo_FeatureID",
    "Actor2Geo_Type", "Actor2Geo_FullName", "Actor2Geo_CountryCode", "Actor2Geo_ADM1Code", "Actor2Geo_ADM2Code",
    "Actor2Geo_Lat", "Actor2Geo_Long", "Actor2Geo_FeatureID",
    "ActionGeo_Type", "ActionGeo_FullName", "ActionGeo_CountryCode", "ActionGeo_ADM1Code", "ActionGeo_ADM2Code",
    "ActionGeo_Lat", "ActionGeo_Long", "ActionGeo_FeatureID", "DATEADDED", "SOURCEURL",
]
QUAD = {"1": "verbal cooperation", "2": "material cooperation", "3": "verbal conflict", "4": "material conflict"}
ROOT = {"01": "make statement", "02": "appeal", "03": "intend to cooperate", "04": "consult",
        "05": "diplomatic cooperation", "06": "material cooperation", "07": "provide aid",
        "08": "yield", "09": "investigate", "10": "demand", "11": "disapprove", "12": "reject",
        "13": "threaten", "14": "protest", "15": "exhibit force", "16": "reduce relations",
        "17": "coerce", "18": "assault", "19": "fight", "20": "mass violence"}

ev = pd.read_csv(f"{DATA}/{STAMP}.export.CSV", sep="\t", header=None, names=EVENT_COLS,
                 dtype=str, encoding="latin-1", quoting=3)
for c in ["GoldsteinScale", "AvgTone", "NumArticles"]:
    ev[c] = ev[c].astype(float)
ev["action"] = ev["EventRootCode"].map(ROOT)
ev["quad"] = ev["QuadClass"].map(QUAD)

print(f"EVENTS: {len(ev)} rows x {ev.shape[1] - 2} columns")
print("\nevent type counts (QuadClass):")
print(ev["quad"].value_counts().to_string())
print("\ntop actions (EventRootCode):")
print(ev["action"].value_counts().head(8).to_string())

pd.set_option("display.width", 220)
pd.set_option("display.max_colwidth", 60)
show = ["Actor1Name", "action", "Actor2Name", "quad", "GoldsteinScale", "AvgTone", "NumArticles", "ActionGeo_CountryCode"]
print("\n=== most negative-impact events (lowest GoldsteinScale) ===")
print(ev.sort_values("GoldsteinScale")[show].head(6).to_string(index=False))
print("\n=== most covered events (NumArticles) ===")
print(ev.sort_values("NumArticles", ascending=False)[show + ["SOURCEURL"]].head(6).to_string(index=False))

# ---- GKG: only the fields we use, parsed into readable lists ----
gkg = pd.read_csv(f"{DATA}/{STAMP}.gkg.csv", sep="\t", header=None, dtype=str,
                  encoding="latin-1", quoting=3, usecols=[1, 3, 4, 8, 14, 15])
gkg.columns = ["DATE", "source", "url", "V2Themes", "V2Organizations", "V2Tone"]

def names(cell, n=6):
    """'A,123;B,456;A,789' -> unique names without character offsets."""
    if pd.isna(cell):
        return []
    seen = []
    for item in cell.split(";"):
        name = item.rsplit(",", 1)[0]
        if name and name not in seen:
            seen.append(name)
    return seen[:n]

gkg["themes"] = gkg["V2Themes"].map(names)
gkg["orgs"] = gkg["V2Organizations"].map(names)
gkg["tone"] = gkg["V2Tone"].str.split(",").str[0].astype(float)

print("\n=== GKG: 3 NVIDIA articles, readable ===")
hits = gkg[gkg["V2Organizations"].fillna("").str.lower().str.contains("nvidia")].head(3)
for _, r in hits.iterrows():
    print(f"\nurl    : {r['url']}")
    print(f"tone   : {r['tone']:.2f}")
    print(f"orgs   : {r['orgs']}")
    print(f"themes : {r['themes']}")

print("\nmost common themes in this file (share of articles):")
all_themes = gkg["V2Themes"].map(lambda c: names(c, n=None))
print((all_themes.explode().value_counts().head(12) / len(gkg)).round(2).to_string())
