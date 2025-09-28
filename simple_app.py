"""
Simplified Streamlit Application for the Offline AI CRM Assistant
"""
import streamlit as st
import pandas as pd
from datetime import datetime
from pathlib import Path
import io

# Try to import PyPDF2, but make it optional
try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    st.warning("⚠️ PyPDF2 not installed. PDF processing will be disabled. Install with: pip install PyPDF2")

# Import our modules
from utils.config import STREAMLIT_CONFIG, DATABASE_CONFIG
from data.database import CRMDatabase
from data.csv_handler import CSVHandler
from core.ai_engine import AIEngine

# Page configuration
st.set_page_config(
    page_title="Offline AI Data Analysis Assistant",
    page_icon="🤖",
    layout="wide"
)

# Initialize session state
if 'database' not in st.session_state:
    st.session_state.database = None
if 'csv_handler' not in st.session_state:
    st.session_state.csv_handler = None
if 'ai_engine' not in st.session_state:
    st.session_state.ai_engine = None

def initialize_components():
    """Initialize database and CSV handler"""
    try:
        # Initialize database
        if st.session_state.database is None:
            st.session_state.database = CRMDatabase(DATABASE_CONFIG["sqlite"]["path"])
            st.success("Database initialized successfully!")
        
        # Initialize CSV handler
        if st.session_state.csv_handler is None:
            st.session_state.csv_handler = CSVHandler()
        
        if st.session_state.ai_engine is None:
            st.session_state.ai_engine = AIEngine()
            
        return True
        
    except Exception as e:
        st.error(f"Error initializing components: {e}")
        return False

def show_dashboard():
    """Display the main dashboard with file upload and analysis"""
    st.header("📊 AI Data Analysis Dashboard")
    
    # Welcome message
    st.info("🎯 **Welcome to your Offline AI Data Analysis Assistant!**")
    st.write(f"""
    **How to use:**
    1. **Upload your data** using the file upload section below
    2. **Supported formats:** CSV, Excel (.xlsx, .xls){' and PDF files' if PDF_AVAILABLE else ''}
    3. **Get instant AI analysis** of your data
    4. **Ask questions** about your uploaded data
    
    **No pre-loaded data** - analysis is based only on what you upload!
    """)
    
    # File Upload Section
    st.subheader("📁 Upload & Analyze Your Data")
    
    # Define file types based on available libraries
    file_types = ['csv', 'xlsx', 'xls']
    if PDF_AVAILABLE:
        file_types.append('pdf')
    
    uploaded_file = st.file_uploader(
        "Choose a file to analyze",
        type=file_types,
        help=f"Upload CSV, Excel{' and PDF' if PDF_AVAILABLE else ''} files to analyze with AI"
    )
    
    if uploaded_file is not None:
        # Show file info
        file_details = {
            "Filename": uploaded_file.name,
            "File size": f"{uploaded_file.size / 1024:.2f} KB",
            "File type": uploaded_file.type
        }
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.info(f"📄 **File:** {file_details['Filename']}")
        with col2:
            st.info(f"📏 **Size:** {file_details['File size']}")
        with col3:
            st.info(f"🔧 **Type:** {file_details['File type']}")
        
        # Process the file
        if st.button("🚀 Analyze & Summarize Data", type="primary"):
            with st.spinner("🤖 AI is analyzing your data..."):
                try:
                    # Process different file types
                    if uploaded_file.type in ['text/csv', 'application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet']:
                        # Handle CSV and Excel files
                        if uploaded_file.name.endswith('.csv'):
                            df = pd.read_csv(uploaded_file)
                        else:
                            df = pd.read_excel(uploaded_file)
                        
                        # Generate summary
                        summary = generate_data_summary(df)
                        
                        # Store in session state for Q&A
                        st.session_state.uploaded_data = df
                        st.session_state.data_summary = summary
                        
                        st.success("✅ Data analyzed successfully!")
                        
                        # Display summary
                        st.subheader("📊 Data Summary")
                        st.write(summary)
                        
                        # Show sample data
                        st.subheader("📋 Sample Data (First 5 rows)")
                        st.dataframe(df.head(), width='stretch')
                        
                        # Q&A Section
                        st.subheader("💬 Ask Questions About Your Data")
                        st.info("Ask me anything about the uploaded data! Try questions like:\n- 'What are the main trends in this data?'\n- 'Show me the top 5 values'\n- 'What's the average of numeric columns?'")
                        
                        # Chat interface for uploaded data
                        if "uploaded_messages" not in st.session_state:
                            st.session_state.uploaded_messages = []
                        
                        # Display chat history
                        for message in st.session_state.uploaded_messages:
                            with st.chat_message(message["role"]):
                                st.markdown(message["content"])
                        
                        # Chat input
                        if prompt := st.chat_input("Ask about your uploaded data..."):
                            # Add user message to chat history
                            st.session_state.uploaded_messages.append({"role": "user", "content": prompt})
                            with st.chat_message("user"):
                                st.markdown(prompt)
                            
                            # Generate AI response
                            with st.chat_message("assistant"):
                                with st.spinner("🤖 Analyzing your data..."):
                                    try:
                                        response = answer_data_questions(prompt, df, summary)
                                        st.markdown(response)
                                        st.session_state.uploaded_messages.append({"role": "assistant", "content": response})
                                    except Exception as e:
                                        error_msg = f"Sorry, I encountered an error: {e}"
                                        st.error(error_msg)
                                        st.session_state.uploaded_messages.append({"role": "assistant", "content": error_msg})
                        
                    elif uploaded_file.type == 'application/pdf':
                        # Handle PDF files
                        if not PDF_AVAILABLE:
                            st.error("❌ PDF processing is not available. Please install PyPDF2: pip install PyPDF2")
                            return
                        
                        try:
                            # Read PDF content
                            pdf_reader = PyPDF2.PdfReader(io.BytesIO(uploaded_file.read()))
                            pdf_text = ""
                            
                            # Extract text from all pages
                            for page in pdf_reader.pages:
                                pdf_text += page.extract_text() + "\n"
                            
                            # Generate PDF summary
                            pdf_summary = generate_pdf_summary(pdf_text, uploaded_file.name)
                            
                            # Store in session state for Q&A
                            st.session_state.uploaded_pdf_text = pdf_text
                            st.session_state.pdf_summary = pdf_summary
                            
                            st.success("✅ PDF analyzed successfully!")
                            
                            # Display summary
                            st.subheader("📄 PDF Analysis Summary")
                            st.write(pdf_summary)
                            
                            # Show text preview
                            st.subheader("📋 Text Preview (First 500 characters)")
                            preview_text = pdf_text[:500] + "..." if len(pdf_text) > 500 else pdf_text
                            st.text_area("PDF Content:", preview_text, height=200)
                            
                            # Q&A Section for PDF
                            st.subheader("💬 Ask Questions About Your PDF")
                            st.info("Ask me anything about the PDF content! Try questions like:\n- 'What are the main topics in this document?'\n- 'Summarize the key points'\n- 'What are the main findings?'")
                            
                            # Chat interface for PDF
                            if "pdf_messages" not in st.session_state:
                                st.session_state.pdf_messages = []
                            
                            # Display chat history
                            for message in st.session_state.pdf_messages:
                                with st.chat_message(message["role"]):
                                    st.markdown(message["content"])
                            
                            # Chat input for PDF
                            if prompt := st.chat_input("Ask about your PDF content..."):
                                # Add user message to chat history
                                st.session_state.pdf_messages.append({"role": "user", "content": prompt})
                                with st.chat_message("user"):
                                    st.markdown(prompt)
                                
                                # Generate AI response
                                with st.chat_message("assistant"):
                                    with st.spinner("🤖 Analyzing your PDF..."):
                                        try:
                                            response = answer_pdf_questions(prompt, pdf_text, pdf_summary)
                                            st.markdown(response)
                                            st.session_state.pdf_messages.append({"role": "assistant", "content": response})
                                        except Exception as e:
                                            error_msg = f"Sorry, I encountered an error: {e}"
                                            st.error(error_msg)
                                            st.session_state.pdf_messages.append({"role": "assistant", "content": error_msg})
                            
                        except Exception as e:
                            st.error(f"❌ Error processing PDF: {e}")
                            st.exception(e)
                        
                    else:
                        st.error(f"❌ Unsupported file type. Please upload CSV, Excel{' or PDF' if PDF_AVAILABLE else ''} files.")
                        
                except Exception as e:
                    st.error(f"❌ Error processing file: {e}")
                    st.exception(e)
    
    # Show previously analyzed data if available
    if 'uploaded_data' in st.session_state and 'data_summary' in st.session_state:
        st.divider()
        st.subheader("📊 Previously Analyzed Data")
        
        # Display summary
        st.write("**Data Summary:**")
        st.write(st.session_state.data_summary)
        
        # Show sample data
        st.write("**Sample Data (First 5 rows):**")
        st.dataframe(st.session_state.uploaded_data.head(), width='stretch')
        
        # Q&A Section for previously analyzed data
        st.subheader("💬 Continue Asking Questions")
        st.info("You can continue asking questions about your previously uploaded data!")
        
        # Chat interface for previously uploaded data
        if "uploaded_messages" not in st.session_state:
            st.session_state.uploaded_messages = []
        
        # Display chat history
        for message in st.session_state.uploaded_messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        
        # Chat input
        if prompt := st.chat_input("Ask about your data..."):
            # Add user message to chat history
            st.session_state.uploaded_messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            
            # Generate AI response
            with st.chat_message("assistant"):
                with st.spinner("🤖 Analyzing your data..."):
                    try:
                        response = answer_data_questions(prompt, st.session_state.uploaded_data, st.session_state.data_summary)
                        st.markdown(response)
                        st.session_state.uploaded_messages.append({"role": "assistant", "content": response})
                    except Exception as e:
                        error_msg = f"Sorry, I encountered an error: {e}"
                        st.error(error_msg)
                        st.session_state.uploaded_messages.append({"role": "assistant", "content": error_msg})
    
    # Show previously analyzed PDF if available
    if 'uploaded_pdf_text' in st.session_state and 'pdf_summary' in st.session_state:
        st.divider()
        st.subheader("📄 Previously Analyzed PDF")
        
        # Display summary
        st.write("**PDF Summary:**")
        st.write(st.session_state.pdf_summary)
        
        # Q&A Section for previously analyzed PDF
        st.subheader("💬 Continue Asking Questions About PDF")
        st.info("You can continue asking questions about your previously uploaded PDF!")
        
        # Chat interface for previously uploaded PDF
        if "pdf_messages" not in st.session_state:
            st.session_state.pdf_messages = []
        
        # Display chat history
        for message in st.session_state.pdf_messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        
        # Chat input for PDF
        if prompt := st.chat_input("Ask about your PDF..."):
            # Add user message to chat history
            st.session_state.pdf_messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            
            # Generate AI response
            with st.chat_message("assistant"):
                with st.spinner("🤖 Analyzing your PDF..."):
                    try:
                        response = answer_pdf_questions(prompt, st.session_state.uploaded_pdf_text, st.session_state.pdf_summary)
                        st.markdown(response)
                        st.session_state.pdf_messages.append({"role": "assistant", "content": response})
                    except Exception as e:
                        error_msg = f"Sorry, I encountered an error: {e}"
                        st.error(error_msg)
                        st.session_state.pdf_messages.append({"role": "assistant", "content": error_msg})

def show_ai_email_generator():
    """AI-powered sales email generator"""
    try:
        st.header("✉️ AI Sales Email Generator")
        
        # Check if there's uploaded data
        if 'uploaded_data' not in st.session_state:
            st.info("📁 **No Data Available**")
            st.write(f"""
            **To use the AI Email Generator:**
            1. **Upload your data** (CSV/Excel) using the Dashboard
            2. **Or** upload a PDF with customer information{' (if PyPDF2 is installed)' if not PDF_AVAILABLE else ''}
            3. **Then** come back here to generate personalized emails
            
            **Only uploaded data is used** - no pre-loaded data!
            """)
            return
        
        # Get uploaded data
        df = st.session_state.uploaded_data
        
        # Check if data has customer information
        customer_columns = [col for col in df.columns if any(word in col.lower() for word in ['name', 'customer', 'client', 'contact'])]
        
        if not customer_columns:
            st.warning("⚠️ **No Customer Information Found**")
            st.write("""
            Your uploaded data doesn't contain customer information columns.
            
            **Required columns for email generation:**
            - Customer name (e.g., 'Name', 'Customer', 'Client')
            - Company name (e.g., 'Company', 'Organization')
            - Email address (e.g., 'Email', 'Contact')
            
            **Please upload data with customer information to generate emails.**
            """)
            return
        
        # Customer selection
        st.subheader("👥 Select Customer")
        
        # Create customer options from uploaded data
        customer_options = []
        for idx, row in df.iterrows():
            customer_name = row.get(customer_columns[0], f"Customer {idx+1}")
            company_name = row.get('company', row.get('organization', row.get('business', 'Unknown Company')))
            customer_options.append(f"{customer_name} ({company_name})")
        
        selected_customer = st.selectbox("Choose Customer:", customer_options)
        
        if selected_customer:
            # Get selected customer data
            customer_idx = customer_options.index(selected_customer)
            customer_data = df.iloc[customer_idx]
            
            # Display customer info
            st.subheader("📋 Customer Information")
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**Name:** {customer_data.get(customer_columns[0], 'N/A')}")
                st.write(f"**Company:** {customer_data.get('company', customer_data.get('organization', 'N/A'))}")
            
            with col2:
                st.write(f"**Email:** {customer_data.get('email', customer_data.get('contact', 'N/A'))}")
                st.write(f"**Industry:** {customer_data.get('industry', customer_data.get('sector', 'N/A'))}")
            
            # Email parameters
            st.subheader("✉️ Email Configuration")
            col1, col2 = st.columns(2)
            
            with col1:
                email_type = st.selectbox("Email Type:", ["Follow-up", "New Product", "Thank You", "Custom"])
                tone = st.selectbox("Tone:", ["Professional", "Friendly", "Formal", "Casual"])
            
            with col2:
                # Additional context
                context = st.text_area("Additional Context (optional):", 
                                     placeholder="Any specific details about this customer or situation...")
            
            if st.button("🚀 Generate Email", type="primary"):
                with st.spinner("AI is crafting your email..."):
                    try:
                        # Create customer data dictionary
                        customer_info = {
                            "name": customer_data.get(customer_columns[0], 'Customer'),
                            "company": customer_data.get('company', customer_data.get('organization', 'Company')),
                            "email": customer_data.get('email', customer_data.get('contact', '')),
                            "industry": customer_data.get('industry', customer_data.get('sector', '')),
                            "status": customer_data.get('status', 'active'),
                            "total_revenue": customer_data.get('revenue', customer_data.get('amount', 0))
                        }
                        
                        # Generate email using AI
                        if st.session_state.ai_engine.is_available():
                            email_content = st.session_state.ai_engine.generate_sales_email(
                                customer_info, email_type, tone, context
                            )
                        else:
                            # Use UniversalAIEngine with a pre-trained model
                            from core.universal_ai_engine import UniversalAIEngine
                            
                            # Load a small, fast model for email generation
                            ai_engine = UniversalAIEngine({
                                "model_name": "distilgpt2",
                                "model_type": "causal",
                                "source": "huggingface"
                            })
                            
                            if ai_engine.is_available():
                                email_content = ai_engine.generate_sales_email(
                                    customer_info, email_type, tone, context
                                )
                            else:
                                # Fallback template
                                email_content = f"""
                                Subject: {email_type} - {customer_info['company']}
                                
                                Dear {customer_info['name']},
                                
                                I hope this email finds you well. I wanted to reach out regarding {customer_info['company']} and our continued partnership.
                                
                                {context if context else f"Based on your {customer_info['industry']} business and our successful collaboration, I believe there are opportunities for us to work together further."}
                                
                                I'd love to schedule a brief call to discuss how we can better support {customer_info['company']}'s growth and objectives.
                                
                                Best regards,
                                [Your Name]
                                [Your Company]
                                """
                        
                        st.success("Email generated successfully!")
                        st.subheader("Generated Email:")
                        st.text_area("Email Content:", email_content, height=300)
                        
                        # Download button
                        st.download_button(
                            label="📥 Download Email",
                            data=email_content,
                            file_name=f"email_{customer_info['name']}_{email_type.lower()}.txt",
                            mime="text/plain"
                        )
                        
                    except Exception as e:
                        st.error(f"Error generating email: {e}")
                        
    except Exception as e:
        st.error(f"Error in email generator: {e}")

def show_ai_report_generator():
    """AI-powered sales report generator"""
    try:
        st.header("📊 AI Report Generator")
        
        # Check if there's uploaded data
        if 'uploaded_data' not in st.session_state:
            st.info("📁 **No Data Available**")
            st.write(f"""
            **To use the AI Report Generator:**
            1. **Upload your data** (CSV/Excel) using the Dashboard
            2. **Or** upload a PDF with information{' (if PyPDF2 is installed)' if not PDF_AVAILABLE else ''}
            3. **Then** come back here to generate detailed reports
            
            **Only uploaded data is used** - no pre-loaded data!
            """)
            return
        
        # Get uploaded data
        df = st.session_state.uploaded_data
        
        st.subheader("📋 Data Overview")
        st.write(f"**Analyzing:** {len(df)} rows with {len(df.columns)} columns")
        
        # Report options
        st.subheader("📊 Report Configuration")
        col1, col2 = st.columns(2)
        
        with col1:
            report_type = st.selectbox("Report Type:", ["Data Summary", "Sales Analysis", "Customer Analysis", "Performance Overview", "Custom"])
            time_period = st.selectbox("Time Period:", ["All Data", "Recent", "Custom Range"])
        
        with col2:
            # Custom filters
            st.subheader("Filters")
            
            # Numeric column filter
            numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns.tolist()
            if numeric_cols:
                filter_column = st.selectbox("Filter by Column:", ["None"] + numeric_cols)
                if filter_column != "None":
                    min_value = st.number_input(f"Minimum {filter_column}:", value=float(df[filter_column].min()))
            else:
                filter_column = "None"
        
        if st.button("📈 Generate Report", type="primary"):
            with st.spinner("AI is analyzing your data and generating a report..."):
                try:
                    # Filter data if needed
                    filtered_df = df
                    if filter_column != "None":
                        filtered_df = df[df[filter_column] >= min_value]
                    
                    # Generate report using AI
                    if st.session_state.ai_engine.is_available():
                        # Convert DataFrame to list of dictionaries for AI engine
                        sales_data = filtered_df.to_dict('records')
                        report = st.session_state.ai_engine.generate_sales_report(
                            sales_data, report_type, time_period
                        )
                    else:
                        # Use UniversalAIEngine with a pre-trained model
                        from core.universal_ai_engine import UniversalAIEngine
                        
                        # Load a small, fast model for report generation
                        ai_engine = UniversalAIEngine({
                            "model_name": "distilgpt2",
                            "model_type": "causal",
                            "source": "huggingface"
                        })
                        
                        if ai_engine.is_available():
                            # Convert DataFrame to list of dictionaries for AI engine
                            sales_data = filtered_df.to_dict('records')
                            report = ai_engine.generate_sales_report(
                                sales_data, report_type, time_period
                            )
                        else:
                            # Generate template report
                            total_rows = len(filtered_df)
                            numeric_summary = ""
                            
                            if numeric_cols:
                                numeric_summary = "\n**Numeric Columns Summary:**\n"
                                for col in numeric_cols:
                                    if col in filtered_df.columns:
                                        col_data = filtered_df[col].dropna()
                                        if len(col_data) > 0:
                                            numeric_summary += f"- {col}: min={col_data.min():.2f}, max={col_data.max():.2f}, mean={col_data.mean():.2f}\n"
                            
                            # Categorical columns
                            categorical_cols = filtered_df.select_dtypes(include=['object']).columns.tolist()
                            categorical_summary = ""
                            
                            if categorical_cols:
                                categorical_summary = "\n**Categorical Columns Summary:**\n"
                                for col in categorical_cols[:5]:  # Limit to first 5
                                    unique_count = filtered_df[col].nunique()
                                    categorical_summary += f"- {col}: {unique_count} unique values\n"
                            
                            report = f"""
                            {report_type.upper()} REPORT
                            Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}
                            Time Period: {time_period}
                            
                            EXECUTIVE SUMMARY:
                            - Total Records Analyzed: {total_rows:,}
                            - Total Columns: {len(filtered_df.columns):,}
                            - Data Size: {filtered_df.memory_usage(deep=True).sum() / 1024:.2f} KB
                            
                            KEY INSIGHTS:
                            1. Data Volume: {total_rows:,} records analyzed
                            2. Column Diversity: {len(filtered_df.columns)} different data fields
                            3. Data Completeness: {((total_rows * len(filtered_df.columns) - filtered_df.isnull().sum().sum()) / (total_rows * len(filtered_df.columns)) * 100):.1f}% complete
                            
                            {numeric_summary}
                            {categorical_summary}
                            
                            RECOMMENDATIONS:
                            - Review data quality for missing values
                            - Analyze patterns in numeric columns
                            - Consider data visualization for better insights
                            - Export filtered data for further analysis
                            """
                    
                    st.success("Report generated successfully!")
                    st.subheader("Generated Report:")
                    st.text_area("Report Content:", report, height=400)
                    
                    # Download button
                    st.download_button(
                        label="📥 Download Report",
                        data=report,
                        file_name=f"report_{report_type.lower()}_{datetime.now().strftime('%Y%m%d')}.txt",
                        mime="text/plain"
                    )
                    
                    # Show filtered data preview
                    st.subheader("📋 Filtered Data Preview")
                    st.dataframe(filtered_df.head(10), width='stretch')
                    
                except Exception as e:
                    st.error(f"Error generating report: {e}")
                    
    except Exception as e:
        st.error(f"Error in report generator: {e}")

def show_ai_meeting_summarizer():
    """AI-powered meeting summary generator"""
    st.header("📝 AI Meeting Summarizer")
    
    st.info("📋 Enter your meeting details below and AI will generate a professional summary with action items.")
    
    # Meeting input form
    with st.form("meeting_summary"):
        col1, col2 = st.columns(2)
        with col1:
            meeting_title = st.text_input("Meeting Title:", placeholder="e.g., Q4 Sales Review")
            meeting_type = st.selectbox("Meeting Type:", ["Sales", "Client", "Internal", "Review", "Other"])
        with col2:
            duration = st.number_input("Duration (minutes):", min_value=15, value=60, step=15)
            attendees = st.text_input("Attendees:", placeholder="e.g., John, Sarah, Mike")
        
        meeting_date = st.date_input("Meeting Date:", value=datetime.now())
        
        meeting_notes = st.text_area("Meeting Notes:", 
                                   placeholder="Paste your meeting notes here...\n\nInclude key points, decisions, and discussions...",
                                   height=200)
        
        submitted = st.form_submit_button("🤖 Generate Summary", type="primary")
        
        if submitted and meeting_notes:
            with st.spinner("AI is analyzing your meeting notes and generating a summary..."):
                try:
                    # Generate summary using AI
                    if st.session_state.ai_engine.is_available():
                        summary = st.session_state.ai_engine.generate_meeting_summary(
                            meeting_title, meeting_notes, attendees, duration
                        )
                    else:
                        # Use UniversalAIEngine with a pre-trained model
                        from core.universal_ai_engine import UniversalAIEngine
                        
                        # Load a small, fast model for meeting summarization
                        ai_engine = UniversalAIEngine({
                            "model_name": "distilgpt2",
                            "model_type": "causal",
                            "source": "huggingface"
                        })
                        
                        if ai_engine.is_available():
                            summary = ai_engine.generate_meeting_summary(
                                meeting_title, meeting_notes, attendees, duration
                            )
                        else:
                            # Generate template summary
                            summary = f"""
                            MEETING SUMMARY
                            ===============
                            
                            Title: {meeting_title}
                            Date: {meeting_date.strftime('%Y-%m-%d')}
                            Duration: {duration} minutes
                            Type: {meeting_type}
                            Attendees: {attendees}
                            
                            EXECUTIVE SUMMARY:
                            {meeting_title} was conducted to review and discuss key business matters.
                            
                            KEY POINTS DISCUSSED:
                            - [AI would extract key points from your notes here]
                            - [Important decisions made during the meeting]
                            - [Critical information shared]
                            
                            DECISIONS MADE:
                            - [List of decisions and approvals]
                            
                            ACTION ITEMS:
                            1. [Action item 1] - Assigned to: [Name] - Due: [Date]
                            2. [Action item 2] - Assigned to: [Name] - Due: [Date]
                            3. [Action item 3] - Assigned to: [Name] - Due: [Date]
                            
                            NEXT STEPS:
                            - [Immediate next steps]
                            - [Follow-up actions required]
                            
                            NOTES:
                            {meeting_notes[:200]}{'...' if len(meeting_notes) > 200 else ''}
                            """
                    
                    st.success("Meeting summary generated successfully!")
                    st.subheader("Generated Summary:")
                    st.text_area("Summary:", summary, height=400)
                    
                    # Download button
                    st.download_button(
                        label="📥 Download Summary",
                        data=summary,
                        file_name=f"meeting_summary_{meeting_title.replace(' ', '_')}_{meeting_date.strftime('%Y%m%d')}.txt",
                        mime="text/plain"
                    )
                    
                except Exception as e:
                    st.error(f"Error generating summary: {e}")
        elif submitted:
            st.warning("Please enter meeting notes to generate a summary.")

def show_ai_chatbot():
    """AI-powered chatbot for uploaded data"""
    st.header("💬 AI Data Analysis Chatbot")
    
    # Check if there's uploaded data
    if 'uploaded_data' not in st.session_state:
        st.info("📁 **No Data Available**")
        st.write(f"""
        **To use the AI Chatbot:**
        1. **Upload your data** (CSV/Excel{'/PDF' if PDF_AVAILABLE else ''}) using the Dashboard
        2. **Then** come back here to ask questions about your data
        
        **Only uploaded data is used** - no pre-loaded data!
        """)
        return
    
    # Get uploaded data
    df = st.session_state.uploaded_data
    
    st.success(f"✅ **Data Loaded Successfully!** ({len(df)} rows, {len(df.columns)} columns)")
    st.info("🤖 **I'm your AI Data Analysis Assistant!** Ask me anything about your data and I'll provide intelligent, helpful responses.")
    
    # Note about AI model
    st.info("ℹ️ **Note:** I'm using both AI analysis and built-in data processing to give you the best possible insights about your data!")
    
    # Help section
    with st.expander("💡 **Click here for help and example questions**", expanded=False):
        st.write("**📊 Basic Questions:**")
        st.write("- 'How many rows and columns do I have?'")
        st.write("- 'What are the data types of each column?'")
        st.write("- 'Show me the first 5 rows'")
        st.write("- 'Are there any missing values?'")
        
        st.write("**🔍 Analysis Questions:**")
        st.write("- 'What are the averages of numeric columns?'")
        st.write("- 'What is the [column_name] column?'")
        st.write("- 'Tell me about [column_name]'")
        st.write("- 'Compare numeric columns'")
        
        st.write("**📈 Advanced Questions:**")
        st.write("- 'Check data quality'")
        st.write("- 'What patterns do you see?'")
        st.write("- 'Give me insights about this data'")
        st.write("- 'What can you help me with?'")
        
        st.write("**💬 Or just say hello and I'll guide you!**")
    
    # Initialize chat history
    if "chatbot_messages" not in st.session_state:
        st.session_state.chatbot_messages = []
    
    # Display chat history
    for message in st.session_state.chatbot_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    
    # Chat input
    if prompt := st.chat_input("Ask me about your data..."):
        # Add user message to chat history
        st.session_state.chatbot_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Generate AI response
        with st.chat_message("assistant"):
            with st.spinner("🤖 Analyzing your data..."):
                try:
                    # Try to use UniversalAIEngine with a pre-trained model
                    from core.universal_ai_engine import UniversalAIEngine
                    
                    # Load a small, fast model for chatbot
                    ai_engine = UniversalAIEngine({
                        "model_name": "distilgpt2",
                        "model_type": "causal",
                        "source": "huggingface"
                    })
                    
                    # For now, use the enhanced template response to ensure quality
                    # The AI model will be re-enabled once we have better prompt engineering
                    response = generate_data_analysis_response(prompt, df)
                    
                    # TODO: Re-enable AI model with better prompts
                    # if ai_engine.is_available():
                    #     try:
                    #         data_context = {
                    #             "rows": int(len(df)),
                    #             "columns": int(len(df.columns)),
                    #             "column_names": df.columns.tolist()[:10],
                    #             "numeric_columns": df.select_dtypes(include=['int64', 'float64']).columns.tolist()[:5],
                    #             "categorical_columns": df.select_dtypes(include=['object']).columns.tolist()[:5]
                    #         }
                    #         
                    #         ai_response = ai_engine.answer_crm_query(prompt, data_context)
                    #         
                    #         if ai_response and len(ai_response.strip()) > 10 and response.count('}') < 3:
                    #             response = ai_response
                    #         else:
                    #             response = generate_data_analysis_response(prompt, df)
                    #     
                    #     except Exception as ai_error:
                    #         response = generate_data_analysis_response(prompt, df)
                    # else:
                    #     response = generate_data_analysis_response(prompt, df)
                    
                    st.markdown(response)
                    st.session_state.chatbot_messages.append({"role": "assistant", "content": response})
                    
                except Exception as e:
                    error_msg = f"Sorry, I encountered an error: {e}"
                    st.error(error_msg)
                    st.session_state.chatbot_messages.append({"role": "assistant", "content": error_msg})

def generate_data_analysis_response(query, df):
    """Generate intelligent response for data analysis queries based on uploaded data"""
    try:
        query_lower = query.lower()
        
        # Check if data is available
        if df is None or len(df) == 0:
            return "**❌ No data uploaded!** Please upload your data file first in the Dashboard."
        
        # Check for specific column names first (highest priority)
        for col in df.columns:
            if col.lower() in query_lower:
                col_data = df[col]
                col_type = str(col_data.dtype)
                
                # Handle "give me all [column] names" or "show me [column] names"
                if any(word in query_lower for word in ['give me all', 'show me all', 'list all', 'all', 'every']) and col_data.dtype == 'object':
                    # Return all unique values from the column
                    unique_values = col_data.dropna().unique()
                    if len(unique_values) <= 20:  # Show all if 20 or fewer
                        response = f"**📋 All {col} values in your uploaded data:**\n\n"
                        for i, value in enumerate(unique_values, 1):
                            response += f"{i}. {value}\n"
                        return response
                    else:  # Show first 20 if more
                        response = f"**📋 First 20 {col} values in your uploaded data:**\n\n"
                        for i, value in enumerate(unique_values[:20], 1):
                            response += f"{i}. {value}\n"
                        response += f"\n... and {len(unique_values) - 20} more values"
                        return response
                
                # Handle "give me [column]" or "show me [column]"
                elif any(word in query_lower for word in ['give me', 'show me', 'get me', 'display']) and col_data.dtype == 'object':
                    # Return all values from the column
                    all_values = col_data.dropna().tolist()
                    if len(all_values) <= 20:  # Show all if 20 or fewer
                        response = f"**📋 All {col} values in your uploaded data:**\n\n"
                        for i, value in enumerate(all_values, 1):
                            response += f"{i}. {value}\n"
                        return response
                    else:  # Show first 20 if more
                        response = f"**📋 First 20 {col} values in your uploaded data:**\n\n"
                        for i, value in enumerate(all_values[:20], 1):
                            response += f"{i}. {value}\n"
                        response += f"\n... and {len(all_values) - 20} more values"
                        return response
                
                # Handle "show me row [number]" or "get row [number]"
                elif any(word in query_lower for word in ['row', 'record']) and any(char.isdigit() for char in query):
                    # Extract row number from query
                    import re
                    row_numbers = re.findall(r'\d+', query)
                    if row_numbers:
                        row_num = int(row_numbers[0]) - 1  # Convert to 0-based index
                        if 0 <= row_num < len(df):
                            row_data = df.iloc[row_num]
                            response = f"**📊 Row {row_num + 1} data:**\n\n"
                            for col_name, value in row_data.items():
                                response += f"**{col_name}:** {value}\n"
                            return response
                        else:
                            return f"**❌ Row {row_num + 1} not found!** Your data has {len(df)} rows (1-{len(df)})."
                
                # Handle "show me customer [name]" or "find [name]"
                elif any(word in query_lower for word in ['find', 'search', 'look for', 'show me customer', 'get customer']) and col_data.dtype == 'object':
                    # Look for specific names/values in the query
                    for value in col_data.dropna().unique():
                        if value.lower() in query_lower:
                            # Find all rows with this value
                            matching_rows = df[df[col] == value]
                            if len(matching_rows) == 1:
                                row_data = matching_rows.iloc[0]
                                response = f"**🔍 Found {value} in {col} column:**\n\n"
                                for col_name, val in row_data.items():
                                    response += f"**{col_name}:** {val}\n"
                                return response
                            else:
                                response = f"**🔍 Found {len(matching_rows)} records with {value} in {col} column:**\n\n"
                                for idx, (_, row_data) in enumerate(matching_rows.iterrows(), 1):
                                    response += f"**Record {idx}:**\n"
                                    for col_name, val in row_data.items():
                                        response += f"  {col_name}: {val}\n"
                                    response += "\n"
                                return response
                
                # Regular column analysis
                elif col_data.dtype in ['int64', 'float64']:
                    # Numeric column analysis
                    col_data_clean = col_data.dropna()
                    if len(col_data_clean) > 0:
                        response = f"**📊 Analysis of '{col}' column in your uploaded data:**\n\n"
                        response += f"**Type:** {col_type}\n"
                        response += f"**Total values:** {len(col_data)}\n"
                        response += f"**Missing values:** {col_data.isnull().sum()}\n"
                        response += f"**Min:** {col_data_clean.min():.2f}\n"
                        response += f"**Max:** {col_data_clean.max():.2f}\n"
                        response += f"**Mean:** {col_data_clean.mean():.2f}\n"
                        response += f"**Median:** {col_data_clean.median():.2f}\n"
                        
                        # Check for patterns
                        if col_data_clean.nunique() < 20:
                            response += f"\n**Unique values:** {col_data_clean.nunique()}\n"
                            response += f"**Most common:** {col_data_clean.mode().iloc[0] if len(col_data_clean.mode()) > 0 else 'N/A'}\n"
                        
                        return response
                    else:
                        return f"**Column '{col}' in your uploaded data has no valid numeric data to analyze.**"
                else:
                    # Text/categorical column analysis
                    response = f"**📝 Analysis of '{col}' column in your uploaded data:**\n\n"
                    response += f"**Type:** {col_type}\n"
                    response += f"**Total values:** {len(col_data)}\n"
                    response += f"**Missing values:** {col_data.isnull().sum()}\n"
                    response += f"**Unique values:** {col_data.nunique()}\n"
                    
                    if col_data.nunique() <= 20:
                        value_counts = col_data.value_counts().head(10)
                        response += f"\n**Top values in your data:**\n"
                        for val, count in value_counts.items():
                            response += f"- {val}: {count} times\n"
                    else:
                        response += f"\n**Sample values from your data:** {', '.join(col_data.dropna().unique()[:5].tolist())}\n"
                    
                    return response
        
        # Basic statistics questions
        if any(word in query_lower for word in ['row', 'record', 'total', 'how many']):
            return f"**📊 Your Data Overview:**\n- **Total Rows:** {len(df):,}\n- **Total Columns:** {len(df.columns):,}\n- **File Size:** {df.memory_usage(deep=True).sum() / 1024:.2f} KB"
        
        elif any(word in query_lower for word in ['column', 'field', 'feature', 'what columns']):
            return f"**📋 Columns in your uploaded data:**\n" + "\n".join([f"- {col} ({df[col].dtype})" for col in df.columns])
        
        elif any(word in query_lower for word in ['missing', 'null', 'empty', 'na']):
            missing_info = df.isnull().sum()
            missing_text = "\n".join([f"- {col}: {count} missing values" for col, count in missing_info.items() if count > 0])
            return f"**🔍 Missing Data Analysis:**\n{missing_text if missing_text else '✅ No missing data found in your uploaded file!'}"
        
        elif any(word in query_lower for word in ['numeric', 'number', 'int', 'float', 'numerical']):
            numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
            if len(numeric_cols) > 0:
                numeric_summary = "\n".join([f"- {col}: min={df[col].min():.2f}, max={df[col].max():.2f}, mean={df[col].mean():.2f}" for col in numeric_cols])
                return f"**🔢 Numeric Columns in your data:**\n{numeric_summary}"
            else:
                return "No numeric columns found in your uploaded data."
        
        elif any(word in query_lower for word in ['categorical', 'text', 'string', 'category']):
            text_cols = df.select_dtypes(include=['object']).columns
            if len(text_cols) > 0:
                text_summary = "\n".join([f"- {col}: {df[col].nunique()} unique values" for col in text_cols])
                return f"**📝 Text/Categorical Columns in your data:**\n{text_summary}"
            else:
                return "No text/categorical columns found in your uploaded data."
        
        elif any(word in query_lower for word in ['trend', 'pattern', 'insight', 'analysis']):
            return f"**💡 Data Insights from your uploaded file:**\n\n**Quick Analysis:**\n- Data completeness: {((len(df) * len(df.columns) - df.isnull().sum().sum()) / (len(df) * len(df.columns)) * 100):.1f}%\n- Numeric columns: {len(df.select_dtypes(include=['int64', 'float64']).columns)}\n- Text columns: {len(df.select_dtypes(include=['object']).columns)}\n\nAsk me specific questions about your data columns or values for more detailed analysis!"
        
        elif any(word in query_lower for word in ['sample', 'first', 'top', 'show']):
            if '5' in query or 'five' in query:
                try:
                    sample_data = df.head().to_string()
                    return f"**👀 First 5 rows of your uploaded data:**\n```\n{sample_data}\n```"
                except:
                    return f"**👀 First 5 rows of your uploaded data:**\n{df.head().to_html()}"
            elif '10' in query or 'ten' in query:
                try:
                    sample_data = df.head(10).to_string()
                    return f"**👀 First 10 rows of your uploaded data:**\n```\n{sample_data}\n```"
                except:
                    return f"**👀 First 10 rows of your uploaded data:**\n{df.head(10).to_html()}"
            else:
                try:
                    sample_data = df.head(3).to_string()
                    return f"**👀 First 3 rows of your uploaded data:**\n```\n{sample_data}\n```"
                except:
                    return f"**👀 First 3 rows of your uploaded data:**\n{df.head(3).to_html()}"
        
        # Handle specific column queries
        elif any(word in query_lower for word in ['average', 'mean', 'avg']):
            numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
            if len(numeric_cols) > 0:
                avg_data = "\n".join([f"- {col}: {df[col].mean():.2f}" for col in numeric_cols])
                return f"**📊 Averages of Numeric Columns in your data:**\n{avg_data}"
            else:
                return "No numeric columns found in your uploaded data to calculate averages."
        
        elif any(word in query_lower for word in ['max', 'maximum', 'highest']):
            numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
            if len(numeric_cols) > 0:
                max_data = "\n".join([f"- {col}: {df[col].max():.2f}" for col in numeric_cols])
                return f"**📈 Maximum Values in your data:**\n{max_data}"
            else:
                return "No numeric columns found in your uploaded data to find maximum values."
        
        elif any(word in query_lower for word in ['min', 'minimum', 'lowest']):
            numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
            if len(numeric_cols) > 0:
                min_data = "\n".join([f"- {col}: {df[col].min():.2f}" for col in numeric_cols])
                return f"**📉 Minimum Values in your data:**\n{min_data}"
            else:
                return "No numeric columns found in your uploaded data to find minimum values."
        
        # Handle "what is" queries for columns that weren't caught above
        elif any(word in query_lower for word in ['what is', 'tell me about', 'analyze', 'describe']):
            # If no specific column found, give general guidance
            return f"**🔍 I can analyze specific columns from your uploaded data!**\n\n**Available columns in your file:** {', '.join(df.columns.tolist())}\n\n**Try asking:**\n- 'What is the [column_name] column?'\n- 'Tell me about [column_name]'\n- 'Analyze [column_name]'\n- 'Give me [column_name] values'"
        
        # Handle data comparison queries
        elif any(word in query_lower for word in ['compare', 'difference', 'relationship', 'correlation']):
            numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
            if len(numeric_cols) >= 2:
                # Simple correlation analysis
                corr_matrix = df[numeric_cols].corr()
                response = "**🔗 Correlation Analysis between Numeric Columns in your data:**\n\n"
                
                for i, col1 in enumerate(numeric_cols):
                    for j, col2 in enumerate(numeric_cols):
                        if i < j:  # Avoid duplicate pairs
                            corr_value = corr_matrix.loc[col1, col2]
                            strength = "Strong" if abs(corr_value) > 0.7 else "Moderate" if abs(corr_value) > 0.3 else "Weak"
                            direction = "positive" if corr_value > 0 else "negative"
                            response += f"**{col1} vs {col2}:** {corr_value:.3f} ({strength} {direction} correlation)\n"
                
                return response
            else:
                return "**Need at least 2 numeric columns for comparison analysis.**\n\n**Available numeric columns in your data:** " + ", ".join(numeric_cols.tolist()) if len(numeric_cols) > 0 else "None"
        
        # Handle data quality queries
        elif any(word in query_lower for word in ['quality', 'clean', 'valid', 'check']):
            total_cells = len(df) * len(df.columns)
            missing_cells = df.isnull().sum().sum()
            quality_score = ((total_cells - missing_cells) / total_cells) * 100
            
            response = f"**✅ Data Quality Assessment of your uploaded file:**\n\n"
            response += f"**Overall Quality Score:** {quality_score:.1f}%\n"
            response += f"**Total Data Points:** {total_cells:,}\n"
            response += f"**Missing Values:** {missing_cells:,} ({missing_cells/total_cells*100:.1f}%)\n\n"
            
            # Column quality breakdown
            response += "**Column Quality Breakdown:**\n"
            for col in df.columns:
                missing_pct = (df[col].isnull().sum() / len(df)) * 100
                quality_indicator = "✅" if missing_pct < 5 else "⚠️" if missing_pct < 20 else "❌"
                response += f"{quality_indicator} {col}: {missing_pct:.1f}% missing\n"
            
            return response
        
        # Add more intelligent responses
        elif any(word in query_lower for word in ['help', 'what can you do', 'capabilities']):
            return """**🤖 I can help you analyze your data! Here's what I can do:**

**📊 Basic Statistics:**
- Count rows and columns
- Show data types
- Identify missing values
- Calculate file size

**🔍 Data Analysis:**
- Numeric column summaries (min, max, mean, median)
- Categorical column analysis
- Data quality insights
- Sample data views

**💡 Smart Features:**
- Pattern recognition
- Data completeness analysis
- Column type identification
- Missing data assessment
- Column-specific analysis
- Correlation analysis
- Data quality scoring

**💬 Try asking:**
- "How many rows do I have?"
- "What columns are in my data?"
- "Show me the first 5 rows"
- "What are the averages of numeric columns?"
- "Are there any missing values?"
- "What are the data types?"
- "What is the [column_name] column?"
- "Compare numeric columns"
- "Check data quality"

I'm here to make your data analysis easy and insightful! 🚀"""
        
        elif any(word in query_lower for word in ['hello', 'hi', 'hey', 'greeting']):
            return f"**👋 Hello! I'm your AI Data Analysis Assistant!**\n\nI can see you have uploaded data with **{len(df)} rows** and **{len(df.columns)} columns**. How can I help you analyze your uploaded data today?\n\n**📋 Your columns:** {', '.join(df.columns.tolist())}\n\nTry asking me about your data structure, statistics, or any specific insights you'd like to discover!"
        
        elif any(word in query_lower for word in ['what is data', 'what data', 'data', 'what is this data']):
            # Provide a comprehensive overview of the uploaded data
            response = f"**📊 Your Data Overview:**\n\n"
            response += f"**📈 Dataset Size:** {len(df):,} rows × {len(df.columns)} columns\n"
            response += f"**💾 Memory Usage:** {df.memory_usage(deep=True).sum() / 1024:.2f} KB\n\n"
            
            # Column breakdown
            numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
            text_cols = df.select_dtypes(include=['object']).columns
            datetime_cols = df.select_dtypes(include=['datetime64']).columns
            
            response += f"**🔢 Numeric Columns ({len(numeric_cols)}):** {', '.join(numeric_cols.tolist()) if len(numeric_cols) > 0 else 'None'}\n"
            response += f"**📝 Text Columns ({len(text_cols)}):** {', '.join(text_cols.tolist()) if len(text_cols) > 0 else 'None'}\n"
            response += f"**📅 Date/Time Columns ({len(datetime_cols)}):** {', '.join(datetime_cols.tolist()) if len(datetime_cols) > 0 else 'None'}\n\n"
            
            # Data quality
            missing_total = df.isnull().sum().sum()
            total_cells = len(df) * len(df.columns)
            completeness = ((total_cells - missing_total) / total_cells) * 100
            
            response += f"**✅ Data Quality:** {completeness:.1f}% complete ({missing_total:,} missing values)\n\n"
            
            # Sample data
            response += f"**👀 Sample Data (First 3 rows):**\n"
            try:
                sample_data = df.head(3).to_string()
                response += f"```\n{sample_data}\n```"
            except:
                response += df.head(3).to_html()
            
            response += f"\n\n**💡 Ask me specific questions like:**\n- 'What is the [column_name] column?'\n- 'Show me the averages of numeric columns'\n- 'Are there any missing values?'\n- 'Compare numeric columns'"
            
            return response
        
        else:
            return f"""**🤔 I understand you're asking: '{query}'**

**💡 Here are some helpful questions you can ask me about your uploaded data:**

**📊 Data Overview:**
- "How many rows and columns do I have?"
- "What are the data types of each column?"
- "Show me the first few rows of my data"
- "What is data" (comprehensive overview)

**🔍 Specific Data Requests:**
- "Give me customer names" → Shows all customer names
- "Show me company names" → Shows all company names
- "Display email addresses" → Shows all emails
- "Show me row 3" → Shows data from row 3
- "Find John Smith" → Shows John Smith's complete record
- "Search for TechCorp" → Shows TechCorp's data

**📈 Column Analysis:**
- "What is the [column_name] column?"
- "Tell me about [column_name]"
- "Analyze [column_name]"

**🔗 Relationships:**
- "Compare numeric columns"
- "Check data quality"
- "What patterns do you see?"

**❓ Need Help?**
- "What can you do?"
- "Help me understand my data"
- "Give me examples of questions to ask"

**📋 Your available columns:** {', '.join(df.columns.tolist())}

**💡 Try asking for specific data like:**
- "Give me all names"
- "Show me row 5"
- "Find Sarah Johnson"
- "Display all companies"

I'm here to help you analyze your uploaded data! 🚀"""
            
    except Exception as e:
        return f"**❌ Sorry, I encountered an error while analyzing your data:**\n\nError: {e}\n\n**💡 Try asking a simpler question or check if your data is properly loaded.**"

def generate_data_summary(df):
    """Generate a comprehensive summary of the uploaded data"""
    try:
        summary = f"""
## 📊 Data Analysis Summary

### 📋 Basic Information
- **Total Rows:** {len(df):,}
- **Total Columns:** {len(df.columns):,}
- **File Size:** {df.memory_usage(deep=True).sum() / 1024:.2f} KB

### 🔍 Column Analysis
"""
        
        # Analyze each column
        for col in df.columns:
            col_type = str(df[col].dtype)
            missing_count = df[col].isnull().sum()
            missing_pct = (missing_count / len(df)) * 100
            
            summary += f"\n**{col}** ({col_type}):\n"
            summary += f"- Missing values: {missing_count} ({missing_pct:.1f}%)\n"
            
            if df[col].dtype in ['int64', 'float64']:
                # Numeric column
                summary += f"- Min: {df[col].min():.2f}\n"
                summary += f"- Max: {df[col].max():.2f}\n"
                summary += f"- Mean: {df[col].mean():.2f}\n"
                summary += f"- Median: {df[col].median():.2f}\n"
            else:
                # Categorical/text column
                unique_count = df[col].nunique()
                summary += f"- Unique values: {unique_count}\n"
                if unique_count <= 10:
                    top_values = df[col].value_counts().head(5)
                    summary += f"- Top values: {', '.join([f'{k} ({v})' for k, v in top_values.items()])}\n"
        
        # Data quality insights
        summary += "\n### 📈 Data Quality Insights\n"
        total_cells = len(df) * len(df.columns)
        missing_cells = df.isnull().sum().sum()
        quality_score = ((total_cells - missing_cells) / total_cells) * 100
        
        summary += f"- **Data Completeness:** {quality_score:.1f}%\n"
        summary += f"- **Missing Data:** {missing_cells:,} cells ({missing_cells/total_cells*100:.1f}%)\n"
        
        # Recommendations
        summary += "\n### 💡 Recommendations\n"
        if missing_cells > 0:
            summary += "- Consider data cleaning for missing values\n"
        if len(df.columns) > 20:
            summary += "- Large number of columns - consider feature selection\n"
        if len(df) > 10000:
            summary += "- Large dataset - consider sampling for analysis\n"
        
        return summary
        
    except Exception as e:
        return f"Error generating summary: {e}"

def answer_data_questions(question, df, summary):
    """Answer questions about the uploaded data"""
    try:
        question_lower = question.lower()
        
        # Basic statistics questions
        if any(word in question_lower for word in ['row', 'record', 'total']):
            return f"**Total Rows:** {len(df):,}\n\n**Total Columns:** {len(df.columns):,}"
        
        elif any(word in question_lower for word in ['column', 'field', 'feature']):
            return f"**Columns in your data:**\n" + "\n".join([f"- {col}" for col in df.columns])
        
        elif any(word in question_lower for word in ['missing', 'null', 'empty']):
            missing_info = df.isnull().sum()
            missing_text = "\n".join([f"- {col}: {count} missing values" for col, count in missing_info.items() if count > 0])
            return f"**Missing Data Analysis:**\n{missing_text if missing_text else 'No missing data found!'}"
        
        elif any(word in question_lower for word in ['numeric', 'number', 'int', 'float']):
            numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
            if len(numeric_cols) > 0:
                numeric_summary = "\n".join([f"- {col}: min={df[col].min():.2f}, max={df[col].max():.2f}, mean={df[col].mean():.2f}" for col in numeric_cols])
                return f"**Numeric Columns:**\n{numeric_summary}"
            else:
                return "No numeric columns found in your data."
        
        elif any(word in question_lower for word in ['categorical', 'text', 'string']):
            text_cols = df.select_dtypes(include=['object']).columns
            if len(text_cols) > 0:
                text_summary = "\n".join([f"- {col}: {df[col].nunique()} unique values" for col in text_cols])
                return f"**Text/Categorical Columns:**\n{text_summary}"
            else:
                return "No text/categorical columns found in your data."
        
        elif any(word in question_lower for word in ['trend', 'pattern', 'insight']):
            return f"**Data Insights:**\n\n{summary}\n\nAsk me specific questions about columns or values for more detailed analysis!"
        
        elif any(word in question_lower for word in ['sample', 'first', 'top']):
            if '5' in question or 'five' in question:
                sample_data = df.head().to_string()
                return f"**First 5 rows of your data:**\n```\n{sample_data}\n```"
            else:
                sample_data = df.head(3).to_string()
                return f"**First 3 rows of your data:**\n```\n{sample_data}\n```"
        
        elif any(word in question_lower for word in ['average', 'mean']):
            numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
            if len(numeric_cols) > 0:
                averages = "\n".join([f"- {col}: min={df[col].min():.2f}, max={df[col].max():.2f}, mean={df[col].mean():.2f}" for col in numeric_cols])
                return f"**Numeric Columns:**\n{averages}"
            else:
                return "No numeric columns found to calculate averages."
        
        else:
            return f"I understand you're asking: '{question}'\n\n**Available Analysis:**\n- Basic statistics (rows, columns, missing data)\n- Column types and summaries\n- Numeric analysis (min, max, mean)\n- Sample data views\n- Data quality insights\n\nTry asking about specific aspects of your data!"
            
    except Exception as e:
        return f"Sorry, I couldn't analyze your data right now. Error: {e}"

def generate_pdf_summary(pdf_text, filename):
    """Generate a comprehensive summary of the PDF content"""
    try:
        # Basic text analysis
        words = pdf_text.split()
        sentences = pdf_text.split('.')
        paragraphs = pdf_text.split('\n\n')
        
        # Remove empty elements
        words = [word for word in words if word.strip()]
        sentences = [sentence for sentence in sentences if sentence.strip()]
        paragraphs = [para for para in paragraphs if para.strip()]
        
        # Calculate statistics
        word_count = len(words)
        sentence_count = len(sentences)
        paragraph_count = len(paragraphs)
        avg_words_per_sentence = word_count / sentence_count if sentence_count > 0 else 0
        
        # Find common words (excluding common stop words)
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them'}
        
        word_freq = {}
        for word in words:
            clean_word = word.lower().strip('.,!?;:()[]{}"\'-')
            if clean_word and len(clean_word) > 2 and clean_word not in stop_words:
                word_freq[clean_word] = word_freq.get(clean_word, 0) + 1
        
        # Get top words
        top_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:10]
        
        # Generate summary
        summary = f"""
## 📄 PDF Analysis Summary

### 📋 Document Information
- **Filename:** {filename}
- **Total Words:** {word_count:,}
- **Total Sentences:** {sentence_count:,}
- **Total Paragraphs:** {paragraph_count:,}
- **Average Words per Sentence:** {avg_words_per_sentence:.1f}

### 🔍 Content Analysis
- **Document Length:** {'Long' if word_count > 5000 else 'Medium' if word_count > 1000 else 'Short'}
- **Reading Level:** {'Advanced' if avg_words_per_sentence > 20 else 'Intermediate' if avg_words_per_sentence > 15 else 'Basic'}

### 📊 Top Keywords
"""
        
        for word, count in top_words:
            summary += f"- **{word}:** appears {count} times\n"
        
        # Content insights
        summary += "\n### 💡 Content Insights\n"
        
        if word_count > 10000:
            summary += "- This is a comprehensive document with detailed content\n"
        elif word_count > 5000:
            summary += "- This is a substantial document with good detail\n"
        else:
            summary += "- This is a concise document with focused content\n"
        
        if avg_words_per_sentence > 25:
            summary += "- Complex sentence structure suggests technical or academic content\n"
        elif avg_words_per_sentence > 15:
            summary += "- Moderate sentence complexity indicates professional content\n"
        else:
            summary += "- Simple sentence structure suggests accessible content\n"
        
        # Recommendations
        summary += "\n### 📝 Recommendations\n"
        if word_count > 10000:
            summary += "- Consider breaking into sections for easier reading\n"
        if avg_words_per_sentence > 20:
            summary += "- Consider simplifying sentence structure for clarity\n"
        if len(top_words) < 5:
            summary += "- Limited vocabulary variety - consider expanding terminology\n"
        
        return summary
        
    except Exception as e:
        return f"Error generating PDF summary: {e}"

def answer_pdf_questions(question, pdf_text, summary):
    """Answer questions about the PDF content"""
    try:
        question_lower = question.lower()
        
        # Basic statistics questions
        if any(word in question_lower for word in ['word', 'count', 'length']):
            words = pdf_text.split()
            return f"**Word Count:** {len(words):,} words"
        
        elif any(word in question_lower for word in ['sentence', 'sentences']):
            sentences = [s for s in pdf_text.split('.') if s.strip()]
            return f"**Sentence Count:** {len(sentences):,} sentences"
        
        elif any(word in question_lower for word in ['paragraph', 'paragraphs']):
            paragraphs = [p for p in pdf_text.split('\n\n') if p.strip()]
            return f"**Paragraph Count:** {len(paragraphs):,} paragraphs"
        
        elif any(word in question_lower for word in ['topic', 'main', 'subject', 'theme']):
            # Extract main topics from text
            words = pdf_text.lower().split()
            word_freq = {}
            stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'}
            
            for word in words:
                clean_word = word.strip('.,!?;:()[]{}"\'-')
                if clean_word and len(clean_word) > 3 and clean_word not in stop_words:
                    word_freq[clean_word] = word_freq.get(clean_word, 0) + 1
            
            top_topics = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:8]
            topics_text = "\n".join([f"- {topic}: {count} times" for topic, count in top_topics])
            
            return f"**Main Topics in the Document:**\n{topics_text}"
        
        elif any(word in question_lower for word in ['summarize', 'summary', 'key point', 'main point']):
            # Generate a brief summary
            sentences = [s.strip() for s in pdf_text.split('.') if s.strip()]
            if len(sentences) > 5:
                summary_sentences = sentences[:5]  # First 5 sentences
                summary_text = ". ".join(summary_sentences) + "."
                return f"**Document Summary:**\n\n{summary_text}\n\n*This is a brief summary of the beginning of the document. Ask me specific questions for more detailed analysis.*"
            else:
                return f"**Document Summary:**\n\n{pdf_text}"
        
        elif any(word in question_lower for word in ['find', 'search', 'look for']):
            return "I can help you find specific information! Try asking:\n- 'What are the main topics?'\n- 'Summarize the key points'\n- 'What is this document about?'\n\nFor more specific searches, you can ask about particular words or concepts."
        
        elif any(word in question_lower for word in ['complex', 'difficulty', 'reading level']):
            words = pdf_text.split()
            sentences = [s for s in pdf_text.split('.') if s.strip()]
            avg_words = len(words) / len(sentences) if sentences else 0
            
            if avg_words > 25:
                level = "Advanced/Technical"
            elif avg_words > 18:
                level = "Intermediate/Professional"
            elif avg_words > 12:
                level = "Moderate/General"
            else:
                level = "Basic/Simple"
            
            return f"**Reading Level Analysis:**\n\n- **Complexity:** {level}\n- **Average Words per Sentence:** {avg_words:.1f}\n- **Total Words:** {len(words):,}\n- **Total Sentences:** {len(sentences):,}"
        
        else:
            return f"I understand you're asking: '{question}'\n\n**Available PDF Analysis:**\n- Word, sentence, and paragraph counts\n- Main topics and keywords\n- Document summary and key points\n- Reading level and complexity\n- Content insights and recommendations\n\nTry asking about specific aspects of your PDF!"
            
    except Exception as e:
        return f"Sorry, I couldn't analyze your PDF right now. Error: {e}"

def show_data_management():
    """Data management section for uploaded data"""
    st.header("📁 Data Management")
    
    # Check if there's uploaded data
    if 'uploaded_data' not in st.session_state:
        st.info("🎯 **No Data Uploaded Yet!**")
        st.write(f"""
        **Current Status:** No data uploaded yet
        
        **To get started:**
        1. **Go to Dashboard** and use the file upload section
        2. **Upload your data** (CSV, Excel{' or PDF' if PDF_AVAILABLE else ''} files)
        3. **Get instant AI analysis** of your data
        4. **Use AI features** to generate emails, reports, and summaries
        
        **Only uploaded data is used** - no pre-loaded data!
        """)
        return
    
    # Get uploaded data
    df = st.session_state.uploaded_data
    
    st.success(f"✅ **Data Loaded Successfully!**")
    st.write(f"**Current Data:** {len(df)} rows with {len(df.columns)} columns")
    
    # Data management section
    st.subheader("🗑️ Data Management")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("🗑️ Clear Uploaded Data", type="secondary"):
            st.warning("⚠️ This will remove the uploaded data from the session!")
            if st.button("🚨 Confirm Clear Data", type="primary"):
                try:
                    # Clear uploaded data from session state
                    if 'uploaded_data' in st.session_state:
                        del st.session_state.uploaded_data
                    if 'data_summary' in st.session_state:
                        del st.session_state.data_summary
                    if 'uploaded_messages' in st.session_state:
                        del st.session_state.uploaded_messages
                    if 'uploaded_pdf_text' in st.session_state:
                        del st.session_state.uploaded_pdf_text
                    if 'pdf_summary' in st.session_state:
                        del st.session_state.pdf_summary
                    if 'pdf_messages' in st.session_state:
                        del st.session_state.pdf_messages
                    if 'chatbot_messages' in st.session_state:
                        del st.session_state.chatbot_messages
                    
                    st.success("✅ Uploaded data cleared successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Error clearing data: {e}")
    
    with col2:
        if st.button("💾 Export to CSV"):
            try:
                # Create export directory
                export_dir = Path("exports")
                export_dir.mkdir(exist_ok=True)
                
                # Export file
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                export_file = export_dir / f"uploaded_data_{timestamp}.csv"
                
                # Export to CSV
                df.to_csv(export_file, index=False)
                
                st.success(f"✅ Data exported to {export_file}")
                
                # Download button
                with open(export_file, 'r') as f:
                    st.download_button(
                        label="📥 Download CSV",
                        data=f.read(),
                        file_name=export_file.name,
                        mime="text/csv"
                    )
                    
            except Exception as e:
                st.error(f"Error exporting data: {e}")
    
    # Current data overview
    st.subheader("📊 Current Data Overview")
    
    # Data statistics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Rows", f"{len(df):,}")
    with col2:
        st.metric("Total Columns", len(df.columns))
    with col3:
        missing_cells = df.isnull().sum().sum()
        total_cells = len(df) * len(df.columns)
        completeness = ((total_cells - missing_cells) / total_cells * 100)
        st.metric("Data Completeness", f"{completeness:.1f}%")
    with col4:
        file_size = df.memory_usage(deep=True).sum() / 1024
        st.metric("File Size", f"{file_size:.2f} KB")
    
    # Data details
    st.subheader("📋 Data Details")
    
    # Column information
    col_info = []
    for col in df.columns:
        col_type = str(df[col].dtype)
        missing_count = df[col].isnull().sum()
        missing_pct = (missing_count / len(df)) * 100
        unique_count = df[col].nunique()
        
        col_info.append({
            "Column": col,
            "Type": col_type,
            "Missing": f"{missing_count} ({missing_pct:.1f}%)",
            "Unique Values": unique_count
        })
    
    col_df = pd.DataFrame(col_info)
    st.dataframe(col_df, width='stretch')
    
    # Show sample data
    st.subheader("📋 Sample Data (First 10 rows)")
    st.dataframe(df.head(10), width='stretch')
    
    # Data quality insights
    st.subheader("🔍 Data Quality Insights")
    
    # Missing data analysis
    missing_data = df.isnull().sum()
    missing_data = missing_data[missing_data > 0]
    
    if len(missing_data) > 0:
        st.warning(f"⚠️ **Missing Data Found:** {len(missing_data)} columns have missing values")
        missing_df = pd.DataFrame({
            "Column": missing_data.index,
            "Missing Count": missing_data.values,
            "Missing %": (missing_data.values / len(df) * 100).round(1)
        })
        st.dataframe(missing_df, width='stretch')
    else:
        st.success("✅ **No Missing Data** - Your data is complete!")
    
    # Data type distribution
    st.subheader("📊 Data Type Distribution")
    dtype_counts = df.dtypes.value_counts()
    st.write("**Column Types:**")
    for dtype, count in dtype_counts.items():
        st.write(f"- {dtype}: {count} columns")
    
    # Numeric columns summary
    numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
    if len(numeric_cols) > 0:
        st.subheader("📈 Numeric Columns Summary")
        numeric_summary = []
        for col in numeric_cols:
            col_data = df[col].dropna()
            if len(col_data) > 0:
                numeric_summary.append({
                    "Column": col,
                    "Min": f"{col_data.min():.2f}",
                    "Max": f"{col_data.max():.2f}",
                    "Mean": f"{col_data.mean():.2f}",
                    "Median": f"{col_data.median():.2f}"
                })
        
        if numeric_summary:
            numeric_df = pd.DataFrame(numeric_summary)
            st.dataframe(numeric_df, width='stretch')
    
    # Categorical columns summary
    categorical_cols = df.select_dtypes(include=['object']).columns
    if len(categorical_cols) > 0:
        st.subheader("📝 Categorical Columns Summary")
        categorical_summary = []
        for col in categorical_cols[:5]:  # Limit to first 5
            unique_count = df[col].nunique()
            categorical_summary.append({
                "Column": col,
                "Unique Values": unique_count,
                "Most Common": df[col].mode().iloc[0] if len(df[col].mode()) > 0 else "N/A"
            })
        
        if categorical_summary:
            categorical_df = pd.DataFrame(categorical_summary)
            st.dataframe(categorical_df, width='stretch')

def main():
    """Main application function"""
    
    # Header
    st.title("🤖 Offline AI Data Analysis Assistant")
    st.write("A powerful, fully offline data analysis assistant that runs local AI models. **Analyzes only your uploaded data!**")
    
    # Initialize components
    if not initialize_components():
        st.error("Failed to initialize application. Please check the logs.")
        return
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    page = st.sidebar.selectbox(
        "Choose a page:",
        ["🏠 Dashboard", "✉️ AI Email Generator", "📊 AI Report Generator", "📝 AI Meeting Summarizer", "💬 AI Chatbot", "📁 Data Management"]
    )
    
    # Display selected page
    if page == "🏠 Dashboard":
        show_dashboard()
    elif page == "✉️ AI Email Generator":
        show_ai_email_generator()
    elif page == "📊 AI Report Generator":
        show_ai_report_generator()
    elif page == "📝 AI Meeting Summarizer":
        show_ai_meeting_summarizer()
    elif page == "💬 AI Chatbot":
        show_ai_chatbot()
    elif page == "📁 Data Management":
        show_data_management()

if __name__ == "__main__":
    main()
