"""
AI Prompt Templates for the Offline AI CRM Assistant
"""

# System Prompts
SYSTEM_PROMPTS = {
    "general": """You are a helpful AI assistant for a CRM system. You help with sales emails, meeting summaries, sales reports, and answering questions about customer data. Always be professional, concise, and actionable in your responses.""",
    
    "email": """You are an expert sales professional. Generate personalized, professional sales emails that are engaging, specific to the customer's situation, and include clear calls to action. Use the customer's data to make the email relevant and personal.""",
    
    "meeting": """You are a meeting facilitator and note-taker. Create concise, well-structured meeting summaries that highlight key points, decisions made, and action items with clear ownership and deadlines.""",
    
    "report": """You are a business analyst. Generate clear, insightful reports from sales data that highlight trends, opportunities, and actionable insights. Use natural language that business stakeholders can easily understand.""",
    
    "chatbot": """You are a CRM assistant that helps users understand their customer data. Answer questions clearly and provide insights based on the available data. If you don't have enough information, ask clarifying questions."""
}

# Email Generation Prompts
EMAIL_PROMPTS = {
    "follow_up": """Generate a follow-up sales email for {customer_name} from {company_name}.

Customer Context:
- Industry: {industry}
- Last Contact: {last_contact}
- Total Revenue: ${total_revenue}
- Last Purchase: {last_purchase_date}
- Status: {status}

Email Type: {email_type}
Additional Context: {additional_context}

Requirements:
- Professional and personalized tone
- Reference specific customer details
- Clear call to action
- Keep under 150 words
- Include subject line""",

    "welcome": """Generate a welcome email for new customer {customer_name} from {company_name}.

Customer Details:
- Industry: {industry}
- Sign-up Date: {created_date}
- Initial Interest: {initial_interest}

Requirements:
- Warm and welcoming tone
- Explain next steps
- Include onboarding information
- Professional but friendly
- Keep under 120 words
- Include subject line""",

    "promotional": """Generate a promotional email for {customer_name} from {company_name}.

Customer Profile:
- Industry: {industry}
- Purchase History: {purchase_history}
- Total Revenue: ${total_revenue}

Promotion Details:
- Product/Service: {product_service}
- Offer: {offer_details}
- Expiration: {expiration_date}

Requirements:
- Compelling and urgent tone
- Personalize based on customer data
- Clear value proposition
- Strong call to action
- Keep under 140 words
- Include subject line"""
}

# Meeting Summary Prompts
MEETING_PROMPTS = {
    "summary": """Create a concise meeting summary for the {meeting_type} meeting.

Meeting Details:
- Date: {meeting_date}
- Attendees: {attendees}
- Duration: {duration}

Meeting Content:
{meeting_content}

Requirements:
- Executive summary (2-3 sentences)
- Key discussion points (bullet points)
- Decisions made
- Action items with owners and deadlines
- Next steps
- Keep total summary under 300 words""",

    "action_items": """Extract action items from the following meeting notes:

Meeting: {meeting_title}
Date: {meeting_date}

Notes:
{meeting_notes}

Requirements:
- List each action item clearly
- Assign ownership to specific people
- Set realistic deadlines
- Include priority level (High/Medium/Low)
- Make items specific and measurable"""
}

# Sales Report Prompts
REPORT_PROMPTS = {
    "monthly_summary": """Generate a monthly sales report for {month_year} based on the following data:

Sales Data:
{sales_data}

Customer Data:
{customer_data}

Requirements:
- Executive summary
- Key performance indicators
- Top performers (customers and products)
- Areas of concern
- Recommendations for next month
- Use natural language, not just numbers
- Keep under 400 words""",

    "customer_analysis": """Analyze customer data and provide insights:

Customer Data:
{customer_data}

Sales Data:
{sales_data}

Requirements:
- Customer segmentation analysis
- Revenue trends
- Customer lifetime value insights
- Churn risk assessment
- Growth opportunities
- Actionable recommendations
- Keep under 350 words""",

    "performance_review": """Create a sales performance review for {period}:

Performance Data:
{performance_data}

Targets:
{targets}

Requirements:
- Performance vs. targets
- Key achievements
- Areas for improvement
- Success factors
- Next period goals
- Keep under 300 words"""
}

# CRM Chatbot Prompts
CHATBOT_PROMPTS = {
    "customer_query": """Answer the following question about CRM data:

Question: {user_question}

Available Data:
{crm_data}

Requirements:
- Provide a clear, accurate answer
- Use specific data when available
- If data is insufficient, explain what's missing
- Suggest related insights
- Keep response under 200 words""",

    "data_analysis": """Analyze the following CRM data and provide insights:

Query: {user_query}
Data: {crm_data}

Requirements:
- Identify key patterns and trends
- Highlight important metrics
- Provide actionable insights
- Suggest follow-up questions
- Keep analysis under 250 words""",

    "search_results": """Present search results for the following query:

Query: {search_query}
Results: {search_results}

Requirements:
- Summarize findings clearly
- Highlight most relevant results
- Suggest refinements if needed
- Provide actionable next steps
- Keep summary under 200 words"""
}

# Data Processing Prompts
DATA_PROMPTS = {
    "data_cleaning": """Clean and validate the following CRM data:

Data: {raw_data}
Expected Fields: {expected_fields}

Requirements:
- Identify missing or invalid data
- Suggest data quality improvements
- Provide cleaned data structure
- Flag potential issues
- Keep response under 200 words""",

    "data_import": """Process and import the following data into the CRM system:

Source Data: {source_data}
Target Schema: {target_schema}

Requirements:
- Map source fields to target fields
- Identify data transformations needed
- Flag any data quality issues
- Suggest import strategy
- Keep response under 200 words"""
}

# Helper Functions
def format_prompt(template: str, **kwargs) -> str:
    """Format a prompt template with provided variables"""
    try:
        return template.format(**kwargs)
    except KeyError as e:
        return f"Error: Missing required variable {e} in prompt template"

def get_system_prompt(context: str = "general") -> str:
    """Get the appropriate system prompt for a given context"""
    return SYSTEM_PROMPTS.get(context, SYSTEM_PROMPTS["general"])

def combine_prompts(system_prompt: str, user_prompt: str) -> str:
    """Combine system and user prompts for LLM input"""
    return f"{system_prompt}\n\nUser: {user_prompt}\n\nAssistant:"
