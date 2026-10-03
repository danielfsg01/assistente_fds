#=============================== Bibliotecas ============================================

import os
import time
from google import genai
from google.genai import types
from dotenv import load_dotenv

#============================== GEMINI API KEY ==========================================

load_dotenv()
client = genai.Client( api_key=os.getenv( 'GEMINI_API_KEY' ) )

MODELO_EMBEDDING = 'gemini-embedding-001'

# limite de requisicoes por minuto da epi e de 100/min
TAMANHO_LOTE = 50
ESPERA_ENTRE_LOTES = 65

#================================= Funcoes ================================================

def gerar_embedding( texto: str, tipo_tarefa: str = 'RETRIEVAL_DOCUMENT' ) -> list[float]:
    '''Esta funcao ira gerar o vetor embedding de um texto.

    tipo_tarefa:
        - 'RETRIEVAL_DOCUMENT' -> ao indexar os chunks das FDS
        - 'RETRIEVAL_QUERY'    -> ao indexar a pergunta do usuario
'''
    resposta = client.models.embed_content(
        model=MODELO_EMBEDDING,
        contents=texto,
        config=types.EmbedContentConfig( task_type=tipo_tarefa )
    )

    return resposta.embeddings[0].values

def gerar_embedding_em_lote( textos: list[str], tipo_tarefa='RETRIEVAL_DOCUMENT', tamanho_lote: int = TAMANHO_LOTE, espera: int = ESPERA_ENTRE_LOTES) -> list[list[float]]:
    '''Esta funcao gera embeddings para uma lista de chunks em lotes, espeitando o limite da API'''

    embeddings = []

    total_lotes = ( len( textos ) + tamanho_lote - 1 ) // tamanho_lote

    for n, inicio in enumerate( range( 0, len( textos ), tamanho_lote ), start=1 ):
        fim = inicio + tamanho_lote
        print( f'Lote {n}/{total_lotes}: chunks {inicio + 1} ate {min( fim, len( textos ) )}' )

        resposta = client.models.embed_content(
            model=MODELO_EMBEDDING,
            contents=textos[inicio:fim],
            config=types.EmbedContentConfig( task_type=tipo_tarefa )
        )
        embeddings.extend( e.values for e in resposta.embeddings )
 
        if fim < len( textos ):  # nao espera depois do ultimo lote
            print( f'Aguardando {espera}s antes do proximo lote...' )
            time.sleep( espera )
 
    if len( embeddings ) != len( textos ):
        raise ValueError( f'{len( embeddings )} embeddings para {len( textos )} textos.' )
    
    
    return embeddings


#=========================================================================================