# rodar toda vez que adicionar ou atualizar um FDS

#=============================== Bibliotecas ============================================

from src.ingestao import carregar_todas_fds
from src.chunking import gerar_chunks_fds
from src.vectordb import indexar_chunks

#================================= Funcoes ================================================

def main():
    documentos = carregar_todas_fds('dados/fds_pdf')

    todos_chunks = []
    for nome_produto, texto in documentos.items():
        chunks = gerar_chunks_fds( nome_produto, texto )
        todos_chunks.extend( chunks )
        print( f'{nome_produto}: {len( todos_chunks )} chunks gerados.' )

        indexar_chunks( todos_chunks )
        print( f'\nIndexacao concluida. Total: {len( todos_chunks )} chunks no banco vetorial.')


#=========================================================================================

if __name__ == '__main__':
    main()