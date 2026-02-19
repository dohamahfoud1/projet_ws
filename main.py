import pandas as pd
import os
import re
import hashlib
from rdflib import Graph, Namespace, URIRef, Literal, RDF, XSD
from difflib import SequenceMatcher

# ===============================
# CONFIGURATION
# ===============================

DATA_FOLDER = "data"
BASE_URI = "http://example.org/"
MAX_ROWS = 50
THRESHOLD = 0.7

# ===============================
# UTILITIES
# ===============================

def clean_uri(value):
    value = str(value)
    value = re.sub(r'[^a-zA-Z0-9_]', '_', value)
    return value

def hash_row(row):
    return hashlib.md5(str(row.values).encode()).hexdigest()

def name_similarity(a, b):
    return SequenceMatcher(None, str(a).lower(), str(b).lower()).ratio()

# ===============================
# LOAD DATASETS
# ===============================

def load_datasets():
    datasets = {}
    for file in os.listdir(DATA_FOLDER):
        if file.endswith(".csv"):
            try:
                df = pd.read_csv(
                    os.path.join(DATA_FOLDER, file),
                    sep=None,             # détecte automatiquement le séparateur
                    engine='python',      # moteur tolérant aux lignes irrégulières
                    encoding='utf-8',
                    on_bad_lines='warn'   # saute les lignes corrompues
                ).head(MAX_ROWS)
                datasets[file] = df
                print(f"{file} loaded ({len(df)} rows)")
            except Exception as e:
                print(f"❌ Failed to load {file}: {e}")
    return datasets

# ===============================
# PRIMARY KEY DETECTION
# ===============================

def detect_primary_key(df):
    for col in df.columns:
        if df[col].nunique() == len(df) and df[col].isnull().sum() == 0:
            return col
    return None

# ===============================
# RELATION DISCOVERY
# ===============================

def discover_relations(datasets):
    print("\n--- Discovering Relations ---")
    relations = []
    names = list(datasets.keys())

    for i in range(len(names)):
        for j in range(i+1, len(names)):
            df1 = datasets[names[i]]
            df2 = datasets[names[j]]
            for col1 in df1.columns:
                for col2 in df2.columns:
                    sim_name = name_similarity(col1, col2)
                    set1 = set(df1[col1].dropna())
                    set2 = set(df2[col2].dropna())
                    if len(set1) == 0:
                        continue
                    sim_value = len(set1.intersection(set2)) / len(set1)
                    score = 0.5 * sim_name + 0.5 * sim_value
                    if score > THRESHOLD:
                        relations.append((names[i], col1, names[j], col2))
    return relations

# ===============================
# RDF GENERATION
# ===============================

def generate_rdf(datasets, relations):
    g = Graph()
    EX = Namespace(BASE_URI)
    g.bind("ex", EX)

    entity_map = {}
    primary_keys = {}

    for name, df in datasets.items():
        pk = detect_primary_key(df)
        primary_keys[name] = pk

    for name, df in datasets.items():
        class_name = clean_uri(name.replace(".csv", "").title())
        class_uri = EX[class_name]
        entity_map[name] = {}
        pk = primary_keys[name]

        for idx, row in df.iterrows():
            entity_id = clean_uri(row[pk]) if pk else hash_row(row)
            entity_uri = EX[f"{class_name}_{entity_id}"]
            entity_map[name][idx] = entity_uri
            g.add((entity_uri, RDF.type, class_uri))

            for col in df.columns:
                value = row[col]
                if pd.isnull(value):
                    continue
                prop_uri = EX[clean_uri(col)]
                if isinstance(value, int):
                    g.add((entity_uri, prop_uri, Literal(value, datatype=XSD.integer)))
                elif isinstance(value, float):
                    g.add((entity_uri, prop_uri, Literal(value, datatype=XSD.float)))
                else:
                    g.add((entity_uri, prop_uri, Literal(str(value))))

    # Create links between datasets
    for (file1, col1, file2, col2) in relations:
        df1 = datasets[file1]
        df2 = datasets[file2]
        relation_uri = EX[f"relatedTo_{clean_uri(col1)}"]
        for idx1, row1 in df1.iterrows():
            for idx2, row2 in df2.iterrows():
                if row1[col1] == row2[col2]:
                    uri1 = entity_map[file1][idx1]
                    uri2 = entity_map[file2][idx2]
                    g.add((uri1, relation_uri, uri2))

    return g

# ===============================
# MAIN
# ===============================

def main():
    datasets = load_datasets()
    if not datasets:
        print("❌ No datasets loaded. Check your CSV files.")
        return

    relations = discover_relations(datasets)
    rdf_graph = generate_rdf(datasets, relations)
    rdf_graph.serialize("output.ttl", format="turtle")
    print("\n✅ RDF Graph exported as output.ttl")
    print(f"📊 Total triples: {len(rdf_graph)}")

if __name__ == "__main__":
    main()
