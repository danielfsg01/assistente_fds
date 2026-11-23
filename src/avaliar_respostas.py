#=============================== Bibliotecas ============================================

import json
import re
from src.rag_pipeline import client, MODELO_LLM, responder_pergunta

#=========================================================================================
# aqui, vamos utilizar um modelo como juiz da resposta do LLM (neste caso, utilizaremos o propior modelo, ideal era utilizar outro modelo)
MODELO_JUIZ = MODELO_LLM  

PROMPT_JUIZ = '''Você audita um assistente de segurança química.
Receba CONTEXTO, PERGUNTA e RESPOSTA. Decomponha a RESPOSTA em afirmações isoladas e
classifique cada uma, usando SOMENTE o CONTEXTO, como: 'suportada', 'nao_suportada' ou 'contradiz'.
Responda apenas com JSON: {"afirmacoes": [{"texto": "...", "veredito": "..."}]}'''

#================================= Funcoes ================================================

def normalizar( texto: str ) -> str:
    return re.sub( r'[\W_]+', ' ', texto.lower() ).strip()

def numeros( texto: str ) -> set[str]:
    return set( re.findall( r'\d+(?:[.,]\d+)?', texto ) )

def citou_fonte( resposta: str, alvos: list[dict] ) -> bool:
    '''Heuristica: a resposta menciona o produto e o numero da secao esperados'''
    texto = normalizar( resposta )
    return any( normalizar( a['produto'] ) in texto and re.search( rf"\b{a['secao']}\b", texto )
                for a in alvos )

def julgar_fidelidade( pergunta: str, contexto: str, resposta: str ):
    '''O juiz separa a resposta em afirmacoes e confere cada uma contra o contexto'''
    entrada = f'CONTEXTO:\n{contexto}\n\nPERGUNTA: {pergunta}\n\nRESPOSTA:\n{resposta}'
    r = client.interactions.create( model=MODELO_JUIZ, input=entrada, system_instruction=PROMPT_JUIZ, store=False )
    bruto = re.sub( r'^```(?:json)?\s*|\s*```$', '', r.output_text.strip() )
    afirmacoes = json.loads( bruto )['afirmacoes']
    suportadas = sum( a['veredito'] == 'suportada' for a in afirmacoes )
    return suportadas / max( len( afirmacoes ), 1 ), afirmacoes

def avaliar( caminho: str = 'avaliacao/golden_set.jsonl' ) -> list[dict]:
    with open( caminho, encoding='utf-8' ) as f:
        itens = [json.loads( linha ) for linha in f]

    linhas = []
    for item in itens:
        r = responder_pergunta( item['pergunta'] )
        resposta = r['resposta']

        if not item['relevantes']:   # fora do escopo: o correto e abster-se
            linhas.append( {'id': item['id'], 'abstencao_ok': 'não foi encontrada' in resposta.lower()} )
            continue

        contexto = '\n\n'.join( c['texto'] for c in r['chunks'] )
        fidelidade, afirmacoes = julgar_fidelidade( item['pergunta'], contexto, resposta )
        linhas.append( {
            'id': item['id'],
            'fidelidade': fidelidade,
            'citacao_ok': citou_fonte( resposta, item['relevantes'] ),
            'numeros_ok': numeros( item.get( 'resposta_esperada', '' ) ) <= numeros( resposta ),
            'falhas': [a for a in afirmacoes if a['veredito'] != 'suportada'],
        } )
    return linhas

#=========================================================================================

if __name__ == '__main__':
    linhas = avaliar()
    for chave in ( 'fidelidade', 'citacao_ok', 'numeros_ok', 'abstencao_ok' ):
        valores = [l[chave] for l in linhas if chave in l]
        if valores:
            print( f'{chave}: {sum( valores ) / len( valores ):.2f}' )
