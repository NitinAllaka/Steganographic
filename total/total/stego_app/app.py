import streamlit as st

st.set_page_config(page_title="Steganography Pro", layout="wide", page_icon="🕵️")

# Sidebar navigation
st.sidebar.title("Stego App")
page = st.sidebar.radio("Navigation", 
    ["🔒 Embed", "🔓 Extract", "📊 Diagnostics", "ℹ️ About"])

if page == "🔒 Embed":
    import stego.embed as embed_module
    embed_module.show_embed_page()
elif page == "🔓 Extract":
    import stego.extract as extract_module
    extract_module.show_extract_page()
elif page == "📊 Diagnostics":
    import stego.diagnostics as diag
    diag.show_diagnostics_page()
elif page == "ℹ️ About":
    st.title("ℹ️ About Steganography Pro")
    st.markdown("""
    ### Overview
    This tool allows you to securely hide secret files inside images and audio.
    
    ### Features
    - **Encryption:** AES-256-GCM
    - **Methods:** LSB (PNG/WAV)
    - **Robustness:** Reed-Solomon Error Correction
    
    ### Usage
    1. Go to **Embed**, upload a carrier and a payload.
    2. Set a password and download the stego file.
    3. Go to **Extract**, upload the stego file and enter the password.
    
    ### ⚠️ LEGAL NOTICE
    This tool is for educational and research purposes only.
    - Do not use for illegal activities
    - Respect copyright and privacy laws  
    - User is responsible for all usage
    - No warranty provided
    """)
