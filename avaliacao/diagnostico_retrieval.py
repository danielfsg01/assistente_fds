import json
from src.vector_db import buscar_chunks_relevantes

with open( 'avaliacao/golden_set.jsonl', encoding='utf-8' ) as f:
    itens = [json.loads( linha ) for linha in f]

for item in itens:
    esperado = [( r['produto'], r['secao'] ) for r in item['relevantes']]
    print( f"\n{item['id']}: {item['pergunta']}" )
    print( f"  esperado: {esperado}" )
    for i, c in enumerate( buscar_chunks_relevantes( item['pergunta'], top_k=5 ), start=1 ):
        print( f"  {i}. {c['produto']} | {c['secao'][:45]} | dist {c['distancia']:.3f}" )