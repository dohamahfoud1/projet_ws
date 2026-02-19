import rdflib
import networkx as nx
import matplotlib.pyplot as plt

g = rdflib.Graph()
g.parse("aligned_output.ttl", format="turtle")

G = nx.DiGraph()

max_triples = 20
count = 0

for s, p, o in g:
    G.add_edge(str(s), str(o), label=str(p).split("/")[-1])
    count += 1
    if count >= max_triples:
        break

plt.figure(figsize=(18, 14))
pos = nx.spring_layout(G, k=1.2, iterations=100)

node_colors = ["skyblue" if "Education" in node or "University" in node else "lightgreen" for node in G.nodes()]
nx.draw_networkx_nodes(G, pos, node_color=node_colors, node_size=1200)
nx.draw_networkx_edges(G, pos, arrows=True, arrowstyle='-|>', arrowsize=20)
short_labels = {n: n.split("/")[-1][:20] for n in G.nodes()}
nx.draw_networkx_labels(G, pos, labels=short_labels, font_size=10, font_weight="bold")
edge_labels = nx.get_edge_attributes(G, 'label')
nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels, font_size=9)

plt.title("RDF Graph Visualization", fontsize=18)
plt.axis("off")
plt.tight_layout()
plt.show()
