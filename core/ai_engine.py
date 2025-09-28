"""
AI Engine for the Offline AI CRM Assistant
Integrates with local LLM models (LLaMA, Mistral, GPT4All)
"""
import logging
import time
from typing import Dict, Any, Optional, List, Union
from pathlib import Path
import json

from utils.config import AI_MODELS, DEFAULT_MODEL, PROMPT_CONFIG
from utils.prompts import get_system_prompt, combine_prompts
from utils.helpers import setup_logging

# Setup logging
logger = logging.getLogger(__name__)

class AIEngine:
    """AI Engine for processing CRM tasks using local LLM models"""
    
    def __init__(self, model_name: str = None):
        self.model_name = model_name or DEFAULT_MODEL
        self.model_config = AI_MODELS.get(self.model_name, AI_MODELS[DEFAULT_MODEL])
        self.model = None
        self.is_loaded = False
        
        # Initialize model
        self._load_model()
    
    def _load_model(self):
        """Load the specified AI model"""
        try:
            model_path = Path(self.model_config['path'])
            
            if not model_path.exists():
                logger.warning(f"Model file not found: {model_path}")
                logger.info("Please download the model file and update the path in config.py")
                return
            
            logger.info(f"Loading model: {self.model_config['name']}")
            
            if self.model_config['type'] == 'llama':
                self._load_llama_model()
            elif self.model_config['type'] == 'mistral':
                self._load_mistral_model()
            elif self.model_config['type'] == 'gpt4all':
                self._load_gpt4all_model()
            else:
                logger.error(f"Unsupported model type: {self.model_config['type']}")
                return
            
            self.is_loaded = True
            logger.info(f"Model loaded successfully: {self.model_config['name']}")
            
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            self.is_loaded = False
    
    def _load_llama_model(self):
        """Load LLaMA model using llama-cpp-python"""
        try:
            from llama_cpp import Llama
            
            self.model = Llama(
                model_path=str(self.model_config['path']),
                n_ctx=self.model_config['context_length'],
                n_threads=4,  # Adjust based on your CPU
                n_gpu_layers=0  # Set to > 0 if you have GPU
            )
            
        except ImportError:
            logger.error("llama-cpp-python not installed. Install with: pip install llama-cpp-python")
            raise
        except Exception as e:
            logger.error(f"Error loading LLaMA model: {e}")
            raise
    
    def _load_mistral_model(self):
        """Load Mistral model using llama-cpp-python (compatible format)"""
        try:
            from llama_cpp import Llama
            
            self.model = Llama(
                model_path=str(self.model_config['path']),
                n_ctx=self.model_config['context_length'],
                n_threads=4,
                n_gpu_layers=0
            )
            
        except ImportError:
            logger.error("llama-cpp-python not installed. Install with: pip install llama-cpp-python")
            raise
        except Exception as e:
            logger.error(f"Error loading Mistral model: {e}")
            raise
    
    def _load_gpt4all_model(self):
        """Load GPT4All model using gpt4all"""
        try:
            from gpt4all import GPT4All
            
            self.model = GPT4All(
                model_name=str(self.model_config['path']),
                model_path=str(Path(self.model_config['path']).parent)
            )
            
        except ImportError:
            logger.error("gpt4all not installed. Install with: pip install gpt4all")
            raise
        except Exception as e:
            logger.error(f"Error loading GPT4All model: {e}")
            raise
    
    def generate_response(self, prompt: str, context: str = "general", 
                         max_tokens: int = None, temperature: float = None) -> str:
        """Generate AI response using the loaded model"""
        if not self.is_loaded or not self.model:
            return "Error: AI model not loaded. Please check your model configuration."
        
        try:
            # Get system prompt for context
            system_prompt = get_system_prompt(context)
            
            # Combine system and user prompts
            full_prompt = combine_prompts(system_prompt, prompt)
            
            # Set parameters
            max_tokens = max_tokens or self.model_config.get('max_tokens', 1000)
            temperature = temperature or self.model_config.get('temperature', 0.7)
            
            logger.info(f"Generating response with {max_tokens} max tokens, temperature {temperature}")
            
            start_time = time.time()
            
            if self.model_config['type'] in ['llama', 'mistral']:
                response = self._generate_llama_response(full_prompt, max_tokens, temperature)
            elif self.model_config['type'] == 'gpt4all':
                response = self._generate_gpt4all_response(full_prompt, max_tokens, temperature)
            else:
                response = "Error: Unsupported model type"
            
            generation_time = time.time() - start_time
            logger.info(f"Response generated in {generation_time:.2f} seconds")
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            return f"Error generating response: {str(e)}"
    
    def _generate_llama_response(self, prompt: str, max_tokens: int, temperature: float) -> str:
        """Generate response using LLaMA/Mistral model"""
        try:
            response = self.model(
                prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                stop=["User:", "\n\nUser:", "Human:", "\n\nHuman:"],
                echo=False
            )
            
            if isinstance(response, dict) and 'choices' in response:
                return response['choices'][0]['text'].strip()
            elif isinstance(response, str):
                return response.strip()
            else:
                return str(response).strip()
                
        except Exception as e:
            logger.error(f"Error in LLaMA response generation: {e}")
            return f"Error: {str(e)}"
    
    def _generate_gpt4all_response(self, prompt: str, max_tokens: int, temperature: float) -> str:
        """Generate response using GPT4All model"""
        try:
            response = self.model.generate(
                prompt,
                max_tokens=max_tokens,
                temp=temperature,
                top_k=40,
                top_p=0.9,
                repeat_penalty=1.1
            )
            
            return response.strip()
            
        except Exception as e:
            logger.error(f"Error in GPT4All response generation: {e}")
            return f"Error: {str(e)}"
    
    def generate_email(self, email_type: str, customer_data: Dict[str, Any], 
                      additional_context: str = "") -> Dict[str, str]:
        """Generate sales email based on customer data"""
        try:
            # Prepare email generation prompt
            if email_type == "follow_up":
                prompt = f"""
                Generate a follow-up sales email for {customer_data.get('name', 'the customer')} from {customer_data.get('company', 'our company')}.
                
                Customer Context:
                - Industry: {customer_data.get('industry', 'Unknown')}
                - Last Contact: {customer_data.get('last_contact', 'Unknown')}
                - Total Revenue: ${customer_data.get('total_revenue', 0):,.2f}
                - Last Purchase: {customer_data.get('last_purchase_date', 'Unknown')}
                - Status: {customer_data.get('status', 'Unknown')}
                
                Additional Context: {additional_context}
                
                Requirements:
                - Professional and personalized tone
                - Reference specific customer details
                - Clear call to action
                - Keep under 150 words
                - Include subject line
                """
            elif email_type == "welcome":
                prompt = f"""
                Generate a welcome email for new customer {customer_data.get('name', 'the customer')} from {customer_data.get('company', 'our company')}.
                
                Customer Details:
                - Industry: {customer_data.get('industry', 'Unknown')}
                - Sign-up Date: {customer_data.get('created_date', 'Unknown')}
                
                Requirements:
                - Warm and welcoming tone
                - Explain next steps
                - Include onboarding information
                - Professional but friendly
                - Keep under 120 words
                - Include subject line
                """
            else:
                prompt = f"""
                Generate a {email_type} email for {customer_data.get('name', 'the customer')} from {customer_data.get('company', 'our company')}.
                
                Customer Profile:
                - Industry: {customer_data.get('industry', 'Unknown')}
                - Total Revenue: ${customer_data.get('total_revenue', 0):,.2f}
                
                Additional Context: {additional_context}
                
                Requirements:
                - Professional tone
                - Personalize based on customer data
                - Clear value proposition
                - Strong call to action
                - Keep under 140 words
                - Include subject line
                """
            
            # Generate response
            response = self.generate_response(prompt, context="email")
            
            # Parse response to extract subject and body
            lines = response.split('\n')
            subject = ""
            body = []
            
            for line in lines:
                line = line.strip()
                if line.startswith('Subject:') or line.startswith('Subject line:'):
                    subject = line.split(':', 1)[1].strip()
                elif line and not line.startswith('Subject'):
                    body.append(line)
            
            # If no subject found, create one
            if not subject:
                subject = f"Follow-up from {customer_data.get('company', 'our company')}"
            
            # Join body lines
            email_body = '\n\n'.join(body)
            
            return {
                'subject': subject,
                'body': email_body,
                'type': email_type,
                'customer_name': customer_data.get('name', 'Customer'),
                'company': customer_data.get('company', 'Our Company')
            }
            
        except Exception as e:
            logger.error(f"Error generating email: {e}")
            return {
                'subject': 'Error generating email',
                'body': f'An error occurred while generating the email: {str(e)}',
                'type': email_type,
                'customer_name': customer_data.get('name', 'Customer'),
                'company': customer_data.get('company', 'Our Company')
            }
    
    def generate_meeting_summary(self, meeting_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate meeting summary with action items"""
        try:
            prompt = f"""
            Create a concise meeting summary for the {meeting_data.get('meeting_type', 'general')} meeting.
            
            Meeting Details:
            - Title: {meeting_data.get('title', 'Unknown')}
            - Date: {meeting_data.get('date', 'Unknown')}
            - Attendees: {', '.join(meeting_data.get('attendees', []))}
            - Duration: {meeting_data.get('duration', 60)} minutes
            
            Meeting Content:
            {meeting_data.get('notes', 'No notes provided')}
            
            Requirements:
            - Executive summary (2-3 sentences)
            - Key discussion points (bullet points)
            - Decisions made
            - Action items with owners and deadlines
            - Next steps
            - Keep total summary under 300 words
            """
            
            # Generate summary
            summary = self.generate_response(prompt, context="meeting")
            
            # Extract action items
            action_items_prompt = f"""
            Extract action items from the following meeting summary:
            
            Meeting: {meeting_data.get('title', 'Unknown')}
            Date: {meeting_data.get('date', 'Unknown')}
            
            Summary:
            {summary}
            
            Requirements:
            - List each action item clearly
            - Assign ownership to specific people
            - Set realistic deadlines
            - Include priority level (High/Medium/Low)
            - Make items specific and measurable
            """
            
            action_items_text = self.generate_response(action_items_prompt, context="meeting")
            
            return {
                'summary': summary,
                'action_items': action_items_text,
                'meeting_title': meeting_data.get('title', 'Unknown'),
                'meeting_date': meeting_data.get('date', 'Unknown'),
                'attendees': meeting_data.get('attendees', [])
            }
            
        except Exception as e:
            logger.error(f"Error generating meeting summary: {e}")
            return {
                'summary': f'Error generating summary: {str(e)}',
                'action_items': '',
                'meeting_title': meeting_data.get('title', 'Unknown'),
                'meeting_date': meeting_data.get('date', 'Unknown'),
                'attendees': meeting_data.get('attendees', [])
            }
    
    def generate_sales_report(self, sales_data: List[Dict[str, Any]], 
                            customer_data: List[Dict[str, Any]], 
                            report_type: str = "monthly_summary") -> str:
        """Generate sales report from data"""
        try:
            if report_type == "monthly_summary":
                prompt = f"""
                Generate a monthly sales report based on the following data:
                
                Sales Data:
                {json.dumps(sales_data[:10], indent=2)}  # Show first 10 sales
                
                Customer Data:
                {json.dumps(customer_data[:10], indent=2)}  # Show first 10 customers
                
                Requirements:
                - Executive summary
                - Key performance indicators
                - Top performers (customers and products)
                - Areas of concern
                - Recommendations for next month
                - Use natural language, not just numbers
                - Keep under 400 words
                """
            elif report_type == "customer_analysis":
                prompt = f"""
                Analyze customer data and provide insights:
                
                Customer Data:
                {json.dumps(customer_data[:15], indent=2)}
                
                Sales Data:
                {json.dumps(sales_data[:15], indent=2)}
                
                Requirements:
                - Customer segmentation analysis
                - Revenue trends
                - Customer lifetime value insights
                - Churn risk assessment
                - Growth opportunities
                - Actionable recommendations
                - Keep under 350 words
                """
            else:
                prompt = f"""
                Create a {report_type} report based on the following data:
                
                Sales Data:
                {json.dumps(sales_data[:10], indent=2)}
                
                Customer Data:
                {json.dumps(customer_data[:10], indent=2)}
                
                Requirements:
                - Clear analysis and insights
                - Actionable recommendations
                - Professional business language
                - Keep under 300 words
                """
            
            return self.generate_response(prompt, context="report")
            
        except Exception as e:
            logger.error(f"Error generating sales report: {e}")
            return f"Error generating report: {str(e)}"
    
    def answer_crm_query(self, query: str, crm_data: Dict[str, Any]) -> str:
        """Answer natural language queries about CRM data"""
        try:
            prompt = f"""
            Answer the following question about CRM data:
            
            Question: {query}
            
            Available Data:
            {json.dumps(crm_data, indent=2)}
            
            Requirements:
            - Provide a clear, accurate answer
            - Use specific data when available
            - If data is insufficient, explain what's missing
            - Suggest related insights
            - Keep response under 200 words
            """
            
            return self.generate_response(prompt, context="chatbot")
            
        except Exception as e:
            logger.error(f"Error answering CRM query: {e}")
            return f"Error answering query: {str(e)}"
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the loaded model"""
        return {
            'name': self.model_config['name'],
            'type': self.model_config['type'],
            'path': self.model_config['path'],
            'context_length': self.model_config['context_length'],
            'max_tokens': self.model_config['max_tokens'],
            'temperature': self.model_config['temperature'],
            'is_loaded': self.is_loaded,
            'model_name': self.model_name
        }
    
    def change_model(self, new_model_name: str) -> bool:
        """Change to a different AI model"""
        try:
            if new_model_name not in AI_MODELS:
                logger.error(f"Unknown model: {new_model_name}")
                return False
            
            logger.info(f"Changing model from {self.model_name} to {new_model_name}")
            
            # Unload current model
            self.model = None
            self.is_loaded = False
            
            # Load new model
            self.model_name = new_model_name
            self.model_config = AI_MODELS[new_model_name]
            self._load_model()
            
            return self.is_loaded
            
        except Exception as e:
            logger.error(f"Error changing model: {e}")
            return False
    
    def is_available(self) -> bool:
        """Check if AI engine is available and ready"""
        return self.is_loaded and self.model is not None
