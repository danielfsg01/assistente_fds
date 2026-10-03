#=============================== Bibliotecas ============================================

import chromadb
from src.embeddings import gerar_embedding

#=========================================================================================

CAMINHO_DB = 'vector_store'
NOME_COLECAO = 'fdss'

client_chroma = chromadb.PersistentClient( path = CAMINHO_DB )
colecao = client_chroma.get_or_create_collection( name=NOME_COLECAO )

#================================= Funcoes ================================================

#=============================== Bibliotecas ============================================

import chromadb
from src.embeddings import gerar_embedding, gerar_embedding_em_lote

#=========================================================================================

CAMINHO_DB = 'vector_store'
NOME_COLECAO = 'fdss'

client_chroma = chromadb.PersistentClient( path = CAMINHO_DB )
colecao = client_chroma.get_or_create_collection( name=NOME_COLECAO )

#================================= Funcoes ================================================

def indexar_chunks( chunks: list[dict], limpar: bool = True ):
    '''Esta função recebe a lista de chunks, gera os embeddings (em lotes) e grava no ChromaDB'''
    if not chunks:
        print( 'Nenhum chunk para indexar.' )
        return

    textos = [c['texto'] for c in chunks]
    embeddings = gerar_embedding_em_lote( textos, tipo_tarefa='RETRIEVAL_DOCUMENT' )

    # Só limpa depois de ter todos os embeddings: se a API falhar, o banco antigo continua intacto
    if limpar and colecao.count() > 0:
        colecao.delete( ids=colecao.get()['ids'] )

    colecao.add(
        ids=[c['id'] for c in chunks],
        embeddings=embeddings,
        documents=textos,
        metadatas=[{'produto': c['produto'], 'secao': c['secao']} for c in chunks],
    )
    print( f'{len( chunks )} chunks indexados no ChromaDB' )


def buscar_chunks_relevantes( pergunta: str, top_k: int = 5, filtro_produto: str = None ) -> list[dict]:
    '''Esta funcao busca os top k chunks mais relevantes, ou seja os semanticamente mais similares a pergunta.'''
    vetor_pergunta = gerar_embedding( pergunta, tipo_tarefa='RETRIEVAL_QUERY' )

    where = { 'produto': filtro_produto } if filtro_produto else None
    resultado = colecao.query( query_embeddings=[vetor_pergunta], n_results=top_k, where=where )

    chunks_encontrados = []
    for texto, meta, distancia in zip( resultado['documents'][0], resultado['metadatas'][0], resultado['distances'][0] ):
        chunks_encontrados.append( {'texto': texto, 'produto': meta['produto'], 'secao': meta['secao'], 'distancia': distancia} )

    return chunks_encontrados

#=========================================================================================

#=========================================================================================