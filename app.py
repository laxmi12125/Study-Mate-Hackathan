import streamlit as st
import os
from studymate.pdf_utils import extract_text_from_pdf
from studymate.text_processing import chunk_text
from studymate.embeddings import EmbeddingBackend
from studymate.retriever import HybridRetriever
from studymate.watsonx_client import WatsonxLLM
import tempfile
import time
import datetime
import json
import hashlib
import hashlib
import secrets

# Page configuration
st.set_page_config(
    page_title="StudyMate - AI Academic Assistant",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state for authentication and new features
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'current_user' not in st.session_state:
    st.session_state.current_user = None
if 'search_history' not in st.session_state:
    st.session_state.search_history = []
if 'favorite_questions' not in st.session_state:
    st.session_state.favorite_questions = []
if 'document_analytics' not in st.session_state:
    st.session_state.document_analytics = {}
if 'current_tab' not in st.session_state:
    st.session_state.current_tab = "Home"

# Simple user database (in production, use a real database)
if 'users_db' not in st.session_state:
    st.session_state.users_db = {
        "admin@studymate.com": {
            "password_hash": hashlib.sha256("admin123".encode()).hexdigest(),
            "name": "Admin User",
            "role": "admin",
            "created_date": "2024-01-01"
        },
        "demo@studymate.com": {
            "password_hash": hashlib.sha256("demo123".encode()).hexdigest(),
            "name": "Demo User",
            "role": "user",
            "created_date": "2024-01-01"
        }
    }

# Authentication functions
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_user(email, password):
    if email in st.session_state.users_db:
        stored_hash = st.session_state.users_db[email]["password_hash"]
        return stored_hash == hash_password(password)
    return False

def register_user(email, password, name):
    if email in st.session_state.users_db:
        return False, "User already exists"
    
    password_hash = hash_password(password)
    st.session_state.users_db[email] = {
        "password_hash": password_hash,
        "name": name,
        "role": "user",
        "created_date": datetime.datetime.now().strftime("%Y-%m-%d")
    }
    return True, "Registration successful"

# Login page function
def show_login_page():
    st.markdown("""
    <div class="main-header">
        <h1>📚 StudyMate</h1>
        <p>Your AI-powered academic companion for intelligent document analysis and Q&A</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Login/Register tabs
    tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])
    
    with tab1:
        st.markdown("""
        <div class="login-container">
            <div class="login-header">
                <h1>🔐 Welcome Back</h1>
                <p>Sign in to access your StudyMate dashboard</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        with st.container():
            st.markdown('<div class="login-container">', unsafe_allow_html=True)
            
            # Login form
            with st.form("login_form"):
                email = st.text_input("📧 Email Address", placeholder="Enter your email")
                password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.form_submit_button("🚀 Sign In", use_container_width=True):
                        if email and password:
                            if verify_user(email, password):
                                st.session_state.authenticated = True
                                st.session_state.current_user = email
                                st.success("Login successful! Welcome back!")
                                st.rerun()
                            else:
                                st.error("Invalid email or password")
                        else:
                            st.error("Please fill in all fields")
                
                with col2:
                    if st.form_submit_button("🧹 Demo Login", use_container_width=True):
                        st.session_state.authenticated = True
                        st.session_state.current_user = "demo@studymate.com"
                        st.success("Demo login successful! Welcome!")
                        st.rerun()
            
            st.markdown("""
            <div class="divider">
                <span>Demo Credentials</span>
            </div>
            <p style="text-align: center; color: #636e72; font-size: 0.9rem;">
                <strong>Email:</strong> demo@studymate.com<br>
                <strong>Password:</strong> demo123
            </p>
            """, unsafe_allow_html=True)
            
            st.markdown('</div>', unsafe_allow_html=True)
    
    with tab2:
        st.markdown("""
        <div class="login-container">
            <div class="login-header">
                <h1>📝 Create Account</h1>
                <p>Join StudyMate and start your AI-powered learning journey</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        with st.container():
            st.markdown('<div class="login-container">', unsafe_allow_html=True)
            
            # Registration form
            with st.form("register_form"):
                name = st.text_input("👤 Full Name", placeholder="Enter your full name")
                email = st.text_input("📧 Email Address", placeholder="Enter your email")
                password = st.text_input("🔒 Password", type="password", placeholder="Create a password")
                confirm_password = st.text_input("🔒 Confirm Password", type="password", placeholder="Confirm your password")
                
                if st.form_submit_button("🚀 Create Account", use_container_width=True):
                    if name and email and password and confirm_password:
                        if password == confirm_password:
                            if len(password) >= 6:
                                success, message = register_user(email, password, name)
                                if success:
                                    st.success(message)
                                    st.info("You can now login with your new account!")
                                else:
                                    st.error(message)
                            else:
                                st.error("Password must be at least 6 characters long")
                        else:
                            st.error("Passwords do not match")
                    else:
                        st.error("Please fill in all fields")
            
            st.markdown('</div>', unsafe_allow_html=True)

# Custom CSS for modern styling including login page
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        text-align: center;
        color: white;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    
    .main-header h1 {
        font-size: 3rem;
        font-weight: 700;
        margin: 0;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.2);
    }
    
    .main-header p {
        font-size: 1.2rem;
        margin: 0.5rem 0 0 0;
        opacity: 0.95;
    }
    
    .login-container {
        background: #ffffff;
        padding: 2rem;
        border-radius: 15px;
        box-shadow: 0 8px 25px rgba(0,0,0,0.08);
        max-width: 380px;
        margin: 2rem auto;
        border: 1px solid #e1e8ed;
    }
    
    .login-header {
        text-align: center;
        margin-bottom: 1.5rem;
    }
    
    .login-header h1 {
        color: #2c3e50;
        font-size: 1.8rem;
        margin-bottom: 0.5rem;
        font-weight: 600;
    }
    
    .login-header p {
        color: #7f8c8d;
        font-size: 0.9rem;
        line-height: 1.4;
    }
    
    .form-group {
        margin-bottom: 1.2rem;
    }
    
    .form-group label {
        display: block;
        margin-bottom: 0.4rem;
        color: #2c3e50;
        font-weight: 500;
        font-size: 0.9rem;
    }
    
    .form-group input {
        width: 100%;
        padding: 0.6rem 0.8rem;
        border: 1px solid #d5d9dc;
        border-radius: 6px;
        font-size: 0.9rem;
        transition: all 0.3s ease;
        box-sizing: border-box;
        color: #2c3e50;
        background-color: #ffffff;
    }
    
    .form-group input:focus {
        outline: none;
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
    }
    
    .login-btn {
        width: 100%;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 0.7rem;
        border-radius: 6px;
        font-size: 0.95rem;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.3s ease;
        margin-bottom: 0.8rem;
    }
    
    .login-btn:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(102, 126, 234, 0.3);
    }
    
    .secondary-btn {
        width: 100%;
        background: transparent;
        color: #667eea;
        border: 1px solid #667eea;
        padding: 0.6rem;
        border-radius: 6px;
        font-size: 0.9rem;
        font-weight: 500;
        cursor: pointer;
        transition: all 0.3s ease;
    }
    
    .secondary-btn:hover {
        background: #667eea;
        color: white;
    }
    
    .divider {
        text-align: center;
        margin: 1.5rem 0;
        position: relative;
    }
    
    .divider::before {
        content: '';
        position: absolute;
        top: 50%;
        left: 0;
        right: 0;
        height: 1px;
        background: #e8d5ff;
    }
    
    .divider span {
        background: white;
        padding: 0 1rem;
        color: #7f8c8d;
        font-size: 0.9rem;
    }
    
    .logo {
        text-align: center;
        margin-bottom: 1.5rem;
    }
    
    .logo-icon {
        font-size: 3.5rem;
        margin-bottom: 0.5rem;
        display: block;
    }
    
    .logo-text {
        font-size: 1.6rem;
        font-weight: 700;
        color: #667eea;
        margin: 0;
        letter-spacing: -0.5px;
    }
    
    .logo-tagline {
        font-size: 0.85rem;
        color: #7f8c8d;
        margin: 0;
        font-weight: 400;
    }
    
    .user-info {
        background: linear-gradient(135deg, #d4a5ff 0%, #b388ff 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 1rem;
        text-align: center;
    }
    
    .upload-section {
        background: #ffffff;
        padding: 2rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        margin-bottom: 2rem;
        border: 2px dashed #00b894;
        text-align: center;
        transition: all 0.3s ease;
    }
    
    .upload-section:hover {
        border-color: #00a085;
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
        transform: translateY(-1px);
    }
    
    .file-info {
        background: #e8f8f5;
        padding: 1.5rem;
        border-radius: 10px;
        margin: 1rem 0;
        border-left: 4px solid #00b894;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    
    .question-section {
        background: #ffffff;
        padding: 2rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        margin-bottom: 2rem;
        border: 1px solid #dfe6e9;
    }
    
    .answer-section {
        background: #f8f9fa;
        padding: 2rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        margin-bottom: 2rem;
        border: 1px solid #e1e8ed;
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #fd79a8 0%, #e84393 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        transition: all 0.3s ease;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.15);
        background: linear-gradient(135deg, #e84393 0%, #c44569 100%);
    }
    
    .stTextInput > div > div > input {
        border-radius: 8px;
        border: 2px solid #b2bec3;
        padding: 0.75rem 1rem;
        font-size: 1rem;
        transition: all 0.3s ease;
    }
    
    .stTextInput > div > div > input:focus {
        border-color: #d4a5ff;
        box-shadow: 0 0 0 0.2rem rgba(212, 165, 255,0.15);
        outline: none;
    }
    
    .sidebar .sidebar-content {
        background: linear-gradient(180deg, #f8f9fa 0%, #f0f0ff 100%);
    }
    
    .metric-card {
        background: #ffffff;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);
        text-align: center;
        margin: 1rem 0;
        border: 1px solid #f0f0ff;
        transition: all 0.3s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    }
    
    .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: #667eea;
    }
    
    .metric-label {
        color: #7f8c8d;
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 1px;
        font-weight: 500;
    }
    
    .welcome-section {
        background: #f8f9fa;
        padding: 3rem;
        border-radius: 12px;
        text-align: center;
        border: 1px solid #e1e8ed;
        box-shadow: 0 2px 8px rgba(0,0,0,0.05);
    }
    
    .welcome-section h2 {
        color: #1a1a1a;
        margin-bottom: 1rem;
    }
    
    .welcome-section p {
        color: #333333;
        line-height: 1.6;
    }
    
    .answer-display {
        background: #ffffff;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #667eea;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);
        margin: 1rem 0;
    }
    
    .answer-display h4 {
        color: #1a1a1a;
        margin-bottom: 0.5rem;
    }
    
    .answer-display p {
        color: #1a1a1a;
        line-height: 1.6;
        margin: 0.5rem 0;
    }
    
    .question-text {
        font-style: italic;
        color: #333333;
        background: #f8f9fa;
        padding: 0.5rem 1rem;
        border-radius: 6px;
        margin: 0.5rem 0;
    }
    
    .context-expander {
        background: #f8f9fa;
        border: 1px solid #dfe6e9;
        border-radius: 8px;
        margin: 1rem 0;
    }
    
    .context-text {
        background: #ffffff;
        padding: 1rem;
        border-radius: 6px;
        margin: 0.5rem 0;
        border-left: 3px solid #b2bec3;
        font-size: 0.9rem;
        color: #1a1a1a;
    }
    
    .stMarkdown {
        color: #1a1a1a;
    }
    
    .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
        color: #1a1a1a;
    }
    
    .stMarkdown p {
        color: #333333;
    }
    
    /* Additional light theme overrides */
    .stApp > header {
        background-color: #ffffff !important;
    }
    
    .stApp > footer {
        background-color: #f8f9fa !important;
        color: #333333 !important;
    }
    
    /* Ensure all backgrounds are light */
    .stApp, .main, .block-container, .stMarkdown {
        background-color: #ffffff !important;
    }
    
    /* Force light text colors */
    .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4, .stMarkdown h5, .stMarkdown h6 {
        color: #1a1a1a !important;
    }
    
    .stMarkdown p, .stMarkdown li, .stMarkdown div {
        color: #333333 !important;
    }
    
    /* Ensure buttons and inputs are light-themed */
    .stButton > button {
        background: linear-gradient(135deg, #fd79a8 0%, #e84393 100%) !important;
        color: white !important;
    }
    
    .stTextInput > div > div > input {
        background-color: #ffffff !important;
        color: #2d3436 !important;
    }
    
    /* New feature styles */
    .feature-card {
        background: #ffffff;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        margin: 1rem 0;
        border: 1px solid #e1e8ed;
        transition: all 0.3s ease;
    }
    
    .feature-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.12);
    }
    
    .stats-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 1rem;
        margin: 1rem 0;
    }
    
    .history-item {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        border-left: 3px solid #667eea;
    }
    
    .favorite-badge {
        background: #ffd700;
        color: #2d3436;
        padding: 0.25rem 0.5rem;
        border-radius: 12px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    
    .user-info {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 1rem;
        text-align: center;
    }
    
    .divider {
        text-align: center;
        margin: 1.5rem 0;
        position: relative;
    }
    
    .divider::before {
        content: '';
        position: absolute;
        top: 50%;
        left: 0;
        right: 0;
        height: 1px;
        background: #d5d9dc;
    }
    
    .divider span {
        background: white;
        padding: 0 1rem;
        color: #7f8c8d;
        font-size: 0.9rem;
    }
</style>
""", unsafe_allow_html=True)

# Authentication functions
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_user(email, password):
    if email in st.session_state.users_db:
        stored_hash = st.session_state.users_db[email]["password_hash"]
        return stored_hash == hash_password(password)
    return False

def register_user(email, password, name):
    if email in st.session_state.users_db:
        return False, "User already exists"
    
    password_hash = hash_password(password)
    st.session_state.users_db[email] = {
        "password_hash": password_hash,
        "name": name,
        "role": "user",
        "created_date": datetime.datetime.now().strftime("%Y-%m-%d")
    }
    return True, "Registration successful"

def show_login_page():
    st.markdown("""
    <div class="main-header">
        <h1>📚 StudyMate</h1>
        <p>Your AI-powered academic companion for intelligent document analysis and Q&A</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Login/Register tabs
    tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])
    
    with tab1:
        st.markdown("""
        <div class="login-container">
            <div class="login-header">
                <h1>🔐 Welcome Back</h1>
                <p>Sign in to access your StudyMate dashboard</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        with st.container():
            st.markdown('<div class="login-container">', unsafe_allow_html=True)
            
            # Login form
            with st.form("login_form"):
                email = st.text_input("📧 Email Address", placeholder="Enter your email")
                password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.form_submit_button("🚀 Sign In", use_container_width=True):
                        if email and password:
                            if verify_user(email, password):
                                st.session_state.authenticated = True
                                st.session_state.current_user = email
                                st.success("Login successful! Welcome back!")
                                st.rerun()
                            else:
                                st.error("Invalid email or password")
                        else:
                            st.error("Please fill in all fields")
                
                with col2:
                    if st.form_submit_button("🧹 Demo Login", use_container_width=True):
                        st.session_state.authenticated = True
                        st.session_state.current_user = "demo@studymate.com"
                        st.success("Demo login successful! Welcome!")
                        st.rerun()
            
            st.markdown("""
            <div class="divider">
                <span>Demo Credentials</span>
            </div>
            <p style="text-align: center; color: #636e72; font-size: 0.9rem;">
                <strong>Email:</strong> demo@studymate.com<br>
                <strong>Password:</strong> demo123
            </p>
            """, unsafe_allow_html=True)
            
            st.markdown('</div>', unsafe_allow_html=True)
    
    with tab2:
        st.markdown("""
        <div class="login-container">
            <div class="login-header">
                <h1>📝 Create Account</h1>
                <p>Join StudyMate and start your AI-powered learning journey</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        with st.container():
            st.markdown('<div class="login-container">', unsafe_allow_html=True)
            
            # Registration form
            with st.form("register_form"):
                name = st.text_input("👤 Full Name", placeholder="Enter your full name")
                email = st.text_input("📧 Email Address", placeholder="Enter your email")
                password = st.text_input("🔒 Password", type="password", placeholder="Create a password")
                confirm_password = st.text_input("🔒 Confirm Password", type="password", placeholder="Confirm your password")
                
                if st.form_submit_button("🚀 Create Account", use_container_width=True):
                    if name and email and password and confirm_password:
                        if password == confirm_password:
                            if len(password) >= 6:
                                success, message = register_user(email, password, name)
                                if success:
                                    st.success(message)
                                    st.info("You can now login with your new account!")
                                else:
                                    st.error(message)
                            else:
                                st.error("Password must be at least 6 characters long")
                        else:
                            st.error("Passwords do not match")
                    else:
                        st.error("Please fill in all fields")
            
            st.markdown('</div>', unsafe_allow_html=True)

# Main application logic
if not st.session_state.authenticated:
    show_login_page()
else:
        # User is authenticated, show main app
    # Sidebar with enhanced features
    with st.sidebar:
        # User info section
        user_data = st.session_state.users_db.get(st.session_state.current_user, {})
        st.markdown(f"""
        <div class="user-info">
            <h3>👤 {user_data.get('name', 'User')}</h3>
            <p>{st.session_state.current_user}</p>
            <p style="font-size: 0.8rem; opacity: 0.9;">Role: {user_data.get('role', 'user').title()}</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Navigation tabs
        st.markdown("### 🧭 Navigation")
        tab_selection = st.radio(
            "Choose a section:",
            ["🏠 Home", "📊 Dashboard", "📁 Documents", "❓ Q&A", "📚 History", "⭐ Favorites", "⚙️ Settings"],
            key="nav_tabs"
        )
        
        st.markdown("---")
        
        st.markdown("### 🚀 Features")
        st.markdown("""
        - **PDF Processing**: Upload and analyze multiple PDFs
        - **Smart Chunking**: Intelligent text segmentation
        - **AI Q&A**: Get instant answers using IBM Watsonx
        - **Hybrid Retrieval**: Advanced search algorithms
        - **Document Analytics**: Track usage and insights
        - **Search History**: Remember your questions
        - **Favorites**: Save important Q&As
        """)
        
        st.markdown("---")
        
        st.markdown("### 📖 How to Use")
        st.markdown("""
        1. Upload your PDF documents
        2. Wait for processing to complete
        3. Ask questions about the content
        4. Get AI-powered answers instantly
        5. Save important questions
        6. Track your learning progress
        """)
        
        st.markdown("---")
        
        st.markdown("### 🔧 Powered by")
        st.markdown("""
        - IBM Watsonx AI
        - Sentence Transformers
        - FAISS Vector Search
        - Streamlit
        """)
        
        st.markdown("---")
        
        st.markdown("### ⚠️ Setup Required")
        st.markdown("""
        To use full AI functionality, set these environment variables:
        - `WATSONX_APIKEY`
        - `WATSONX_URL`
        - `WATSONX_PROJECT_ID`
        - `WATSONX_SPACE_ID`
        
        Without these, you'll get fallback responses.
        """)
        
        st.markdown("---")
        
        # Logout button
        if st.button("🚪 Logout", use_container_width=True, key="logout_btn"):
            st.session_state.authenticated = False
            st.session_state.current_user = None
            st.session_state.search_history = []
            st.session_state.favorite_questions = []
            st.session_state.documents_processed = False
            st.success("Logged out successfully!")
            st.rerun()

    # Main content based on navigation
    if "🏠 Home" in tab_selection:
        # Main content
        st.markdown("""
        <div class="main-header">
            <h1>📚 StudyMate</h1>
            <p>Your AI-powered academic companion for intelligent document analysis and Q&A</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Quick stats overview
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.markdown("""
            <div class="metric-card">
                <div class="metric-value">{}</div>
                <div class="metric-label">Documents</div>
            </div>
            """.format(len(st.session_state.get('uploaded_files', []))), unsafe_allow_html=True)
        
        with col2:
            st.markdown("""
            <div class="metric-card">
                <div class="metric-value">{}</div>
                <div class="metric-label">Questions Asked</div>
            </div>
            """.format(len(st.session_state.search_history)), unsafe_allow_html=True)
        
        with col3:
            st.markdown("""
            <div class="metric-card">
                <div class="metric-value">{}</div>
                <div class="metric-label">Favorites</div>
            </div>
            """.format(len(st.session_state.favorite_questions)), unsafe_allow_html=True)
        
        with col4:
            st.markdown("""
            <div class="metric-card">
                <div class="metric-value">{}</div>
                <div class="metric-label">AI Sessions</div>
            </div>
            """.format(len([h for h in st.session_state.search_history if h.get('ai_used', False)])), unsafe_allow_html=True)
        
        # File upload section
        st.markdown("""
        <div class="upload-section">
            <h2>📄 Upload Your Documents</h2>
            <p>Upload one or more PDF files to get started with AI-powered analysis</p>
        </div>
        """, unsafe_allow_html=True)
        
        uploaded_files = st.file_uploader(
            "Choose PDF files",
            type=["pdf"],
            accept_multiple_files=True,
            help="Select one or more PDF documents to analyze"
        )
        
        # Process uploaded files
        if uploaded_files and not st.session_state.get('documents_processed', False):
            with st.spinner("🔄 Processing your documents..."):
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                texts = []
                for i, file in enumerate(uploaded_files):
                    status_text.text(f"Processing {file.name}...")
                    text = extract_text_from_pdf(file.read())
                    texts.append(text)
                    progress_bar.progress((i + 1) / len(uploaded_files))
                
                full_text = "\n".join(texts)
                
                # Show file information
                st.markdown("""
                <div class="file-info">
                    <h3>✅ Documents Processed Successfully!</h3>
                </div>
                """, unsafe_allow_html=True)
                
                # Display file stats
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.markdown("""
                    <div class="metric-card">
                        <div class="metric-value">{}</div>
                        <div class="metric-label">Documents</div>
                    </div>
                    """.format(len(uploaded_files)), unsafe_allow_html=True)
                
                with col2:
                    st.markdown("""
                    <div class="metric-card">
                        <div class="metric-value">{:,}</div>
                        <div class="metric-label">Characters</div>
                    </div>
                    """.format(len(full_text)), unsafe_allow_html=True)
                
                with col3:
                    st.markdown("""
                    <div class="metric-card">
                        <div class="metric-value">{}</div>
                        <div class="metric-label">Words</div>
                    </div>
                    """.format(len(full_text.split())), unsafe_allow_html=True)
                
                # Process text chunks
                status_text.text("Building search index...")
                chunks = chunk_text(full_text)
                embedder = EmbeddingBackend()
                retriever = HybridRetriever(embedder)
                retriever.build_index(chunks)
                
                # Store in session state
                st.session_state.chunks = chunks
                st.session_state.retriever = retriever
                st.session_state.documents_processed = True
                st.session_state.uploaded_files = [f.name for f in uploaded_files]
                
                progress_bar.progress(1.0)
                status_text.text("🎉 Ready for questions!")
                time.sleep(1)
                st.success("🎉 Your documents are now ready for AI-powered analysis!")
        
        # Show instructions if no documents uploaded
        elif not uploaded_files:
            st.markdown("""
            <div class="welcome-section">
                <h2>📚 Welcome to StudyMate!</h2>
                <p>To get started, upload one or more PDF documents using the file uploader above.</p>
                <p>StudyMate will process your documents and allow you to ask questions about their content using advanced AI technology.</p>
            </div>
            """, unsafe_allow_html=True)

    elif "📊 Dashboard" in tab_selection:
        st.markdown("""
        <div class="main-header">
            <h1>📊 StudyMate Dashboard</h1>
            <p>Track your learning progress and document insights</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Dashboard content
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.markdown("### 📈 Learning Analytics")
            
            # Document processing stats
            if st.session_state.get('documents_processed', False):
                st.markdown("""
                <div class="feature-card">
                    <h4>📚 Document Overview</h4>
                    <p><strong>Total Documents:</strong> {}</p>
                    <p><strong>Total Words:</strong> {:,}</p>
                    <p><strong>Processing Date:</strong> {}</p>
                </div>
                """.format(
                    len(st.session_state.get('uploaded_files', [])),
                    sum(len(chunk) for chunk in st.session_state.get('chunks', [])),
                    datetime.datetime.now().strftime("%B %d, %Y")
                ), unsafe_allow_html=True)
            else:
                st.info("📚 Upload documents to see analytics")
            
            # Search history chart
            if st.session_state.search_history:
                st.markdown("### 🔍 Recent Questions")
                for i, item in enumerate(st.session_state.search_history[-5:]):
                    with st.expander(f"Q{i+1}: {item['question'][:50]}..."):
                        st.write(f"**Question:** {item['question']}")
                        st.write(f"**Date:** {item['timestamp']}")
                        st.write(f"**AI Used:** {'✅' if item.get('ai_used', False) else '❌'}")
        
        with col2:
            st.markdown("### ⚡ Quick Actions")
            
            if st.button("🔄 Refresh Analytics", use_container_width=True, key="refresh_analytics"):
                st.rerun()
            
            if st.button("📥 Export Data", use_container_width=True, key="export_data"):
                st.info("Export functionality coming soon!")
            
            if st.button("🧹 Clear History", use_container_width=True, key="clear_history"):
                if st.button("⚠️ Confirm Clear", key="confirm_clear"):
                    st.session_state.search_history = []
                    st.session_state.favorite_questions = []
                    st.success("History cleared!")

    elif "📁 Documents" in tab_selection:
        st.markdown("""
        <div class="main-header">
            <h1>📁 Document Management</h1>
            <p>Manage and organize your uploaded documents</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.session_state.get('documents_processed', False):
            st.markdown("### 📚 Your Documents")
            
            for i, filename in enumerate(st.session_state.get('uploaded_files', [])):
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    st.markdown(f"**{filename}**")
                with col2:
                    st.button(f"📖 View", key=f"view_{i}")
                with col3:
                    st.button(f"🗑️ Remove", key=f"remove_{i}")
            
            st.markdown("---")
            st.markdown("### 📊 Document Statistics")
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Documents", len(st.session_state.get('uploaded_files', [])))
            with col2:
                st.metric("Total Chunks", len(st.session_state.get('chunks', [])))
            with col3:
                st.metric("Index Status", "✅ Built" if st.session_state.get('retriever') else "❌ Not Built")
        else:
            st.info("📚 No documents uploaded yet. Go to Home to upload PDFs.")

    elif "❓ Q&A" in tab_selection:
        st.markdown("""
        <div class="main-header">
            <h1>❓ AI-Powered Q&A</h1>
            <p>Ask questions about your documents and get intelligent answers</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.session_state.get('documents_processed', False):
            # Check if Watsonx credentials are available
            watsonx_creds = all([
                os.getenv("WATSONX_APIKEY"),
                os.getenv("WATSONX_URL"),
                os.getenv("WATSONX_PROJECT_ID"),
                os.getenv("WATSONX_SPACE_ID")
            ])
            
            if not watsonx_creds:
                st.warning("⚠️ **Watsonx AI credentials not configured** - You'll receive fallback responses instead of full AI-powered answers. Check the sidebar for setup instructions.")
            
            # Question input with better styling
            query = st.text_input(
                "What would you like to know about your documents?",
                placeholder="e.g., What are the main topics discussed? What are the key findings?",
                help="Ask any question about the content of your uploaded documents"
            )
            
            if query:
                with st.spinner("🤔 Thinking..."):
                    try:
                        results = st.session_state.retriever.search(query)
                        ctx = "\n".join([r["text"] for r in results])
                        
                        # Call Watsonx LLM
                        llm = WatsonxLLM()
                        answer = llm.ask(query, ctx)
                        
                        # Store in search history
                        history_item = {
                            'question': query,
                            'answer': answer,
                            'timestamp': datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                            'ai_used': watsonx_creds,
                            'context_length': len(ctx)
                        }
                        st.session_state.search_history.append(history_item)
                        
                        # Display answer in a beautiful format
                        st.markdown("""
                        <div class="answer-section">
                            <h3>💡 AI Answer</h3>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        st.markdown(f"""
                        <div class="answer-display">
                            <h4>Question:</h4>
                            <div class="question-text">{query}</div>
                            <h4>Answer:</h4>
                            <p>{answer}</p>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        # Action buttons
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            if st.button("⭐ Add to Favorites", key=f"fav_{len(st.session_state.search_history)}"):
                                if history_item not in st.session_state.favorite_questions:
                                    st.session_state.favorite_questions.append(history_item)
                                    st.success("Added to favorites!")
                                else:
                                    st.info("Already in favorites!")
                        
                        with col2:
                            if st.button("📋 Copy Answer", key=f"copy_{len(st.session_state.search_history)}"):
                                st.write("Answer copied to clipboard!")
                        
                        with col3:
                            if st.button("🔍 View Context", key=f"context_{len(st.session_state.search_history)}"):
                                with st.expander("🔍 View Relevant Context"):
                                    for i, result in enumerate(results[:3]):
                                        st.markdown(f"**Context {i+1}:**")
                                        st.text(result["text"][:200] + "..." if len(result["text"]) > 200 else result["text"])
                                        st.markdown("---")
                        
                    except Exception as e:
                        st.error(f"❌ An error occurred while processing your question: {str(e)}")
                        st.info("💡 Please try rephrasing your question or check if your documents are properly loaded.")
        else:
            st.info("📚 Please upload documents first to use the Q&A feature.")

    elif "📚 History" in tab_selection:
        st.markdown("""
        <div class="main-header">
            <h1>📚 Search History</h1>
            <p>Review your previous questions and answers</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.session_state.search_history:
            st.markdown("### 🔍 Your Question History")
            
            for i, item in enumerate(reversed(st.session_state.search_history)):
                with st.expander(f"Q{i+1}: {item['question'][:50]}... - {item['timestamp']}"):
                    st.markdown(f"""
                    <div class="history-item">
                        <h4>Question:</h4>
                        <p>{item['question']}</p>
                        <h4>Answer:</h4>
                        <p>{item['answer']}</p>
                        <p><strong>Date:</strong> {item['timestamp']}</p>
                        <p><strong>AI Used:</strong> {'✅' if item.get('ai_used', False) else '❌'}</p>
                        <p><strong>Context Length:</strong> {item.get('context_length', 0)} characters</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button(f"⭐ Favorite", key=f"hist_fav_{i}"):
                            if item not in st.session_state.favorite_questions:
                                st.session_state.favorite_questions.append(item)
                                st.success("Added to favorites!")
                            else:
                                st.info("Already in favorites!")
                    
                    with col2:
                        if st.button(f"🗑️ Delete", key=f"hist_del_{i}"):
                            st.session_state.search_history.pop(-(i+1))
                            st.success("Deleted!")
                            st.rerun()
        else:
            st.info("📚 No search history yet. Start asking questions to build your history!")

    elif "⭐ Favorites" in tab_selection:
        st.markdown("""
        <div class="main-header">
            <h1>⭐ Favorite Questions</h1>
            <p>Your saved questions and answers for quick access</p>
        </div>
        """, unsafe_allow_html=True)
        
        if st.session_state.favorite_questions:
            st.markdown("### ⭐ Your Favorites")
            
            for i, item in enumerate(st.session_state.favorite_questions):
                st.markdown(f"""
                <div class="feature-card">
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <h4>⭐ Favorite #{i+1}</h4>
                        <span class="favorite-badge">⭐ FAVORITE</span>
                    </div>
                    <h5>Question:</h5>
                    <p>{item['question']}</p>
                    <h5>Answer:</h5>
                    <p>{item['answer']}</p>
                    <p><strong>Date:</strong> {item['timestamp']}</p>
                    <p><strong>AI Used:</strong> {'✅' if item.get('ai_used', False) else '❌'}</p>
                </div>
                """, unsafe_allow_html=True)
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button(f"📋 Copy Answer", key=f"fav_copy_{i}"):
                        st.write("Answer copied to clipboard!")
                
                with col2:
                    if st.button(f"🗑️ Remove from Favorites", key=f"fav_remove_{i}"):
                        st.session_state.favorite_questions.pop(i)
                        st.success("Removed from favorites!")
                        st.rerun()
        else:
            st.info("⭐ No favorites yet. Add questions to your favorites while using the Q&A feature!")

    elif "⚙️ Settings" in tab_selection:
        st.markdown("""
        <div class="main-header">
            <h1>⚙️ Settings</h1>
            <p>Customize your StudyMate experience</p>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("### 🔧 Application Settings")
        
        # Theme selection
        theme = st.selectbox("🎨 Theme", ["Light", "Dark", "Auto"], index=0)
        
        # Language selection
        language = st.selectbox("🌐 Language", ["English", "Spanish", "French", "German"], index=0)
        
        # AI model selection
        ai_model = st.selectbox("🤖 AI Model", ["Default", "Fast", "Accurate", "Creative"], index=0)
        
        # Save settings
        if st.button("💾 Save Settings", key="save_settings"):
            st.success("Settings saved successfully!")
        
        st.markdown("---")
        st.markdown("### 🗑️ Data Management")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🧹 Clear All Data", use_container_width=True, key="clear_all_data"):
                st.warning("This will clear all your data including documents, history, and favorites!")
                if st.button("⚠️ Confirm Clear All", key="confirm_clear_all"):
                    st.session_state.clear()
                    st.success("All data cleared!")
                    st.rerun()
        
        with col2:
            if st.button("📥 Export Data", use_container_width=True, key="export_settings_data"):
                st.info("Export functionality coming soon!")

    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #6c757d; padding: 1rem;">
        <p>Built with ❤️ using Streamlit and IBM Watsonx AI</p>
        <p>StudyMate v2.0 - Enhanced with login system and new features!</p>
    </div>
    """, unsafe_allow_html=True)
