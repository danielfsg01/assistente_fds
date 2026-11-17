#=============================== Bibliotecas ============================================

import json
from src.rag_pipeline import recuperar

#================================= Funcoes ================================================

def calibrar( caminho: str = 'avaliacao/golden_set.jsonl' ) -> dict:
    '''Essa funcao mede a distancia do melhor trecho de cada pergunta e sugere um limiar de abstencao'''
    with open( caminho, encoding='utf-8' ) as f:
        itens = [json.loads( linha ) for linha in f]

    dentro, fora = [], []
    for item in itens:
        chunks = recuperar( item['pergunta'], top_k=1 )
        if chunks:
            lista = dentro if item['relevantes'] else fora
            lista.append( ( round( chunks[0]['distancia'], 3 ), item['id'] ) )

    dentro.sort()
    fora.sort()
    print( 'Dentro do escopo (melhor trecho):', dentro )
    print( 'Fora do escopo   (melhor trecho):', fora )

    if not dentro or not fora:
        print( 'Inclua perguntas dentro e fora do escopo no golden set.' )
        return { 'dentro': dentro, 'fora': fora, 'sugestao': None }

    pior_dentro = dentro[-1][0]   # a pergunta valida mais distante
    melhor_fora = fora[0][0]      # a pergunta sem resposta mais proxima
    if pior_dentro < melhor_fora:
        sugestao = round( ( pior_dentro + melhor_fora ) / 2, 3 )
        print( f'Sugestao: LIMIAR_DISTANCIA = {sugestao} (entre {pior_dentro} e {melhor_fora})' )
    else:
        sugestao = None
        print( f'Sem separacao: a pior pergunta valida ({pior_dentro}) esta mais longe que a melhor sem resposta ({melhor_fora}).' )
        print( 'Nenhum limiar acerta tudo. Escolha pelo erro que custa menos: recusar uma pergunta valida ou deixar passar uma sem base.' )

    if len( dentro ) + len( fora ) < 30:
        print( 'Com poucas perguntas o valor e so uma estimativa: amplie o golden set e rode de novo.' )
    return { 'dentro': dentro, 'fora': fora, 'sugestao': sugestao }

#=========================================================================================

if __name__ == '__main__':
    calibrar()