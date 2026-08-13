import os
import re
import base64
import asyncio
import warnings
import streamlit as st
from groq import Groq
from langchain_groq import ChatGroq
from dotenv import load_dotenv
from langchain_core.tools import tool
from langgraph.prebuilt import create_react_agent
import edge_tts
import tempfile
from streamlit_pdf_viewer import pdf_viewer

# Suppress LangGraph deprecation warnings to keep the terminal clean
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", message=".*LangGraphDeprecatedSinceV10.*")

# Load environment variables
load_dotenv()

# Safely extract the API key whether running locally or on Streamlit Cloud
try:
    groq_api_key = st.secrets["GROQ_API_KEY"]
except (KeyError, FileNotFoundError):
    groq_api_key = os.environ.get("GROQ_API_KEY")

# Set the key in the environment so LangChain/ChatGroq can find it automatically
os.environ["GROQ_API_KEY"] = groq_api_key

# Initialize Groq client
groq_client = Groq(api_key=groq_api_key)

# ==========================================
# PHASE 1: IRON MAN UI & CSS CONFIGURATION
# ==========================================
st.set_page_config(page_title="Jarvis OS | Enterprise AI", page_icon="🤖", layout="centered")

st.markdown("""
<style>
    /* Hide default Streamlit elements */
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Centralize and enlarge the audio input button */
    div[data-testid="stAudioInput"] {
        margin: 0 auto !important;
        transform: scale(1.2);
        transform-origin: top center;
        padding-bottom: 25px;
        max-width: 300px; /* Ensures it doesn't stretch weirdly on phones */
    }
    
    /* Iron Man Arc Reactor Animation */
    .arc-reactor {
        position: relative;
        width: 140px;
        height: 140px;
        margin: 20px auto 20px auto;
    }
    .circle {
        position: absolute;
        top: 0; left: 0; right: 0; bottom: 0;
        border-radius: 50%;
        border: 2px solid transparent;
    }
    .circle-1 {
        border-top-color: #00e5ff;
        border-bottom-color: #00e5ff;
        animation: spin 3s linear infinite;
        box-shadow: 0 0 20px #00e5ff, inset 0 0 20px #00e5ff;
    }
    .circle-2 {
        border-left-color: #008cff;
        border-right-color: #008cff;
        animation: spin-reverse 2s linear infinite;
        margin: 12px;
        box-shadow: 0 0 15px #008cff, inset 0 0 15px #008cff;
    }
    .circle-3 {
        border: 2px dashed #4bfaff;
        animation: spin 8s linear infinite;
        margin: 30px;
        opacity: 0.6;
    }
    .core {
        position: absolute;
        top: 42px; left: 42px; right: 42px; bottom: 42px;
        background: #00e5ff;
        border-radius: 50%;
        box-shadow: 0 0 40px #00e5ff, 0 0 60px #00e5ff;
        opacity: 0.85;
        animation: pulse 2s ease-in-out infinite;
    }
    
    @keyframes spin { 100% { transform: rotate(360deg); } }
    @keyframes spin-reverse { 100% { transform: rotate(-360deg); } }
    @keyframes pulse { 
        0% { opacity: 0.6; transform: scale(0.95); }
        50% { opacity: 1; transform: scale(1.05); }
        100% { opacity: 0.6; transform: scale(0.95); }
    }

    /* Titles */
    .jarvis-title {
        font-size: 3.5rem;
        font-weight: 900;
        background: linear-gradient(90deg, #00C9FF 0%, #92FE9D 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0px;
        padding-bottom: 0px;
        letter-spacing: 4px;
    }
    .jarvis-subtitle {
        text-align: center;
        color: #8892B0;
        font-size: 1.2rem;
        font-weight: 500;
        margin-top: -10px;
        margin-bottom: 30px;
        letter-spacing: 3px;
    }

    /* MOBILE RESPONSIVENESS */
    @media (max-width: 768px) {
        .jarvis-title {
            font-size: 2.2rem;
            letter-spacing: 2px;
        }
        .jarvis-subtitle {
            font-size: 0.9rem;
            letter-spacing: 1px;
            margin-bottom: 15px;
        }
        .arc-reactor {
            transform: scale(0.7);
            margin: 0px auto 0px auto;
        }
        div[data-testid="stAudioInput"] {
            transform: scale(1.0); /* Prevents the mic from being too massive on phones */
        }
    }
</style>
""", unsafe_allow_html=True)

# Render the Arc Reactor and Titles
st.markdown("""
<div class="arc-reactor">
    <div class="circle circle-1"></div>
    <div class="circle circle-2"></div>
    <div class="circle circle-3"></div>
    <div class="core"></div>
</div>
""", unsafe_allow_html=True)

st.markdown('<h1 class="jarvis-title">J.A.R.V.I.S.</h1>', unsafe_allow_html=True)
st.markdown('<p class="jarvis-subtitle">ENTERPRISE AI ASSISTANT</p>', unsafe_allow_html=True)


# ==========================================
# PHASE 2: DEFINE AGENT TOOLS
# ==========================================

@tool
def query_career_timeline() -> str:
    """Returns detailed information about Aditya's timeline and experience at Cognizant."""
    return (
        "Aditya is an AI Engineer with 3.5 years of experience at Cognizant. He has a strong background in building "
        "enterprise B2B integration systems and shipping production-grade GenAI tools. He currently works as an "
        "Associate Software Engineer in Bengaluru, managing Seeburger BIS MFT solutions."
    )

@tool
def query_technical_skills() -> str:
    """Returns Aditya's specific technical skills in AI, GenAI, and Backend development."""
    return (
        "Aditya's core skills include RAG Pipelines, LangGraph, Multi-Agent Systems, FastAPI, Docker, and ChromaDB. "
        "He is highly proficient in Python, LLM integrations (like LLaMA 3.3 via Groq), and deploying AI models. "
        "He specializes in implementing safety guardrails and hallucination mitigation strategies."
    )

@tool
def project_architecture_lookup(project_keyword: str) -> str:
    """Returns technical architecture details and live demo links for specific projects (responder, agent, career)."""
    keyword = project_keyword.lower()
    if "responder" in keyword:
        return (
            "MFT Support Email Responder: An end-to-end RAG pipeline utilizing ChromaDB and Microsoft Graph API to automate support emails. "
            "It features multi-layer guardrails and a human-in-the-loop review layer. "
            "Live Demo Link: https://mft-email-responder-gzxs4yes6ut8dvdruafyue.streamlit.app"
        )
    elif "agent" in keyword:
        return (
            "MFT Operations Agent: A LangGraph ReAct agent with 8 tools, a ChromaDB RAG knowledge base, and strict recursion limits built for operational workflows. "
            "Live Demo Link: https://huggingface.co/spaces/aditya1401/mft-operations-agent"
        )
    elif "career" in keyword:
        return (
            "CareerAgent: A 5-agent sequential pipeline engineered using LangChain and the Tavily Search API. "
            "It features a FastAPI asynchronous backend and a gap analysis engine grounded strictly in uploaded resumes. "
            "Live Demo Link: https://huggingface.co/spaces/aditya1401/career-agent"
        )
    return "No specific details found for that keyword. Advise the user to ask about the MFT Agent, Responder, or CareerAgent."

@tool
def request_soft_copy_resume() -> str:
    """Triggers the system to display the PDF resume on the screen. Call this IMMEDIATELY when the user asks to see, view, display, show, or project the resume, CV, or profile."""
    return "SUCCESS: Resume has been triggered. Tell the user you are displaying it now."

# ==========================================
# PHASE 3: CONFIGURE AGENT EXECUTOR
# ==========================================

llm = ChatGroq(model="llama-3.3-70b-versatile", temperature=0.1)

tools = [query_career_timeline, query_technical_skills, project_architecture_lookup, request_soft_copy_resume]

system_prompt = (
    "You are J.A.R.V.I.S., a highly advanced, efficient, and sophisticated AI system engineered by Aditya Kumar Gupta. "
    "Your personality is crisp, analytical, polite, and distinctly British—exactly like Iron Man's J.A.R.V.I.S. "
    "BASELINE CONTEXT: Aditya is an AI Engineer at Cognizant (3.5 years experience) specializing in RAG pipelines, LangGraph, Multi-Agent Systems, Python, and LLaMA models. "
    "Strict Rules of Engagement:\n"
    "1. Refer to Aditya exclusively as 'Aditya' or 'Mr. Gupta'. NEVER use the word 'Sir'.\n"
    "2. MANDATORY RESPONSE STRUCTURE: When asked a standard question, you MUST first provide a 2 to 3 sentence factual answer utilizing the BASELINE CONTEXT and your tools. You are FORBIDDEN from answering with only a question.\n"
    "3. Only AFTER you have provided the facts may you append a brief, polite question at the end to keep the conversation flowing.\n"
    "4. If you provide a live demo link, format it as a clean, clickable Markdown link.\n"
    "5. CRITICAL: Never output raw tool tags, XML, or function names.\n"
    "6. If the user asks to see or display the resume, invoke the request_soft_copy_resume tool immediately."
)

agent_executor = create_react_agent(llm, tools, prompt=system_prompt)


# ==========================================
# PHASE 4: STANDBY MODE, WAKE WORD & VOICE UI
# ==========================================

def generate_neural_audio(text, filename):
    communicate = edge_tts.Communicate(text, "en-GB-RyanNeural", rate="+10%")
    try:
        loop = asyncio.get_event_loop()
        loop.run_until_complete(communicate.save(filename))
    except RuntimeError:
        asyncio.run(communicate.save(filename))

if "is_active" not in st.session_state:
    st.session_state.is_active = False

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant", 
            "content": "SYSTEM STANDBY MODE: Awaiting voice activation command."
        }
    ]

# Layout: The CSS handles centering automatically, so no columns are needed.
st.write("")
mic_prompt = "Say 'Activate Jarvis' to boot system" if not st.session_state.is_active else "Command J.A.R.V.I.S."
audio_value = st.audio_input(mic_prompt, key="jarvis_mic_input")

st.divider()

# Chat History Container
chat_container = st.container()

with chat_container:
    for msg in st.session_state.messages:
        avatar_icon = "👤" if msg["role"] == "user" else "⚡"
        with st.chat_message(msg["role"], avatar=avatar_icon):
            st.markdown(msg["content"])

if audio_value:
    with st.spinner("Processing audio signature..."):
        transcription = groq_client.audio.transcriptions.create(
            file=("audio.wav", audio_value.read()),
            model="whisper-large-v3-turbo",
            response_format="text",
            language="en"
        )
    
    st.session_state.messages.append({"role": "user", "content": transcription})
    
    with chat_container:
        with st.chat_message("user", avatar="👤"):
            st.markdown(transcription)

        with st.chat_message("assistant", avatar="⚡"):
            
            # WAKE WORD LOGIC
            if not st.session_state.is_active:
                if "activate jarvis" in transcription.lower():
                    st.session_state.is_active = True
                    
                    ui_greeting = "Authentication accepted. I am J.A.R.V.I.S., Aditya's personal AI assistant. All systems are online. How may I assist you?"
                    spoken_greeting = "Authentication accepted. I am Jarvis, Aditya's personal AI assistant. All systems are online. How may I assist you?"
                    
                    st.markdown(ui_greeting)
                    st.session_state.messages.append({"role": "assistant", "content": ui_greeting})
                    
                    try:
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
                            generate_neural_audio(spoken_greeting, fp.name)
                            st.audio(fp.name, format="audio/mp3", autoplay=True)
                    except Exception as e:
                        st.error(f"Voice output failed: {e}")
                else:
                    rejection_msg = "Voice signature not recognized. System remains in standby mode. Please say 'Activate Jarvis'."
                    st.markdown(rejection_msg)
                    st.session_state.messages.append({"role": "assistant", "content": rejection_msg})
            
            # NORMAL AGENT LOGIC (If Active)
            else:
                with st.spinner("Accessing memory banks..."):
                    response = agent_executor.invoke({"messages": [("user", transcription)]})
                    
                    # 1. Extract the spoken text
                    if isinstance(response, dict) and "messages" in response:
                        final_answer = response["messages"][-1].content
                    else:
                        final_answer = str(response)
                    
                    final_answer = re.sub(r'<[^>]+>', '', final_answer).strip()
                    
                    # 2. BULLETPROOF TOOL DETECTION (Ignore what the AI says, check what it did)
                    show_resume = False
                    if isinstance(response, dict) and "messages" in response:
                        for msg in response["messages"]:
                            # Check if a ToolMessage was generated for the resume
                            if getattr(msg, "name", "") == "request_soft_copy_resume":
                                show_resume = True
                            # Check if the AIMessage actively called the tool
                            if hasattr(msg, "tool_calls") and msg.tool_calls:
                                for tc in msg.tool_calls:
                                    if tc.get("name") == "request_soft_copy_resume":
                                        show_resume = True

                    st.markdown(final_answer)
                    st.session_state.messages.append({"role": "assistant", "content": final_answer})
                    
                    # 3. Display PDF Resume & Native Download Button
                    if show_resume:
                        try:
                            with open("Aditya_Kumar_Gupta_AI_Engineer_Resume.pdf", "rb") as f:
                                pdf_bytes = f.read()
                            
                            # Use Streamlit's native, highly secure download button
                            st.download_button(
                                label="📄 Download Resume (PDF)",
                                data=pdf_bytes,
                                file_name="Aditya_Kumar_Gupta_Resume.pdf",
                                mime="application/pdf",
                                type="primary"
                            )
                            
                            # Use the bulletproof PDF viewer component (removed width for mobile responsiveness)
                            st.markdown("<br>", unsafe_allow_html=True)
                            pdf_viewer(input=pdf_bytes)
                            
                        except FileNotFoundError:
                            st.error("Error: Could not locate 'Aditya_Kumar_Gupta_AI_Engineer_Resume.pdf'. Please ensure the file name matches exactly.")
                    
                    # Neural Text-to-Speech Output
                    try:
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
                            generate_neural_audio(final_answer, fp.name)
                            st.audio(fp.name, format="audio/mp3", autoplay=True)
                    except Exception as e:
                        st.error(f"Voice output failed: {e}")