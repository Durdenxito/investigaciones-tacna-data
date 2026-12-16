"""Local semantic retrieval over full PDF text, with persisted vectors on D:."""
import hashlib
import json
from pathlib import Path

import numpy as np
import requests

from thesis_sections import annotate_sections
from thesis_catalog import write_json

EMBEDDING_MODEL = 'embeddinggemma:latest'
QUERIES = [
    'Método y diseño real del estudio: observacional, encuestas, correlación, experimento o intervención.',
    'Ejecución efectiva de la solución principal en participantes o procesos reales: qué se hizo y con quién.',
    'Resultados medidos después de aplicar la intervención, comparación antes y después o grupo control.',
    'Límites y contradicciones: propuesta futura, falta de ejecución, simulación, laboratorio o validación de expertos.',
    'Uso habitual o continuidad operativa de la solución, no solamente una prueba o una afirmación genérica.',
]


def embed(texts):
    response = requests.post('http://127.0.0.1:11434/api/embed', json={
        'model': EMBEDDING_MODEL, 'input': texts, 'truncate': False,
        'options': {'num_ctx': 2048}}, timeout=(10, 300))
    response.raise_for_status()
    matrix = np.asarray(response.json()['embeddings'], dtype=np.float32)
    if matrix.ndim != 2 or matrix.shape[0] != len(texts) or not np.isfinite(matrix).all():
        raise ValueError('Invalid embedding response')
    lengths = np.linalg.norm(matrix, axis=1, keepdims=True)
    if np.any(lengths == 0):
        raise ValueError('Zero-length semantic vector')
    return matrix / lengths


def document_chunks(document, size=900):
    result = []
    for part in annotate_sections(document):
        text = part['text']
        for start in range(0, len(text), size):
            value = text[start:start + size]
            if value.strip():
                result.append({'page': part['page'], 'section': part['section'], 'text': value})
    return result


def index_document(document, title, folder):
    folder = Path(folder)
    chunks = document_chunks(document)
    fingerprint = hashlib.sha256(json.dumps({'model': EMBEDDING_MODEL, 'chunks': chunks, 'title': title}, ensure_ascii=False).encode()).hexdigest()
    path = folder / 'semantic_index.npz'
    metadata = folder / 'semantic_index.json'
    if path.exists() and metadata.exists() and json.loads(metadata.read_text(encoding='utf-8'))['fingerprint'] == fingerprint:
        with np.load(path, allow_pickle=False) as archive:
            return chunks, archive['vectors']
    vectors = []
    for start in range(0, len(chunks), 16):
        batch = chunks[start:start + 16]
        vectors.append(embed([f'title: {title[:250]} | text: {c["text"]}' for c in batch]))
    matrix = np.concatenate(vectors, axis=0) if vectors else np.empty((0, 768), dtype=np.float32)
    temporary = folder / 'semantic_index.tmp.npz'
    np.savez_compressed(temporary, vectors=matrix)
    temporary.replace(path)
    write_json(metadata, {'fingerprint': fingerprint, 'embedding_model': EMBEDDING_MODEL,
                          'indexed_chunks': len(chunks), 'indexed_pages': len({c['page'] for c in chunks}),
                          'scope': 'all extracted PDF text, including OCR; retrieval restricted to own-study body'})
    return chunks, matrix


def retrieve_evidence(document, title, folder, max_chars=6200):
    chunks, vectors = index_document(document, title, folder)
    eligible = [i for i,c in enumerate(chunks) if c['section'] in ('methodology', 'results', 'conclusions') and len(c['text'].strip()) >= 80]
    if not eligible:
        return [], {'indexed_chunks': len(chunks), 'retrieved_chunks': 0, 'reason': 'no_mapped_body_sections'}
    queries = embed([f'task: search result | query: {title[:200]}. {q}' for q in QUERIES])
    scores = queries @ vectors.T
    selected = []
    # Ensure the actual design and final conclusions are represented, not just positive sounding results.
    for section in ('methodology', 'conclusions'):
        group = [i for i in eligible if chunks[i]['section'] == section]
        if group:
            selected.append(group[0])
            if section == 'conclusions' and group[-1] != group[0]:
                selected.append(group[-1])
    for row in scores:
        ranked = sorted(eligible, key=lambda i: float(row[i]), reverse=True)
        for index in ranked:
            if index not in selected:
                selected.append(index)
                break
    result, count = [], 0
    for index in selected:
        chunk = chunks[index]
        if count + len(chunk['text']) > max_chars:
            continue
        result.append(chunk)
        count += len(chunk['text'])
    return result, {'indexed_chunks': len(chunks), 'indexed_pages': len({c['page'] for c in chunks}),
                    'retrieved_chunks': len(result), 'retrieved_characters': count,
                    'retrieved_pages': sorted({c['page'] for c in result}), 'scope': 'full_text_semantic_retrieval'}
