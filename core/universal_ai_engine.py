"""
Universal AI Engine for CRM Assistant
Can use any pre-trained model for CRM tasks
"""

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
from llama_cpp import Llama
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
import json

logger = logging.getLogger(__name__)

class UniversalAIEngine:
    """Universal AI engine that can use any pre-trained model"""
    
    def __init__(self, model_config: Dict[str, Any] = None):
        """
        Initialize Universal AI Engine
        
        Args:
            model_config: Configuration for the model to load
        """
        self.model = None
        self.tokenizer = None
        self.pipeline = None
        self.model_type = None
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Default model configuration
        self.default_config = {
            "model_name": "distilgpt2",
            "model_type": "causal",
            "source": "huggingface"
        }
        
        # Load model if config provided
        if model_config:
            self.load_model(model_config)
    
    def load_model(self, config: Dict[str, Any]) -> bool:
        """
        Load a model based on configuration
        
        Args:
            config: Model configuration dictionary
        """
        try:
            source = config.get("source", "huggingface")
            
            if source == "huggingface":
                return self._load_huggingface_model(
                    config.get("model_name"),
                    config.get("model_type", "causal")
                )
            elif source == "llama_cpp":
                return self._load_llama_cpp_model(config.get("model_path"))
            elif source == "local":
                return self._load_local_model(config.get("model_path"))
            else:
                logger.error(f"Unknown model source: {source}")
                return False
                
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            return False
    
    def _load_huggingface_model(self, model_name: str, model_type: str = "causal") -> bool:
        """Load a Hugging Face model"""
        try:
            logger.info(f"Loading Hugging Face model: {model_name}")
            
            # Load tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            
            # Load model based on type
            if model_type == "causal":
                self.model = AutoModelForCausalLM.from_pretrained(
                    model_name,
                    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                    device_map="auto" if torch.cuda.is_available() else None,
                    trust_remote_code=True
                )
            elif model_type == "text-generation":
                self.pipeline = pipeline(
                    "text-generation",
                    model=model_name,
                    torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                    device=0 if torch.cuda.is_available() else -1
                )
            
            self.model_type = f"huggingface_{model_type}"
            logger.info(f"✅ Loaded {model_name} successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Error loading Hugging Face model: {e}")
            return False
    
    def _load_llama_cpp_model(self, model_path: str) -> bool:
        """Load a GGUF model using llama-cpp-python"""
        try:
            logger.info(f"Loading GGUF model: {model_path}")
            
            self.model = Llama(
                model_path=model_path,
                n_ctx=2048,
                n_threads=4,
                n_gpu_layers=1 if torch.cuda.is_available() else 0
            )
            
            self.model_type = "llama_cpp"
            logger.info(f"✅ Loaded GGUF model successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Error loading GGUF model: {e}")
            return False
    
    def _load_local_model(self, model_path: str) -> bool:
        """Load a local model from disk"""
        try:
            logger.info(f"Loading local model: {model_path}")
            
            self.tokenizer = AutoTokenizer.from_pretrained(model_path)
            if self.tokenizer.pad_token is None:
                self.tokenizer.pad_token = self.tokenizer.eos_token
            
            self.model = AutoModelForCausalLM.from_pretrained(
                model_path,
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                device_map="auto" if torch.cuda.is_available() else None
            )
            
            self.model_type = "local"
            logger.info(f"✅ Loaded local model successfully!")
            return True
            
        except Exception as e:
            logger.error(f"Error loading local model: {e}")
            return False
    
    def generate_response(self, prompt: str, max_length: int = 300, temperature: float = 0.7) -> str:
        """Generate a response using the loaded model"""
        if not self.is_available():
            return "No model loaded. Please load a model first."
        
        try:
            if self.model_type == "llama_cpp":
                # Use llama-cpp-python
                response = self.model(
                    prompt,
                    max_tokens=max_length,
                    temperature=temperature,
                    stop=["###", "\n\n"]
                )
                return response['choices'][0]['text'].strip()
            
            elif self.model_type.startswith("huggingface"):
                if self.pipeline:
                    # Use pipeline
                    response = self.pipeline(
                        prompt,
                        max_new_tokens=min(200, max_length),  # Use max_new_tokens for pipeline
                        temperature=temperature,
                        do_sample=True,
                        pad_token_id=self.tokenizer.eos_token_id
                    )
                    return response[0]['generated_text'].replace(prompt, "").strip()
                else:
                    # Use model directly
                    inputs = self.tokenizer(prompt, return_tensors="pt")
                    inputs = {k: v.to(self.device) for k, v in inputs.items()}
                    
                    # Calculate max_new_tokens based on input length and desired total length
                    input_length = inputs['input_ids'].shape[1]
                    max_new_tokens = max(50, max_length - input_length)  # Ensure at least 50 new tokens
                    
                    with torch.no_grad():
                        outputs = self.model.generate(
                            **inputs,
                            max_new_tokens=max_new_tokens,
                            temperature=temperature,
                            do_sample=True,
                            pad_token_id=self.tokenizer.eos_token_id
                        )
                    
                    response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
                    return response.replace(prompt, "").strip()
            
            elif self.model_type == "local":
                # Use local model
                inputs = self.tokenizer(prompt, return_tensors="pt")
                inputs = {k: v.to(self.device) for k, v in inputs.items()}
                
                # Calculate max_new_tokens based on input length and desired total length
                input_length = inputs['input_ids'].shape[1]
                max_new_tokens = max(50, max_length - input_length)  # Ensure at least 50 new tokens
                
                with torch.no_grad():
                    outputs = self.model.generate(
                        **inputs,
                        max_new_tokens=max_new_tokens,
                        temperature=temperature,
                        do_sample=True,
                        pad_token_id=self.tokenizer.eos_token_id
                    )
                
                response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
                return response.replace(prompt, "").strip()
            
            else:
                return "Unknown model type"
                
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return f"Error generating response: {e}"
    
    def generate_sales_email(self, customer_data: Dict[str, Any], email_type: str, tone: str, context: str = "") -> str:
        """Generate a sales email"""
        prompt = f"""
Generate a {tone.lower()} {email_type.lower()} email for a customer.

Customer Information:
- Name: {customer_data.get('name', 'N/A')}
- Company: {customer_data.get('company', 'N/A')}
- Industry: {customer_data.get('industry', 'N/A')}
- Status: {customer_data.get('status', 'N/A')}
- Total Revenue: ${customer_data.get('total_revenue', 0):,.2f}

Additional Context: {context}

Email:
"""
        return self.generate_response(prompt, max_length=400)
    
    def generate_sales_report(self, sales_data: List[Dict[str, Any]], report_type: str, time_period: str) -> str:
        """Generate a sales report"""
        total_revenue = sum(sale.get('amount', 0) for sale in sales_data)
        total_sales = len(sales_data)
        avg_sale = total_revenue / total_sales if total_sales > 0 else 0
        
        prompt = f"""
Generate a {report_type.lower()} report for {time_period.lower()}.

Sales Data:
- Total Sales: {total_sales}
- Total Revenue: ${total_revenue:,.2f}
- Average Sale Value: ${avg_sale:,.2f}
- Time Period: {time_period}

Report:
"""
        return self.generate_response(prompt, max_length=500)
    
    def generate_meeting_summary(self, meeting_title: str, meeting_notes: str, attendees: str, duration: int) -> str:
        """Generate a meeting summary"""
        prompt = f"""
Generate a professional meeting summary with key points, decisions, and action items.

Meeting Details:
- Title: {meeting_title}
- Duration: {duration} minutes
- Attendees: {attendees}
- Notes: {meeting_notes}

Summary:
"""
        return self.generate_response(prompt, max_length=600)
    
    def answer_crm_query(self, query: str, crm_data: Optional[Dict[str, Any]] = None) -> str:
        """Answer CRM-related queries"""
        # Create a much simpler and more focused prompt
        if crm_data:
            # Very concise context to avoid token issues
            context_info = f"Data: {crm_data.get('rows', 0)} rows, {crm_data.get('columns', 0)} columns. Columns: {', '.join(crm_data.get('column_names', [])[:5])}"
            prompt = f"Question: {query}\nContext: {context_info}\nAnswer:"
        else:
            prompt = f"Question: {query}\nAnswer:"
        
        # Use shorter max_length to prevent gibberish
        response = self.generate_response(prompt, max_length=200)
        
        # Validate response quality
        if not response or len(response.strip()) < 10 or response.count('}') > 5:
            return None  # Return None to trigger fallback
        
        return response
    
    def is_available(self) -> bool:
        """Check if a model is loaded"""
        return self.model is not None or self.pipeline is not None
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model"""
        if not self.is_available():
            return {"status": "No model loaded"}
        
        info = {
            "model_type": self.model_type,
            "device": str(self.device),
            "status": "Loaded"
        }
        
        if self.tokenizer:
            info["tokenizer"] = self.tokenizer.__class__.__name__
        
        if self.model:
            info["model"] = self.model.__class__.__name__
        
        if self.pipeline:
            info["pipeline"] = self.pipeline.__class__.__name__
        
        return info

# Pre-configured model options
PRETRAINED_MODELS = {
    # Small models (fast, low resource)
    "distilgpt2": {
        "model_name": "distilgpt2",
        "model_type": "causal",
        "source": "huggingface",
        "description": "Distilled GPT-2, faster and smaller",
        "size": "82M parameters",
        "recommended_for": "Quick testing, low-resource environments"
    },
    "dialoGPT-medium": {
        "model_name": "microsoft/DialoGPT-medium",
        "model_type": "causal",
        "source": "huggingface",
        "description": "Medium-sized conversational model, good for chat",
        "size": "355M parameters",
        "recommended_for": "Conversational AI, chat applications"
    },
    "gpt2-medium": {
        "model_name": "gpt2-medium",
        "model_type": "causal",
        "source": "huggingface",
        "description": "GPT-2 medium, good for text generation",
        "size": "355M parameters",
        "recommended_for": "Text generation, content creation"
    },
    
    # Medium models (balanced)
    "gpt2-large": {
        "model_name": "gpt2-large",
        "model_type": "causal",
        "source": "huggingface",
        "description": "GPT-2 large, better quality",
        "size": "774M parameters",
        "recommended_for": "High-quality text generation"
    },
    "dialoGPT-large": {
        "model_name": "microsoft/DialoGPT-large",
        "model_type": "causal",
        "source": "huggingface",
        "description": "Large conversational model",
        "size": "774M parameters",
        "recommended_for": "Advanced conversational AI"
    },
    
    # Large models (high quality, more resources)
    "gpt2-xl": {
        "model_name": "gpt2-xl",
        "model_type": "causal",
        "source": "huggingface",
        "description": "GPT-2 XL, highest quality",
        "size": "1.5B parameters",
        "recommended_for": "Best quality, high-resource environments"
    },
    
    # Specialized models
    "flan-t5-small": {
        "model_name": "google/flan-t5-small",
        "model_type": "text-generation",
        "source": "huggingface",
        "description": "Instruction-tuned model, good for tasks",
        "size": "80M parameters",
        "recommended_for": "Task-specific instructions, structured outputs"
    },
    "flan-t5-base": {
        "model_name": "google/flan-t5-base",
        "model_type": "text-generation",
        "source": "huggingface",
        "description": "Base instruction-tuned model",
        "size": "250M parameters",
        "recommended_for": "Better instruction following"
    }
}

def list_available_models():
    """List all available pre-trained models"""
    print("🤖 Available Pre-trained Models for CRM")
    print("=" * 60)
    
    for key, model_info in PRETRAINED_MODELS.items():
        print(f"\n📦 {key.upper()}")
        print(f"   Model: {model_info['model_name']}")
        print(f"   Type: {model_info['model_type']}")
        print(f"   Size: {model_info['size']}")
        print(f"   Description: {model_info['description']}")
        print(f"   Recommended for: {model_info['recommended_for']}")

def test_models():
    """Test different models"""
    print("🧪 Testing Different Models")
    print("=" * 40)
    
    # Test with DistilGPT2 (smallest, fastest)
    print("\n1. Testing DistilGPT2...")
    engine1 = UniversalAIEngine({
        "model_name": "distilgpt2",
        "model_type": "causal",
        "source": "huggingface"
    })
    
    if engine1.is_available():
        response = engine1.generate_sales_email(
            {"name": "John", "company": "TechCorp", "industry": "Technology", "status": "active", "total_revenue": 50000},
            "follow-up", "professional", "Recent software purchase"
        )
        print(f"✅ DistilGPT2 Response: {response[:100]}...")
    else:
        print("❌ Failed to load DistilGPT2")
    
    # Test with Flan-T5 (instruction-tuned)
    print("\n2. Testing Flan-T5...")
    engine2 = UniversalAIEngine({
        "model_name": "google/flan-t5-small",
        "model_type": "text-generation",
        "source": "huggingface"
    })
    
    if engine2.is_available():
        response = engine2.generate_sales_email(
            {"name": "Sarah", "company": "MarketingPro", "industry": "Marketing", "status": "active", "total_revenue": 25000},
            "thank you", "friendly", "Long-term partnership"
        )
        print(f"✅ Flan-T5 Response: {response[:100]}...")
    else:
        print("❌ Failed to load Flan-T5")

if __name__ == "__main__":
    list_available_models()
    test_models()
