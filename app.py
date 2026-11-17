#================================== Bibliotecas ============================================

import streamlit as st
from src.rag_pipeline import responder_pergunta
import base64

#===================================== Layout ==============================================

st.set_page_config( page_title='Assistente de FISPQ', page_icon='🧪' )
st.title( '🧪 Assistente de Segurança Química' )
st.caption( 'Consulte as Fichas de Dados de Segurança de Produtos Químicos (FDSs) do laboratório.' )

# Carrega a imagem
with open('image/laboratorio.jpg', 'rb') as f:
    imagem = base64.b64encode(f.read()).decode()

# aplica como imagem de fundo
st.markdown(
    f'''
    <style>
    .stApp {{
        background-image:
            linear-gradient(
                rgba(0, 0, 0, 0.75),
                rgba(0, 0, 0, 0.75)
            ),
            url('data:image/jpeg;base64,{imagem}');

        background-size: cover;
        background-position: center;
        background-attachment: fixed;
    }}
    </style>
    ''',
    unsafe_allow_html=True
)

#================================= Interacao ===============================================

if 'historico' not in st.session_state:
    st.session_state.historico = []

pergunta = st.chat_input( 'Digite sua pergunta sobre um produto químico...' )

for msg in st.session_state.historico:
    with st.chat_message( msg['papel'] ):
        st.markdown( msg['conteudo'] )

if pergunta:
    st.session_state.historico.append( {'papel': 'user', 'conteudo': pergunta} )
    with st.chat_message('user'):
        st.markdown( pergunta )

    with st.chat_message( 'assistant' ):
        with st.spinner( 'Consultando as FDSs...' ):
            try:
                resultado = responder_pergunta( pergunta, top_k=5 )
                st.markdown( resultado['resposta'] )

                if resultado['chunks']:
                    with st.expander( 'Ver trechos recuperados' ):
                        for c in resultado['chunks']:
                            st.markdown( f'**{c['produto']} · {c['secao']}** (distância {c['distancia']:.2f})' )
                            st.text( c['texto'][:600] )
                st.session_state.historico.append( {'papel': 'assistant', 'conteudo': resultado['resposta']} )

            except Exception as e:
                erro = str(e) 
                
                if '503' in erro or 'UNAVAILABLE' in erro:
                    mensagem = ( '⚠️ **Serviço temporariamente indisponível.**\n\n'
                                'O serviço de inteligência artificial está '
                                'temporariamente sobrecarregado. '
                                'Por favor, tente novamente em alguns instantes.' )
                
                else:
                    mensagem = ( '⚠️ **Não foi possível processar sua pergunta.**\n\n'
                                'Ocorreu um erro ao consultar o serviço. '
                                'Tente novamente em alguns instantes.' )
                st.warning(mensagem)
                st.session_state.historico.append( { 'papel': 'assistant', 'conteudo': mensagem } )
#==============================================================================================