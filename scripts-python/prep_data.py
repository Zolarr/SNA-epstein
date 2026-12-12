'''

'''

from pathlib import Path

import pandas as pd

PROJECT = Path(__file__).resolve().parent.parent
EXPORT_DIR = PROJECT / "data" / "raw" / "export" / "epstein-exposed-document-persons-2026-11-30"
PROCESSED_DIR = PROJECT / "data" / "processed"
CHECKS_DIR = PROJECT / "checks"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
CHECKS_DIR.mkdir(parents=True, exist_ok=True)

docs = pd.read_csv(EXPORT_DIR / "documents.csv", dtype=str)
persons = pd.read_csv(EXPORT_DIR / "persons.csv", dtype=str)
links = pd.read_csv(EXPORT_DIR / "document_person_links.csv", dtype=str)

docs = docs.rename(columns={"category": "category_original"})
persons = persons.rename(columns={"category": "person_category",
                                  "name": "person_name"})

#check to make sure the data matches the original export performed in pull_data.py
#and make sure there are no documents or people that appear in one file only 
print(f"  documents: {len(docs):,}")
print(f"  persons:   {len(persons):,}")
print(f"  links:     {len(links):,}")

missing_docs = ~links["doc_id"].isin(docs["doc_id"])
missing_people = ~links["person_id"].isin(persons["person_id"])
print(f"  links with no matching document: {missing_docs.sum():,}")
print(f"  links with no matching person:   {missing_people.sum():,}")

#attach the layer map to the data
layer_map = pd.read_csv(PROJECT / "scripts" / "layer_map.csv", dtype=str)
docs["category_original"] = docs["category_original"].fillna("unknown")
docs = docs.merge(layer_map, on="category_original", how="left")

#check mapping
unmapped = docs[docs["layer"].isna()]
if len(unmapped) > 0:
    print("\nCategories not in layer_map.csv:")
    print(unmapped["category_original"].value_counts().to_string())
    raise SystemExit("Add these to layer_map.csv and rerun.")

#check results
print("\nDocuments per layer:")
print(docs["layer"].value_counts().to_string())


# reclassify misplaced/ miss-categorized documents 
EMAIL_PATTERN = r"(?i)^(?:re|fwd?|fw|aw|tr)\s*:|^e-?mails?\b|\be-?mails? (?:from|to|between|chain|exchange|thread)\b|\bmailto\b|@[a-z0-9.-]+\.(?:com|net|org|edu|gov)|<[^>]+@"
FINANCIAL_PATTERN = r"(?i)\b(?:account statements?|bank statements?|brokerage statements?|statements? of account|wires?|wire transfers?|funds? transfers?|transfers?|ledgers?|invoices?|check register|cancelled checks?|deposit slips?|tax returns?)\b"

title = docs["title"].fillna("")

is_email = title.str.contains(EMAIL_PATTERN, regex=True)
is_fin_record = title.str.contains(FINANCIAL_PATTERN, regex=True)

move_to_corr = is_email & docs["layer"].isin(["financial", "court", "testimony", "law_enforcement"])
move_to_fin = is_fin_record & ~is_email & (docs["layer"] == "correspondence")

docs["layer_original"] = docs["layer"]
docs.loc[move_to_corr, "layer"] = "correspondence"
docs.loc[move_to_fin, "layer"] = "financial"
docs["reclassified"] = move_to_corr | move_to_fin

moved = docs[docs["reclassified"]][["doc_id", "title", "category_original", "layer_original", "layer"]]
moved.to_csv(CHECKS_DIR / "reclassified.csv", index=False)

print(f"\nMoved to correspondence: {move_to_corr.sum():,}")
print(f"Moved to financial:      {move_to_fin.sum():,}")
print("\nLayers after reclassifying:")
print(docs["layer"].value_counts().to_string())


# remove documents with different document numbers but duplicate content 
    # Copies = same title, same date, same set of people. Keep one per group,
    # flag the rest (dedup_keep = False). Removed IDs go to checks/copies_removed.csv.

# Each document's set of people as one text value, e.g. "p-001|p-002"
people_key = (links.groupby("doc_id")["person_id"]
                   .apply(lambda ids: "|".join(sorted(set(ids))))
                   .rename("people_key"))
docs = docs.join(people_key, on="doc_id")

#skip generic titles that might be shared between documents
docs = docs.sort_values("doc_id").reset_index(drop=True)

# Only documents with a specific title AND a date AND people can be copies
GENERIC_TITLE = r"(?i)^(?:efta document|email|document)\b.*$"
t = docs["title"].fillna("")
key = ["title", "date", "people_key"]
eligible = ~(t.str.match(GENERIC_TITLE) & (t.str.len() < 40)) & docs[key].notna().all(axis=1)

# Mark every document after the first in its group as a copy
dup = docs[eligible].duplicated(subset=key, keep="first")
docs["dedup_keep"] = True
docs.loc[dup[dup].index, "dedup_keep"] = False

# Group number for checking (blank for documents that can't be grouped)
docs["copy_group"] = docs[eligible].groupby(key).ngroup()

#save removed copies to a csv file 
removed = docs[~docs["dedup_keep"]][["doc_id", "title", "date", "source", "layer", "copy_group"]]
removed.to_csv(CHECKS_DIR / "copies_removed.csv", index=False)

print(f"\nCopies marked: {len(removed):,}")
print("\nCopies by layer:")
print(removed["layer"].value_counts().to_string())

#Flag and prepare the date for R analysis

doc_stats = links.groupby("doc_id").agg(
    n_people=("person_id", "nunique"),
    has_meta=("name_match", lambda m: (m == "meta").any()),
)
docs = docs.join(doc_stats, on="doc_id")

docs["dated"] = docs["date"].notna()
docs["year"] = pd.to_numeric(docs["date"].str[:4], errors="coerce")

COMPILATION = r"(?i)\b(?:drop (?:one|two|three|\d+)|epstein docs|court papers|depositions|exhibits|file cabinet|unsealed)\b"
docs["possible_compilation"] = docs["title"].fillna("").str.contains(COMPILATION)

kept = docs[docs["dedup_keep"] & (docs["layer"] != "excluded")]
print("\nPer layer (copies removed):")
print(kept.groupby("layer").agg(
    documents=("doc_id", "size"),
    median_people=("n_people", "median"),
    pct_2plus=("n_people", lambda n: round((n >= 2).mean() * 100)),
    pct_dated=("dated", lambda d: round(d.mean() * 100)),
    pct_meta=("has_meta", lambda m: round(m.mean() * 100)),
    compilations=("possible_compilation", "sum"),
).to_string())