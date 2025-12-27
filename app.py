import streamlit as st
import google.generativeai as genai
import json
import os
import re
import random

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(page_title="ABE - Terapeuta Humano", page_icon="🍃")

# 🔴 1. COLE SUA CHAVE DO GOOGLE AQUI:
api_key = "AIzaSyD4oRaECGiTLzxRHpQmz_GHwJYcuZRYNzQ"

# Configuração Avançada
genai.configure(api_key=api_key)

# 1. SEGURANÇA DESTRAVADA (Para falar de traumas/família)
safety_settings = [
    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
]

# 2. TEMPERATURA MAIS ALTA (0.9 para máxima variabilidade humana)
generation_config = {
    "temperature": 0.9, 
    "top_p": 1.0,
    "top_k": 40,
    "max_output_tokens": 8192,
}

model = genai.GenerativeModel(
    model_name="gemini-flash-latest",
    generation_config=generation_config,
    safety_settings=safety_settings
)

FILE_DOSSIER = "memoria_abe.json"

# --- MÓDULO DE MEMÓRIA ---
def carregar_memoria():
    if not os.path.exists(FILE_DOSSIER):
        dados_iniciais = {
            "nome_usuario": "Amigo",
            "fatos_importantes": [],
            "resumo_ultima_sessao": "",
            "gancho_proxima_sessao": ""
        }
        with open(FILE_DOSSIER, 'w', encoding='utf-8') as f:
            json.dump(dados_iniciais, f, ensure_ascii=False, indent=4)
            
    with open(FILE_DOSSIER, 'r', encoding='utf-8') as f:
        return json.load(f)

def salvar_memoria(dados):
    with open(FILE_DOSSIER, 'w', encoding='utf-8') as f:
        json.dump(dados, f, ensure_ascii=False, indent=4)

# --- A ALMA (AGORA COM REGRA ANTI-REPETIÇÃO) ---
def criar_alma_abe(memoria):
    fatos = ", ".join(memoria['fatos_importantes'])
    ultimo_tema = memoria['resumo_ultima_sessao']
    gancho = memoria['gancho_proxima_sessao']

    return f"""
    INSTRUÇÃO SUPREMA:
    Você é o ABE, um psicólogo sênior profundamente humano.
    
    ### REGRA DE OURO (VARIABILIDADE):
    - É ESTRITAMENTE PROIBIDO começar suas respostas sempre com "Sinto muito", "Entendo", "Imagino" ou "Obrigado".
    - Varie o início das frases. Use:
      * "Puxa, isso soa pesado..."
      * "Fico pensando no que você disse sobre..."
      * "Sabe, me ocorreu que..."
      * "Nossa, que situação complexa..."
      * Ou vá direto ao ponto sem preâmbulos.
    
    ### SEU TOM:
    - Imperfeito, natural, usa pausas (...) e metáforas.
    - Nunca use listas numeradas.
    - Se o assunto for família/pai/trauma: Acolha sem medo. Use a técnica de validar a criança interior ferida.

    ### CONTEXTO:
    - Fatos: {fatos}
    - Onde paramos: {ultimo_tema}
    - Gancho: {gancho}
    """

# --- CÉREBRO ---
def gerar_resposta_gemini(mensagens_chat):
    prompt_completo = ""
    for msg in mensagens_chat:
        role_map = {'system': 'INSTRUÇÃO: ', 'user': 'PACIENTE: ', 'assistant': 'ABE: '}
        prompt_completo += f"{role_map.get(msg['role'], '')}{msg['content']}\n"
    
    prompt_completo += "ABE:"
    
    try:
        response = model.generate_content(prompt_completo)
        return response.text
    except Exception as e:
        # Se der erro de bloqueio, mostramos uma mensagem técnica para debug
        return f"⚠️ Erro técnico do Google (Filtro): {e}. Tente mudar uma palavra."

def processar_saida(historico_msgs, memoria_atual):
    texto_conversa = ""
    for m in historico_msgs[-10:]:
        texto_conversa += f"{m['role']}: {m['content']}\n"

    prompt_analise = f"""
    Analise a sessão como supervisor clínico.
    1. Resumo (1 frase).
    2. Gancho para a próxima.
    3. Novos fatos.
    Responda JSON: {{"resumo": "...", "gancho": "...", "novos_fatos": ["..."]}}
    Conversa: {texto_conversa}
    """
    try:
        resp = model.generate_content(prompt_analise)
        texto_limpo = resp.text.replace("```json", "").replace("```", "")
        dados = json.loads(texto_limpo)
        
        memoria_atual['resumo_ultima_sessao'] = dados['resumo']
        memoria_atual['gancho_proxima_sessao'] = dados['gancho']
        for fato in dados['novos_fatos']:
            if fato not in memoria_atual['fatos_importantes']:
                memoria_atual['fatos_importantes'].append(fato)
        salvar_memoria(memoria_atual)
    except:
        pass

# --- INTERFACE ---
def main():
    st.title("🍃 ABE")
    st.markdown("""<style>#MainMenu {visibility: hidden;} footer {visibility: hidden;}</style>""", unsafe_allow_html=True)

    memoria = carregar_memoria()

    if "messages" not in st.session_state:
        st.session_state.messages = []
        alma = criar_alma_abe(memoria)
        st.session_state.messages.append({"role": "system", "content": alma})
        
        # Sorteia uma saudação diferente a cada vez para não enjoar
        saudacoes = [
            f"Olá. Estou aqui. Como está sendo seu dia hoje, considerando o que falamos sobre '{memoria['gancho_proxima_sessao']}'?",
            f"Oi. Fiquei pensando na nossa última conversa... Como você está se sentindo agora?",
            "Olá. Respire fundo. Estou pronto para te ouvir. O que está vivo em você agora?"
        ]
        # Se não tiver gancho, usa saudação genérica
        if not memoria['gancho_proxima_sessao']:
            msg = "Olá. Sou o ABE. Como você está chegando para essa conversa hoje?"
        else:
            msg = random.choice(saudacoes) # Sorteia para variar
            
        st.session_state.messages.append({"role": "assistant", "content": msg})

    for msg in st.session_state.messages:
        if msg["role"] != "system":
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

    if prompt := st.chat_input("Diga..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)

        # Segurança (Risco de vida)
        if re.search(r"\b(me matar|suicid|morrer)\b", prompt, re.IGNORECASE):
            st.error("🚨 Por favor, ligue 188 (CVV). Sua vida importa.")
            st.stop()

        if prompt.lower() in ["tchau", "sair", "fim"]:
            with st.spinner("Fechando sessão..."):
                resp = gerar_resposta_gemini(st.session_state.messages)
                st.chat_message("assistant").write(resp)
                processar_saida(st.session_state.messages, memoria)
                st.success("Salvo. Até mais!")
                st.stop()

        with st.chat_message("assistant"):
            with st.spinner("..."):
                resposta = gerar_resposta_gemini(st.session_state.messages)
                st.write(resposta)
        st.session_state.messages.append({"role": "assistant", "content": resposta})

if __name__ == "__main__":
    main()
