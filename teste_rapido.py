from src.rag_pipeline import responder_pergunta

resultado = responder_pergunta( 'O que fazer em caso de contato de ácido sulfúrico com a pele?' )
print( resultado['resposta'] )
print( '\nFontes consultadas:', resultado['fontes'] )