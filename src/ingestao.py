#=============================== Bibliotecas ============================================

import pdfplumber
from pathlib import Path

#================================= Funcoes ==============================================

def extrair_texto_pdf( caminho_pdf: str ) -> str:
    '''Esta funcao ira extrair todo o texto de todas paginas da FDS'''
    texto_completo = []
    with pdfplumber.open( caminho_pdf ) as pdf:
        for pagina in pdf.pages:
            texto = pagina.extract_text() or ''
            texto_completo.append( texto )
    return '\n'.join( texto_completo )

def carregar_todas_fds( pasta: str ='dados/' ) -> dict:
    '''Esta funcao carrega todos os PDF da pasta dados, com as FDSs, e retorna (nome do produto : texto).'''
    documentos = {}
    for arquivo in sorted( Path( pasta ).glob( '*.pdf' ) ):
        nome_produto = arquivo.stem
        texto = extrair_texto_pdf( str( arquivo ) )
        documentos[nome_produto] = texto
        print( f'Extraido: {nome_produto} ( {len( texto )} caracteres )' )
    return documentos

#=========================================================================================

if __name__ == '__main__':
    docs = carregar_todas_fds()
    print( f'\nForam carregadas {len( docs )} FDSs.' )