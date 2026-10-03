#=============================== Bibliotecas ============================================

import os
from google import genai
from dotenv import load_dotenv
from src.vector_db import buscar_chunks_relevantes

#============================Definicao do Prompt do sistema===============================

load_dotenv()
client = genai.Client( api_key=os.getenv( 'GEMINI_API_KEY') )
print("VERSÃO GOOGLE GENAI:", __import__("google.genai").genai.__version__)
print("TEM INTERACTIONS:", hasattr(client, "interactions"))
MODELO_LLM = 'gemini-3.8-flash'

PROMPT_SISTEMA = 'Você é um assistente de segurança química de um laboratório de aulas práticas. Responda SOMENTE' \
'com base no CONTEXTO fornecido abaixo, extraído das Fichas de Dados de Segurança oficiais.' \
'' \
'Regras obrigatórias:' \
'1. Se a resposta não estiver no contexto, diga claramente que a informação não foi encontrada nas fichas de dados de segurança' \
'disponiveis e recomente consultor o responsavel tecnico pela segurança dos produtos quimicos.' \
'2. Nunca invente informacoes de seguranca, EPI, dosagem ou procedimento de emergencia.' \
'3. Sempre cite o nome do produto e da seao da ficha de dados de seguanca de onde tirou a informacao.' \
'4. Seja objetivo e claro, pensando em alguem que ode estar precisando da informacao com urgencia.'

#================================= Funcoes ================================================

def montar_prompt( pergunta: str, chunks: list[dict] ) -> str:
    ''' Essa funcao monta o input do usuario (contexto + pergunta)'''
    contexto = '\n\n'.join( f'[Produto: {c['produto']} | Seção: {c['secao']}]\n{c['texto']}' for c in chunks )

    return f'''
CONTEXTO: {contexto}

PERGUNTA DO FUNCIONÁRIO: {pergunta}'''

def responder_pergunta( pergunta: str, top_k: int = 5 ) -> dict:
    chunks = buscar_chunks_relevantes( pergunta, top_k=top_k )
    prompt = montar_prompt( pergunta, chunks )

    interaction = client.interactions.create( model=MODELO_LLM, input=prompt, system_instruction=PROMPT_SISTEMA, store=False )

    return { 'resposta': interaction.output_text, 'fontes': [{'produto': c['produto'], 'secao': c['secao']} for c in chunks]}


#=========================================================================================