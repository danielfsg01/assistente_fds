#=============================== Bibliotecas ============================================

import pdfplumber
from pathlib import Path
import re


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
    for arquivo in Path( pasta ).glob( '*.pdf' ):
        nome_produto = arquivo.stem
        texto = extrair_texto_pdf( str( arquivo ) )
        documentos[nome_produto] = texto
        print( f'Extraido: {nome_produto} ( {len( texto )} caracteres )' )
    return documentos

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

def dividir_por_secao( texto: str ) -> list[dict]:
    '''Esta funcao realiza a divisao da FDS pelas 16 secoes padroes que compoem uma FDS '''
    padrao = r'(\d{1,2}\.\s*(?:' + '|'.join(SECOES_FDS) + r')[^\n]*)'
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

if __name__ == '__main__':

    docs = carregar_todas_fds()

    print(f'\nForam carregadas {len(docs)} FDSs.')

    texto_acido = docs['fds_solucao_acido_sulfurico']

    secoes = dividir_por_secao(texto_acido)

    print(f'\nForam encontradas {len(secoes)} seções.')

    for secao in secoes:
        print(f"\n--- {secao['titulo']} ---")
        print(secao['conteudo'][:200])

chunks = gerar_chunks_fds(
    'fds_solucao_acido_sulfurico',
    texto_acido
)

print(f'Total de chunks: {len(chunks)}')


resultados = buscar_chunks_relevantes(
        'Qual é o nome do produto?',
        top_k=5
    )

for i, resultado in enumerate(resultados, 1):

    print(f'\n===== RESULTADO {i} =====')
    print('Produto:', resultado['produto'])
    print('Seção:', resultado['secao'])
    print('Texto:', resultado['texto'][:500])



