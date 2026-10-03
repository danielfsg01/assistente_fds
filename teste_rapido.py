# ================================= TESTE RÁPIDO ==========================================

import time
import pdfplumber
from pathlib import Path
import re
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from src.vector_db import colecao


# ================================ CONFIGURAÇÕES ==========================================

PASTA_DADOS = Path('dados')

SECOES_FDS = [
    'Identificação',
    'Composição e informações sobre os ingredientes',
    'Identificação de perigos',
    'Medidas de primeiros-socorros',
    'Medidas de combate a incêndio',
    'Medidas de controle para derramamento ou vazamento',
    'Manuseio e armazenamento',
    'Controle de exposição e proteção individual',
    'Propriedades físicas e químicas',
    'Estabilidade e reatividade',
    'Informações toxicológicas',
    'Informações ecológicas',
    'Considerações sobre destinação final',
    'Informações sobre transporte',
    'Informações sobre regulamentações',
    'Outras informações'
]


load_dotenv()

client_gemini = genai.Client(
    api_key=os.getenv('GEMINI_API_KEY')
)

MODELO_EMBEDDING = 'gemini-embedding-001'


# ================================ FUNÇÕES ================================================

def extrair_texto_pdf(caminho_pdf):

    texto = ''

    with pdfplumber.open(caminho_pdf) as pdf:

        for pagina in pdf.pages:

            texto_pagina = pagina.extract_text()

            if texto_pagina:
                texto += texto_pagina + '\n'

    return texto


def carregar_todas_fds():

    documentos = {}

    arquivos_pdf = list(PASTA_DADOS.glob('*.pdf'))

    for caminho_pdf in arquivos_pdf:

        nome_produto = caminho_pdf.stem

        texto = extrair_texto_pdf(caminho_pdf)

        documentos[nome_produto] = texto

        print(
            f'Extraido: {nome_produto} '
            f'({len(texto)} caracteres)'
        )

    return documentos


def dividir_por_secao(texto):

    padrao = (
        r'(\d{1,2}\.\s*(?:'
        + '|'.join(SECOES_FDS)
        + r')[^\n]*)'
    )

    partes = re.split(
        padrao,
        texto,
        flags=re.IGNORECASE
    )

    secoes = []

    for i in range(1, len(partes), 2):

        titulo = partes[i].strip()

        conteudo = partes[i + 1].strip()

        secoes.append(
            {
                'secao': titulo,
                'texto': conteudo
            }
        )

    return secoes


def chunk_por_tamanho(
    texto,
    tamanho=450,
    overlap=60
):

    palavras = texto.split()

    chunks = []

    inicio = 0

    while inicio < len(palavras):

        fim = inicio + tamanho

        chunk = ' '.join(
            palavras[inicio:fim]
        )

        if chunk.strip():

            chunks.append(chunk)

        inicio = fim - overlap

    return chunks


def gerar_chunks_fds(
    nome_produto,
    texto
):

    secoes = dividir_por_secao(texto)

    chunks_finais = []

    contador = 0

    for secao in secoes:

        texto_secao = secao['texto']

        chunks = chunk_por_tamanho(
            texto_secao,
            tamanho=450,
            overlap=60
        )

        for chunk in chunks:

            chunks_finais.append(
                {
                    'id': f'{nome_produto}_{contador}',
                    'produto': nome_produto,
                    'secao': secao['secao'],
                    'texto': chunk
                }
            )

            contador += 1

    return chunks_finais


# ================================ INÍCIO DO TESTE ========================================

if __name__ == '__main__':

    inicio_total = time.perf_counter()

    print('\n')
    print('=' * 40)
    print('        TESTE DO PIPELINE RAG')
    print('=' * 40)


    # -------------------------------------------------------------------------
    # 1. CARREGAR PDFs
    # -------------------------------------------------------------------------

    inicio = time.perf_counter()

    docs = carregar_todas_fds()

    fim = time.perf_counter()

    print(
        f'\nForam carregadas {len(docs)} FDSs.'
    )

    print(
        f'Tempo para carregar PDFs: '
        f'{fim - inicio:.2f} segundos'
    )


    # -------------------------------------------------------------------------
    # 2. GERAR CHUNKS
    # -------------------------------------------------------------------------

    inicio = time.perf_counter()

    todos_chunks = []

    for nome_produto, texto in docs.items():

        chunks = gerar_chunks_fds(
            nome_produto,
            texto
        )

        todos_chunks.extend(chunks)

    fim = time.perf_counter()

    print(
        f'\nTotal de chunks gerados: '
        f'{len(todos_chunks)}'
    )

    print(
        f'Tempo para gerar chunks: '
        f'{fim - inicio:.2f} segundos'
    )


    # -------------------------------------------------------------------------
    # 3. VERIFICAR CHROMADB
    # -------------------------------------------------------------------------

    quantidade_antes = colecao.count()

    print(
        f'\nDocumentos no ChromaDB antes da indexação: '
        f'{quantidade_antes}'
    )


    # -------------------------------------------------------------------------
    # 4. GERAR EMBEDDINGS EM LOTES
    # -------------------------------------------------------------------------

    textos = [
        chunk['texto']
        for chunk in todos_chunks
    ]

    TAMANHO_LOTE = 50

    # Espera de 65 segundos entre os lotes.
    # O limite informado pela API é de 100 requisições/minuto.
    ESPERA_ENTRE_LOTES = 65

    print(
        f'\nGerando embeddings para '
        f'{len(textos)} chunks...'
    )

    inicio = time.perf_counter()

    embeddings = []

    total_lotes = (
        len(textos) + TAMANHO_LOTE - 1
    ) // TAMANHO_LOTE

    for inicio_lote in range(
        0,
        len(textos),
        TAMANHO_LOTE
    ):

        fim_lote = (
            inicio_lote + TAMANHO_LOTE
        )

        textos_lote = textos[
            inicio_lote:fim_lote
        ]
        x

        numero_lote = (
            inicio_lote // TAMANHO_LOTE
        ) + 1

        print(
            f'\nLote {numero_lote}/{total_lotes}: '
            f'chunks {inicio_lote + 1} até '
            f'{min(fim_lote, len(textos))}'
        )

        inicio_lote_tempo = time.perf_counter()

        resposta = client_gemini.models.embed_content(
            model=MODELO_EMBEDDING,
            contents=textos_lote,
            config=types.EmbedContentConfig(
                task_type='RETRIEVAL_DOCUMENT'
            )
        )

        embeddings_lote = [
            embedding.values
            for embedding in resposta.embeddings
        ]

        embeddings.extend(
            embeddings_lote
        )

        fim_lote_tempo = time.perf_counter()

        print(
            f'Embeddings recebidos: '
            f'{len(embeddings_lote)}'
        )

        print(
            f'Tempo do lote: '
            f'{fim_lote_tempo - inicio_lote_tempo:.2f} segundos'
        )

        print(
            f'Total acumulado: '
            f'{len(embeddings)} embeddings'
        )

        # Não esperar depois do último lote.
        if fim_lote < len(textos):

            print(
                f'Aguardando '
                f'{ESPERA_ENTRE_LOTES} segundos '
                f'antes do próximo lote...'
            )

            time.sleep(
                ESPERA_ENTRE_LOTES
            )

    fim = time.perf_counter()

    print(
        f'\nEmbeddings gerados: '
        f'{len(embeddings)}'
    )

    print(
        f'Tempo total para gerar embeddings: '
        f'{fim - inicio:.2f} segundos'
    )


    # -------------------------------------------------------------------------
    # 5. VALIDAR QUANTIDADE DE EMBEDDINGS
    # -------------------------------------------------------------------------

    if len(embeddings) != len(todos_chunks):

        raise ValueError(
            f'Quantidade incorreta de embeddings: '
            f'{len(embeddings)} embeddings para '
            f'{len(todos_chunks)} chunks.'
        )

    print(
        'Quantidade de embeddings conferida com sucesso.'
    )


    # -------------------------------------------------------------------------
    # 6. LIMPAR CHROMADB
    # -------------------------------------------------------------------------

    if colecao.count() > 0:

        print(
            '\nLimpando documentos antigos do ChromaDB...'
        )

        ids_existentes = colecao.get()['ids']

        colecao.delete(
            ids=ids_existentes
        )

        print(
            'Documentos antigos removidos.'
        )


    # -------------------------------------------------------------------------
    # 7. PREPARAR DADOS PARA O CHROMADB
    # -------------------------------------------------------------------------

    ids = [
        chunk['id']
        for chunk in todos_chunks
    ]

    documentos = [
        chunk['texto']
        for chunk in todos_chunks
    ]

    metadatas = [
        {
            'produto': chunk['produto'],
            'secao': chunk['secao']
        }
        for chunk in todos_chunks
    ]


    # -------------------------------------------------------------------------
    # 8. INSERIR CHUNKS NO CHROMADB
    # -------------------------------------------------------------------------

    print(
        '\nInserindo chunks no ChromaDB...'
    )

    inicio = time.perf_counter()

    colecao.add(
        ids=ids,
        embeddings=embeddings,
        documents=documentos,
        metadatas=metadatas
    )

    fim = time.perf_counter()

    print(
        f'Tempo para inserir no ChromaDB: '
        f'{fim - inicio:.2f} segundos'
    )

    quantidade_depois = colecao.count()

    print(
        f'Documentos no ChromaDB depois da indexação: '
        f'{quantidade_depois}'
    )


    # -------------------------------------------------------------------------
    # 9. TESTE DE RETRIEVAL
    # -------------------------------------------------------------------------

    pergunta = 'Qual é o nome do produto?'

    print(
        f'\nPergunta utilizada: '
        f'"{pergunta}"'
    )


    # -------------------------------------------------------------------------
    # 10. EMBEDDING DA PERGUNTA
    # -------------------------------------------------------------------------

    inicio = time.perf_counter()

    resposta_pergunta = client_gemini.models.embed_content(
        model=MODELO_EMBEDDING,
        contents=pergunta,
        config=types.EmbedContentConfig(
            task_type='RETRIEVAL_QUERY'
        )
    )

    vetor_pergunta = (
        resposta_pergunta
        .embeddings[0]
        .values
    )

    fim = time.perf_counter()

    print(
        f'\n1. Embedding da pergunta: '
        f'{fim - inicio:.2f} segundos'
    )


    # -------------------------------------------------------------------------
    # 11. BUSCA NO CHROMADB
    # -------------------------------------------------------------------------

    inicio = time.perf_counter()

    resultado = colecao.query(
        query_embeddings=[vetor_pergunta],
        n_results=5
    )

    fim = time.perf_counter()

    print(
        f'2. Busca no ChromaDB: '
        f'{fim - inicio:.2f} segundos'
    )


    # -------------------------------------------------------------------------
    # 12. MOSTRAR RESULTADOS
    # -------------------------------------------------------------------------

    documentos_encontrados = (
        resultado['documents'][0]
    )

    metadatas_encontradas = (
        resultado['metadatas'][0]
    )

    distancias = (
        resultado['distances'][0]
    )

    print(
        f'\nChunks recuperados: '
        f'{len(documentos_encontrados)}'
    )


    for i, (
        texto,
        metadata,
        distancia
    ) in enumerate(
        zip(
            documentos_encontrados,
            metadatas_encontradas,
            distancias
        ),
        start=1
    ):

        print(
            f'\n===== RESULTADO {i} ====='
        )

        print(
            f"Produto: {metadata['produto']}"
        )

        print(
            f"Seção: {metadata['secao']}"
        )

        print(
            f'Distância: {distancia}'
        )

        print(
            f'Quantidade de caracteres: '
            f'{len(texto)}'
        )

        print('Texto:')

        print(texto)


    # -------------------------------------------------------------------------
    # 13. TEMPO TOTAL
    # -------------------------------------------------------------------------

    fim_total = time.perf_counter()

    print('\n')
    print('=' * 40)

    print(
        f'Tempo total do teste: '
        f'{fim_total - inicio_total:.2f} segundos'
    )

    print(
        'TESTE FINALIZADO'
    )

    print('=' * 40)


