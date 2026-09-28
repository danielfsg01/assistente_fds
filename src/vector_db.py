#=============================== Bibliotecas ============================================

import chromadb
from src.embeddings import gerar_embedding

#=========================================================================================

CAMINHO_DB = 'vector_store'
NOME_COLECAO = 'fdss'

client_chroma = chromadb.PersistentClient( path = CAMINHO_DB )
colecao = client_chroma.get_or_create_collection( name=NOME_COLECAO )

#================================= Funcoes ================================================

def indexar_chunks( chunks: list[dict] ):
    '''Esta função recebe a lista de chunks e grava no ChromaDB'''
    idx = []
    embeddings = []
    documentos = []
    metadatas = []

    for chunk in chunks:
        vetor = gerar_embedding( chunk['texto'], tipo_tarefa='RETRIEVAL_DOCUMENT' )
        idx.append( chunk['id'] )
        embeddings.append( vetor )
        documentos.append( chunk['texto'] )
        metadatas.append( {'produto': chunk['produto'], 'secao': chunk['secao']} )

        colecao.add( ids=idx, embeddings=embeddings, documents=documentos, metadatas=metadatas )

        print( f'{len( chunks )} chunks indexados no ChromaDB' )


def buscar_chunks_relevantes( pergunta: str, top_k: int = 5, filtro_produto: str = None) -> list[dict]:
    '''Esta funcao busca os top k chunks mais relevantes, ou seja os semanticamente mais silimiras a pergunta.'''
    vetor_pergunta = gerar_embedding( pergunta, tipo_tarefa='RETRIEVAL_QUERY' )

    where = { 'produto': filtro_produto } if filtro_produto else None
    resultado = colecao.query( query_embeddings=[vetor_pergunta], n_results=top_k, where=where )

    chunks_encontrados = []
    for texto, meta, distancia in zip( resultado['documents'][0], resultado['metadatas'][0], resultado['distances'][0]):
        chunks_encontrados.append( {'texto': texto, 'produto': meta['produto'], 'secao': meta['secao'], 'distancia': distancia} )

    return chunks_encontrados


#=========================================================================================