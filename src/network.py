"""Skill co-occurrence network: which skills appear in the same ads, and which skill families they form.

Used in Phase 5 (RO1, describing the market) and Phase 8 (RO3, suggesting related skills).
"""
import numpy as np
import pandas as pd
import scipy.sparse as sp
import networkx as nx
from sklearn.metrics import normalized_mutual_info_score


def ad_skill_matrix(rows: pd.DataFrame):
    """rows: one row per (vac_key, skill). Returns a binary sparse ads x skills matrix and the skill names."""
    ads = rows.vac_key.astype("category")
    skills = rows.skill.astype("category")
    X = sp.csr_matrix((np.ones(len(rows)), (ads.cat.codes, skills.cat.codes)))
    X.data[:] = 1.0                                    # a skill counts once per ad
    return X, pd.Index(skills.cat.categories, name="skill")


def cooccurrence_edges(X, names, min_ads=20, min_npmi=0.1) -> pd.DataFrame:
    """All skill pairs that share at least `min_ads` ads and have NPMI above `min_npmi`.

    NPMI (normalised pointwise mutual information) compares how often two skills appear together with
    how often they would by chance, given how common each one is. It runs from -1 (never together)
    through 0 (independent) to 1 (always together), so very common skills such as "English" do not
    link to everything just because they are common.
    """
    n_ads = X.shape[0]
    C = (X.T @ X).toarray()
    count = np.diag(C).astype(float)
    i, j = np.triu_indices(len(names), 1)
    co = C[i, j]
    keep = co >= min_ads
    i, j, co = i[keep], j[keep], co[keep].astype(float)
    p_ij = co / n_ads
    pmi = np.log(p_ij / ((count[i] / n_ads) * (count[j] / n_ads)))
    npmi = pmi / -np.log(p_ij)
    e = pd.DataFrame({"skill_a": names[i], "skill_b": names[j], "co_ads": co.astype(int),
                      "ads_a": count[i].astype(int), "ads_b": count[j].astype(int), "npmi": npmi})
    return e[e.npmi > min_npmi].reset_index(drop=True)


def build_graph(edges: pd.DataFrame) -> nx.Graph:
    G = nx.Graph()
    G.add_weighted_edges_from(edges[["skill_a", "skill_b", "npmi"]].itertuples(index=False, name=None))
    return G


def louvain_runs(G, runs=100, seed=42, resolution=1.0):
    """Louvain gives slightly different families on each run. Run it many times, keep the most typical
    run (highest average agreement, NMI, with all the others), and give each skill a confidence:
    how often, across runs, it lands in the same family as the other members of its final family."""
    nodes = list(G)
    labels = []
    for r in range(runs):
        parts = nx.community.louvain_communities(G, weight="weight", seed=seed + r, resolution=resolution)
        lab = {x: k for k, c in enumerate(parts) for x in c}
        labels.append(np.array([lab[x] for x in nodes]))
    L = np.vstack(labels)
    agree = np.ones((runs, runs))
    for a in range(runs):
        for b in range(a + 1, runs):
            agree[a, b] = agree[b, a] = normalized_mutual_info_score(L[a], L[b])
    best = int(agree.mean(axis=1).argmax())
    final = L[best]
    together = np.zeros((len(nodes), len(nodes)))
    for lab in L:
        together += lab[:, None] == lab[None, :]
    together /= runs
    conf = np.array([together[k, (final == final[k]) & (np.arange(len(nodes)) != k)].mean()
                     if (final == final[k]).sum() > 1 else 1.0 for k in range(len(nodes))])
    off = agree[np.triu_indices(runs, 1)]
    stats = {"runs": runs, "families": len(set(final)), "nmi_mean": off.mean(), "nmi_min": off.min(),
             "modularity": nx.community.modularity(G, [set(np.array(nodes)[final == f]) for f in set(final)],
                                                   weight="weight")}
    return pd.DataFrame({"skill": nodes, "family_id": final, "confidence": conf}), stats


def related_skills(edges: pd.DataFrame, top=10) -> pd.DataFrame:
    """For every skill, its `top` most strongly linked skills (by NPMI), for skill suggestions in RO3."""
    both = pd.concat([edges.rename(columns={"skill_a": "skill", "skill_b": "related"}),
                      edges.rename(columns={"skill_b": "skill", "skill_a": "related"})])
    both = both.sort_values(["skill", "npmi"], ascending=[True, False])
    both["rank"] = both.groupby("skill").cumcount() + 1
    return both[both["rank"] <= top][["skill", "rank", "related", "npmi", "co_ads"]].reset_index(drop=True)
