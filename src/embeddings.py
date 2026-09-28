#=============================== Bibliotecas ============================================

import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

#============================== GEMINI API KEY ==========================================

load_dotenv()
client = genai.Client( api_key=os.getenv( 'GEMINI_API_KEY' ) )

MODELO_EMBEDDING = 'gemini-embedding-001'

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

def gerar_embedding_em_lote( textos: list[str], tipo_tarefa='RETRIEVAL_DOCUMENT' ) -> list[list[float]]:
    '''Esta funcao gera embeddings para uma lista de chunks'''
    return [gerar_embedding( t, tipo_tarefa ) for t in textos]


#=========================================================================================