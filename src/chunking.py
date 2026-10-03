#=============================== Bibliotecas ============================================

import re

#================ Definicao da divisao de Chunks - Por secao ============================
'''Como as FDSs sao dividas em secoes, onde cada secao trata especificamente de tema, 
pode-se realizar a divisao por secao'''

SECOES_FDS = [
    'Identificação',
    'Identificação de perigos',
    'Composição e informações sobre os ingredientes',
    'Medidas de primeiros-socorros',
    'Medidas de combate a incêndio',
    'Medidas de controle para derramamento ou vazamento',
    'Manuseio e armazenamento',
    'Controle de exposição e proteção individual',
    'Propriedades físico-químicas',
    'Estabilidade e reatividade',
    'Informações toxicológicas',
    'Informações ecológicas',
    'Considerações sobre destinação final',
    'Informações sobre transporte',
    'Informações sobre regulamentações',
    'Outras informações'
]

#================================= Funcoes ================================================

def dividir_por_secao( texto: str ) -> list[dict]:
    '''Esta funcao realiza a divisao da FDS pelas 16 secoes padroes que compoem uma FDS '''
    nomes = sorted( SECOES_FDS, key=len, reverse=True )
    padrao = r'(\d{1,2}\.\s*(?:' + '|'.join( nomes ) + r')[^\n]*)'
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
        if chunk.strip():
            chunks.append( chunk )
        # evita que o ultimo chunk so com overlap repetido
        if fim >= len ( palavras ):
            break

        inicio += tamanho_alvo - overlap
    return chunks

def gerar_chunks_fds( nome_produto : str, texto: str) -> list[dict]:
    '''Esta funcao gera uma lista final dos chunks com os metadados, de modo a deixa-los prontos para o embedding'''
    secoes = dividir_por_secao( texto )
    # se nao encontrar o padrao por secao, divide por tamanho (Fallback)
    if not secoes:
        secoes = [{'titulo': 'Documento completo', 'conteudo': texto}]

    chunks_finais = []
    contador = 0
    for secao in secoes:
        for sub in chunk_por_tamanho( secao['conteudo'] ):
            chunks_finais.append({
                'produto': nome_produto,
                'secao' : secao['titulo'],
                'texto': sub,
                'id': f'{nome_produto}__{secao["titulo"][:20]}__{idx}'.replace(' ', '_')
            })

            contador += 1

    return chunks_finais


#=========================================================================================