#=============================== Bibliotecas ============================================

import json
import math
import re
from src.vector_db import buscar_chunks_relevantes

#========================================================================================

KS = ( 1, 3, 5 )

#================================ Funcoes ===============================================

def numero_secao( titulo: str ) -> int:
    '''Esta funcao converte o titulo da secao no seu numero'''
    m = re.match( r'\s*(\d{1,2})', titulo )
    return int( m.group( 1 ) ) if m else -1

def avaliar( caminho: str = 'avaliacao/golden_set.jsonl' ) -> dict:
    '''Esta funcao calcula Hit@k, MRR e nDCG@5 do retrieval sobre o golden set'''
    with open( caminho, encoding='utf-8' ) as f:
        itens = [json.loads( linha ) for linha in f]

    resumo = {f'hit@{k}': [] for k in KS}
    resumo['mrr'] = []
    resumo['ndcg@5'] = []

    for item in itens:
        if not item['relevantes']:
            continue  

        alvos = {( r['produto'], r['secao'] ) for r in item['relevantes']}
        achados = [( c['produto'], numero_secao( c['secao'] ) )
                   for c in buscar_chunks_relevantes( item['pergunta'], top_k=max( KS ) )]
        achados = list( dict.fromkeys( achados ) )   
        rel = [1 if a in alvos else 0 for a in achados]

        for k in KS:
            resumo[f'hit@{k}'].append( 1 if any( rel[:k] ) else 0 )

        primeiro = next( ( i + 1 for i, r in enumerate( rel ) if r ), None )
        resumo['mrr'].append( 1 / primeiro if primeiro else 0 )

        dcg = sum( r / math.log2( i + 2 ) for i, r in enumerate( rel[:5] ) )
        ideal = sum( 1 / math.log2( i + 2 ) for i in range( min( len( alvos ), 5 ) ) )
        resumo['ndcg@5'].append( dcg / ideal )

    return {nome: round( sum( v ) / len( v ), 3 ) for nome, v in resumo.items() if v}

#=========================================================================================

if __name__ == '__main__':
    for nome, valor in avaliar().items():
        print( f'{nome}: {valor}' )

#========================================================================================