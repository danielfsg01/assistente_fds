#=============================== Bibliotecas ============================================

import re

#================ Definicao da divisao de Chunks - Por secao ============================
'''Como as FDSs sao dividas em secoes, onde cada secao trata especificamente de tema, 
pode-se realizar a divisao por secao'''

SECOES_FDS = [
'IDENTIFICAÇÃO', 'COMPOSIÇÃO', 'IDENTIFICAÇÃO DE PERIGOS', 'PRIMEIROS SOCORROS',
'MEDIDAS DE COMBATE A INCÊNDIO', 'MEDIDAS DE CONTROLE PARA DERRAMAMENTO',
'MANUSEIO E ARMAZENAMENTO', 'CONTROLE DE EXPOSIÇÃO', 'PROPRIEDADES FÍSICO-QUÍMICAS',
'ESTABILIDADE E REATIVIDADE', 'INFORMAÇÕES TOXICOLÓGICAS', 'INFORMAÇÕES ECOLÓGICAS',
'CONSIDERAÇÕES SOBRE DESTINAÇÃO', 'INFORMAÇÕES SOBRE TRANSPORTE',
'REGULAMENTAÇÕES', 'OUTRAS INFORMAÇÕES',
]

#================================= Funcoes ================================================

def dividir_por_secao( texto: str ) -> list[dict]:
    '''Esta funcao realiza a divisao da FDS pelas 16 secoes padroes que compoem uma FDS '''
    padrao = r'( \d{1,2}\.\s*(?:' + '|'.join( SECOES_FDS ) + r' )[^\n]*)'
    partes = re.split( padrao, texto, flags=re.IGNORECASE ) #flags ignora maiusculas ou minisculas ao comparar
    secoes = []

    for i in range( 1, len( partes ) - 1, 2 ):
        titulo = partes[i].strip()
        conteudo = partes[i + 1].strip()
        secoes.append( {'titulo': titulo, 'conteudo': conteudo} )
    return secoes

def chunk_por_tamanho( texto: str, tamanho_alvo: int = 450, overlap: int = 60 ) -> list[str]:
    '''Esta funcao ia dividir um texto em chunks de certo tamanho alvo, com um overlap entre os textos para garantir contexto'''
    palavras = texto.split()
    chunks = []
    inicio = 0
    while inicio < len( palavras ):
        fim = inicio + tamanho_alvo
        chunk = ' '.join( palavras[inicio:fim] )
        chunks.append( chunk )
        inicio += tamanho_alvo - overlap
    return chunks

def gerar_chunks_fds( nome_produto : str, texto: str) -> list[dict]:
    '''Esta funcao gera uma lista final dos chunks com os metadados, de modo a deixa-los prontos para o embedding'''
    secoes = dividir_por_secao( texto )
    # se nao encontrar o padrao por secao, divide por tamanho (Fallback)
    if not secoes:
        secoes = [{'titulo': 'Documento completo', 'conteudo': texto}]

    chunks_finais = []
    for secao in secoes:
        sub_chunks = chunk_por_tamanho( secao['conteudo'] )
        for idx, sub in enumerate( sub_chunks ):
            chunks_finais.append({
                'produto': nome_produto,
                'secao' : secao['titulo'],
                'texto': sub,
                'id': f'{nome_produto}__{secao["titulo"][:20]}__{idx}'.replace(' ', '_')
            })

    return chunks_finais


#=========================================================================================