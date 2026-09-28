#================================== Bibliotecas ============================================

import streamlit as st
from src.rag_pipeline import responder_pergunta

#===================================== Layout ==============================================

st.set_page_config( page_title='Assistente de FISPQ', page_icon='■' )
st.title( '■ Assistente de Segurança Química' )
st.caption( 'Consulte as Fichas de Informações de Segurança de Produtos Químicos (FISPQ) da unidade' )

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
        with st.spinner( 'Consultando as FISPQs...' ):
            resultado = responder_pergunta( pergunta, top_k=5 )
            st.markdown( resultado['resposta'] )

            if resultado['fontes']:
                fontes_texto = ', '.join( f'{f['produto']} ({f['secao']})' for f in resultado['fontes'] )
                st.caption( f'■ Fontes consultadas: {fontes_texto}' )
    st.session_state.historico.append( {'papel': 'assistant', 'conteudo': resultado['resposta']} )

#===============================================================================================