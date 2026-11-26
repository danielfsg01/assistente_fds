# 🧪 Assistente de Segurança Química (FDS)

O Assistente de consulta às **Fichas de Dados de Segurança (FDS)** de produtos químicos de um laboratório de aulas práticas foi criado com o intuito de facilitar e agilizar às consultas dos usuários do laboratório sobre dúvidas de segurança dos produtos químicos. O usuário faz uma pergunta em linguagem natural (por exemplo, *"Quais EPIs devo usar com o ácido nítrico?"*) e recebe uma resposta baseada **somente** nas FDSs oficiais do banco de dados, com indicação do produto e da seção de onde a informação foi tirada.

O projeto usa **RAG** (Retrieval-Augmented Generation): as FDSs são divididas em documentos (seções das FDSs), convertidas em vetores e guardadas em um banco vetorial. A cada pergunta, os trechos mais relevantes são recuperados e enviados ao modelo de linguagem como contexto.

## 1) Como funciona

```
PDFs das FDSs ──► extração de texto ──► divisão por seção ──► embeddings ──► ChromaDB
                                                                                 │
Pergunta ──► embedding da pergunta ──► busca dos top-k trechos ◄─────────────────┘
                                              │
                                              ▼
                         Gemini (Interactions API) ──► resposta + fontes ──► Streamlit
```

1. **Ingestão:** o `pdfplumber` extrai o texto de cada PDF.
2. **Chunking:** o texto é dividido pelas 16 seções padrão da FDS (ABNT NBR 14725). Seções longas são subdivididas em trechos de 450 palavras com 60 de sobreposição (overlap). Se nenhuma seção for detectada, o documento é dividido apenas por tamanho.
3. **Embeddings:** cada trecho vira um vetor com o modelo gemini-embedding-001. O texto enviado ao modelo leva o prefixo `Produto: ... / Seção: ...`, para que a seção 8 (EPIs) de um produto não fique idêntica à de outro. O texto guardado no banco continua puro.
4. **Banco vetorial:** os vetores são salvos no ChromaDB (pasta `vector_store/`), junto com os metadados `produto` e `secao`.
5. **Resposta:** a pergunta é convertida em vetor, os 5 trechos mais próximos são recuperados e o `gemini-3.8-flash` responde seguindo regras de segurança (não inventar informações, citar produto e seção, indicar o responsável técnico quando a resposta não está nas fichas).
6. **Abstenção:** se um limiar de distância estiver definido (`LIMIAR_DISTANCIA` em `src/rag_pipeline.py`) e o melhor trecho estiver mais longe que ele, o assistente responde que a informação não foi encontrada sem chamar o modelo. O limiar vem desativado (`None`) até ser calibrado com `calibrar_limiar.py`.
7. **Transparência:** o app mostra, em "Ver trechos recuperados", os trechos usados na resposta e a distância de cada um.

## 2) Estrutura do projeto

```
assistente_fds/
├── app.py                        # interface Streamlit
├── indexar.py                    # lê os PDFs e (re)cria o banco vetorial
├── avaliar_retrieval.py          # Hit@k, MRR e nDCG@5 sobre o golden set
├── avaliar_respostas.py          # fidelidade (LLM como juiz), citação, números e abstenção
├── calibrar_limiar.py            # sugere o limiar de abstenção a partir do golden set
├── avaliacao/
│   ├── golden_set.jsonl.py       # perguntas de referência (em construção)
│   ├── diagnostico_retrievalo.py # resultado das perguntas de referência (em construção)
├── src/
│   ├── ingestao.py               # extração de texto dos PDFs
│   ├── chunking.py               # divisão por seção e por tamanho
│   ├── embeddings.py             # geração de embeddings (individual e em lote)
│   ├── vector_db.py              # ChromaDB: indexar e buscar
│   └── rag_pipeline.py           # monta o prompt e chama o Gemini
├── dados/                        # PDFs das FDSs
├── image/
│   └── laboratorio.jpg           # imagem de fundo do app
├── vector_store/                 # banco vetorial (gerado automaticamente)
├── .env            
└── README.md
```

## 3) Requisitos

- Python 3.10 ou superior (desenvolvido em 3.13)
- Uma chave da API do Gemini ([Google AI Studio](https://aistudio.google.com/apikey))
- `google-genai` na versão **2.3.0 ou superior**, necessária para a Interactions API (`client.interactions.create`)

## 4) Instalação

```bash
git clone <url-do-repositorio>
cd assistente_fds

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -U google-genai chromadb streamlit pdfplumber python-dotenv
```

Crie um arquivo `.env` na raiz do projeto:

```
GEMINI_API_KEY=sua_chave_aqui
```

Cada linha do `.env` deve seguir o formato `NOME=valor`. Linhas soltas ou comentários sem `#` geram o aviso `python-dotenv could not parse statement` e podem impedir a leitura da chave.

## 5) Uso

### 1. Adicionar as FDSs

Coloque os PDFs na pasta `dados/`. O nome do arquivo (sem `.pdf`) é usado como nome do produto nas respostas e nas fontes, então prefira nomes descritivos, como `fds_solucao_acido_nitrico.pdf`.

### 2. Indexar

```bash
python indexar.py
```

Rode este comando **sempre que adicionar, remover ou atualizar uma FDS**. O script apaga o conteúdo anterior da coleção e indexa tudo de novo, mas só depois de receber todos os embeddings. Se a API falhar no meio do processo, o banco antigo continua intacto.

A geração de embeddings é feita em lotes de 50 trechos, com 65 segundos de pausa entre os lotes, para respeitar o limite de 100 requisições por minuto da API. Por isso a indexação pode levar alguns minutos. Os valores ficam em `src/embeddings.py` (`TAMANHO_LOTE` e `ESPERA_ENTRE_LOTES`) e podem ser ajustados conforme o seu plano.

### 3. Abrir o assistente

```bash
streamlit run app.py
```

Execute sempre **a partir da raiz do projeto**, porque os caminhos `vector_store/` e `image/` são relativos.

## 6) Personalização

| O que mudar | Onde |
|---|---|
| Regras e tom do assistente | `PROMPT_SISTEMA` em `src/rag_pipeline.py` |
| Modelo de linguagem | `MODELO_LLM` em `src/rag_pipeline.py` |
| Quantidade de trechos recuperados | `top_k` em `responder_pergunta` (padrão 5) |
| Tamanho e sobreposição dos trechos | `chunk_por_tamanho` em `src/chunking.py` |
| Escurecimento do fundo | valor `0.75` nos dois `rgba(0, 0, 0, ...)` em `app.py` (0 a 1) |

## 7) Limitações

- **Só lê PDFs com texto selecionável.** FDSs escaneadas (imagem) precisariam de OCR.
- **A divisão por seção depende dos títulos.** A detecção espera títulos no padrão `N. Título` (por exemplo, `4. Medidas de primeiros-socorros`). FDSs com numeração ou nomes diferentes caem no fallback, que divide apenas por tamanho e perde a informação da seção nas fontes.
- **O assistente responde apenas com o que está nas fichas.** Ele é uma ferramenta de consulta rápida e **não substitui** a leitura da FDS completa nem a orientação do responsável técnico pela segurança química. Em emergências, siga os procedimentos oficiais do laboratório.
- **Dependência de serviço externo.** O app precisa de acesso à API do Gemini. Em caso de indisponibilidade (erro 503), ele mostra uma mensagem pedindo para tentar novamente.
- Cada pergunta é tratada de forma independente: o assistente não usa o histórico da conversa para interpretar perguntas de acompanhamento.

## 8) Próximos passos

- **Ampliar o golden set** (meta de 40 a 60 perguntas, incluindo fora do escopo, ambíguas).
- **Rodar** o `avaliar_respostas.py`, calibrar o juiz com base na conferência manual e fazer a tabela de resultados.
- **Adicionar mais FDSs** de produtos químicos.
- **Fazer o deploy** do assistente.
