"""Representative reconstruction of the embedding workflow.

Research status and code availability
-------------------------------------
The research is currently under review. The full research code and data
are proprietary and are not distributed here. This file is a simplified
sample of the general workflow, not the complete research implementation
or a replication package.


Values below illustrate implementation choices, not recovered research settings.
Input is repository-level lists of languages from an approved pre-treatment
corpus. This excerpt clusters languages; assigning user segments requires a
separate aggregation rule and is intentionally outside the sample.
"""
from embedding_geometry import normalize_embeddings
from language_corpus import context_repository_counts, prepare_language_corpus


def language_groups(repository_languages: list[list[str]], groups: int = 7):
    """Cluster languages only when each has an observed training context.

    A single-language vocabulary needs no learned distances. Otherwise,
    inspect context_repository_counts before revising the input corpus.
    """
    corpus, vocabulary = prepare_language_corpus(repository_languages, groups)
    if len(vocabulary) == 1:
        return {vocabulary[0]: 0}
    support = context_repository_counts(corpus)
    if any(count == 0 for count in support.values()):
        raise ValueError("Every language needs a distinct peer in at least one repository")
    from gensim.models import Word2Vec
    from scipy.cluster.hierarchy import linkage, cut_tree

    # Keep all observed pairs. Random window shrinking or token subsampling
    # can remove a rare language's only context in a small corpus.
    model = Word2Vec(
        sentences=corpus, vector_size=32, window=max(map(len, corpus)),
        shrink_windows=False, sample=0, min_count=1, sg=1,
        workers=1, seed=42, epochs=20,
    )
    languages = sorted(model.wv.index_to_key)
    embeddings = normalize_embeddings([model.wv[name] for name in languages])
    tree = linkage(embeddings, method="average", metric="cosine")
    labels = cut_tree(tree, n_clusters=groups).ravel()
    return dict(zip(languages, labels.tolist()))
