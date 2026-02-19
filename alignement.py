from rdflib import Graph, Namespace, RDF, RDFS, Literal
from difflib import SequenceMatcher

# ===============================
# CONFIGURATION
# ===============================

BASE_URI = "http://example.org/"
ONTOLOGY_URI = "https://schema.org/"
INPUT_RDF = "output.ttl"
OUTPUT_RDF = "aligned_output.ttl"
SIMILARITY_THRESHOLD = 0.7

# ===============================
# UTILITIES
# ===============================

def clean_uri(value):
    return "".join([c if c.isalnum() else "_" for c in str(value)])

def name_similarity(a, b):
    return SequenceMatcher(None, str(a).lower(), str(b).lower()).ratio()

# ===============================
# LOAD RDF GRAPH
# ===============================

g = Graph()
g.parse(INPUT_RDF, format="turtle")

EX = Namespace(BASE_URI)
g.bind("ex", EX)
SCHEMA = Namespace(ONTOLOGY_URI)
g.bind("schema", SCHEMA)

# ===============================
# ALIGN CLASSES
# ===============================

print("\n--- Aligning Classes ---")
for s in set(g.subjects(RDF.type, None)):
    class_name = str(s).split("_")[0].split("/")[-1]
    max_sim = 0
    best_match = None

    for ontology_class in ["Person", "Place", "Organization", "Event", "EducationalOrganization", "City"]:
        sim = name_similarity(class_name, ontology_class)
        if sim > max_sim:
            max_sim = sim
            best_match = ontology_class

    if max_sim >= SIMILARITY_THRESHOLD:
        g.add((s, RDFS.subClassOf, SCHEMA[best_match]))
        print(f"Class {class_name} aligned with schema:{best_match} (score={max_sim:.2f})")

# ===============================
# ALIGN PROPERTIES
# ===============================

print("\n--- Aligning Properties ---")
for s, p, o in g.triples((None, None, None)):
    prop_name = str(p).split("/")[-1]
    max_sim = 0
    best_match = None

    for ontology_prop in ["name", "address", "location", "birthDate", "population", "ranking", "identifier"]:
        sim = name_similarity(prop_name, ontology_prop)
        if sim > max_sim:
            max_sim = sim
            best_match = ontology_prop

    if max_sim >= SIMILARITY_THRESHOLD:
        g.add((p, RDFS.subPropertyOf, SCHEMA[best_match]))
        print(f"Property {prop_name} aligned with schema:{best_match} (score={max_sim:.2f})")

# ===============================
# EXPORT ALIGNED RDF
# ===============================

g.serialize(OUTPUT_RDF, format="turtle")
print(f"\n✅ RDF Graph aligned exported as {OUTPUT_RDF}")
