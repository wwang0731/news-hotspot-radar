import sys
import pandas as pd

GKG_COLS = [
    "GKGRECORDID", "DATE", "SourceCollectionIdentifier", "SourceCommonName",
    "DocumentIdentifier", "Counts", "V2Counts", "Themes", "V2Themes",
    "Locations", "V2Locations", "Persons", "V2Persons", "Organizations",
    "V2Organizations", "V2Tone", "Dates", "GCAM", "SharingImage",
    "RelatedImages", "SocialImageEmbeds", "SocialVideoEmbeds", "Quotations",
    "AllNames", "Amounts", "TranslationInfo", "Extras",
]
TONE_COLS = ["tone", "pos", "neg", "polarity", "act_density", "self_density", "word_count"]

gkg = pd.read_csv(sys.argv[1], sep="\t", header=None, names=GKG_COLS,
                  dtype=str, encoding="latin-1", quoting=3)
print("rows (articles):", len(gkg), "| columns:", gkg.shape[1])
print("time range:", gkg["DATE"].min(), "->", gkg["DATE"].max())
print("\nnon-null share per column:")
print(gkg.notna().mean().round(2).to_string())

tone = gkg["V2Tone"].str.split(",", expand=True).iloc[:, :7].astype(float)
tone.columns = TONE_COLS
gkg = pd.concat([gkg, tone], axis=1)
print("\ntone distribution:")
print(gkg["tone"].describe().round(2).to_string())

print("\ntop 10 sources:")
print(gkg["SourceCommonName"].value_counts().head(10).to_string())

# simple keyword filter over themes + organizations + names
text = (gkg["V2Themes"].fillna("") + ";" + gkg["V2Organizations"].fillna("")
        + ";" + gkg["AllNames"].fillna("")).str.lower()
filters = {
    "nvidia": text.str.contains("nvidia"),
    "gold (theme/name)": text.str.contains(r"\bgold\b|precious_metal|commodity_gold", regex=True),
    "federal reserve": text.str.contains("federal reserve"),
    "artificial intelligence": text.str.contains("artificial intelligence|tech_ai|_ai_", regex=True),
}
print("\nmatches in this 15-minute file:")
for k, m in filters.items():
    print(f"  {k:25s} {m.sum():5d} articles, mean tone {gkg.loc[m, 'tone'].mean():.2f}")

pd.set_option("display.max_colwidth", 90)
pd.set_option("display.width", 200)
for k in ["nvidia", "gold (theme/name)"]:
    print(f"\n=== sample '{k}' articles ===")
    sub = gkg.loc[filters[k], ["DATE", "SourceCommonName", "tone", "pos", "neg", "word_count", "DocumentIdentifier"]]
    print(sub.head(5).to_string(index=False))

print("\n=== one full record (gold match, fields truncated) ===")
row = gkg.loc[filters["gold (theme/name)"]].iloc[0]
for c in ["DATE", "SourceCommonName", "DocumentIdentifier", "V2Themes",
          "V2Organizations", "V2Persons", "V2Locations", "V2Tone", "Amounts", "Quotations"]:
    v = str(row[c])
    print(f"{c:20s} {v[:220]}{'...' if len(v) > 220 else ''}")
