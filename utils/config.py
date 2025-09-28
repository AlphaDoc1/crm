"""
Configuration settings for the Offline AI CRM Assistant
"""
import os
from pathlib import Path
from typing import Dict, Any

# Base paths
BASE_DIR = Path(__file__).parent.parent
MODELS_DIR = BASE_DIR / "models"
SAMPLE_DATA_DIR = BASE_DIR / "sample_data"
DATA_DIR = BASE_DIR / "data"

# AI Model Configuration
AI_MODELS = {
    "llama": {
        "name": "LLaMA 2 7B",
        "path": str(MODELS_DIR / "llama-2-7b-chat.gguf"),
        "type": "llama",
        "context_length": 4096,
        "temperature": 0.7,
        "max_tokens": 2048
    },
    "mistral": {
        "name": "Mistral 7B",
        "path": str(MODELS_DIR / "mistral-7b-instruct-v0.2.Q4_K_M.gguf"),
        "type": "mistral",
        "context_length": 8192,
        "temperature": 0.7,
        "max_tokens": 2048
    },
    "gpt4all": {
        "name": "GPT4All",
        "path": str(MODELS_DIR / "gpt4all-j-1.3b.gguf"),
        "type": "gpt4all",
        "context_length": 2048,
        "temperature": 0.7,
        "max_tokens": 1024
    }
}

# Default model to use
DEFAULT_MODEL = "llama"

# Database Configuration
DATABASE_CONFIG = {
    "sqlite": {
        "path": str(DATA_DIR / "crm_database.db"),
        "echo": False
    }
}

# CRM Data Configuration
CRM_CONFIG = {
    "default_csv_path": str(SAMPLE_DATA_DIR / "sample_customers.csv"),
    "customer_fields": [
        "customer_id", "name", "email", "phone", "company", 
        "industry", "status", "created_date", "last_contact", 
        "total_revenue", "last_purchase_date"
    ],
    "sales_fields": [
        "sale_id", "customer_id", "product", "amount", 
        "sale_date", "salesperson", "status"
    ]
}

# Email Templates
EMAIL_TEMPLATES = {
    "follow_up": "templates/emails/follow_up.html",
    "welcome": "templates/emails/welcome.html",
    "promotional": "templates/emails/promotional.html"
}

# Report Templates
REPORT_TEMPLATES = {
    "sales_summary": "templates/reports/sales_summary.html",
    "customer_analysis": "templates/reports/customer_analysis.html",
    "meeting_summary": "templates/reports/meeting_summary.html"
}

# AI Prompt Configuration
PROMPT_CONFIG = {
    "max_context_length": 4000,
    "system_prompt": "You are a helpful AI assistant for a CRM system. You help with sales emails, meeting summaries, sales reports, and answering questions about customer data.",
    "temperature": 0.7,
    "max_tokens": 1000
}

# Streamlit Configuration
STREAMLIT_CONFIG = {
    "page_title": "Offline AI CRM Assistant",
    "page_icon": "🤖",
    "layout": "wide",
    "initial_sidebar_state": "expanded"
}

# Logging Configuration
LOGGING_CONFIG = {
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "file": str(BASE_DIR / "logs" / "crm_assistant.log")
}

# Create necessary directories
def ensure_directories():
    """Create necessary directories if they don't exist"""
    directories = [
        MODELS_DIR,
        SAMPLE_DATA_DIR,
        DATA_DIR,
        BASE_DIR / "logs",
        BASE_DIR / "templates" / "emails",
        BASE_DIR / "templates" / "reports"
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)

# Initialize directories
ensure_directories()

# Environment variables
def get_env_var(key: str, default: Any = None) -> Any:
    """Get environment variable with fallback to default"""
    return os.getenv(key, default)

# Override config with environment variables if present
if get_env_var("CRM_MODEL_PATH"):
    AI_MODELS[DEFAULT_MODEL]["path"] = get_env_var("CRM_MODEL_PATH")

if get_env_var("CRM_DATABASE_PATH"):
    DATABASE_CONFIG["sqlite"]["path"] = get_env_var("CRM_DATABASE_PATH")
