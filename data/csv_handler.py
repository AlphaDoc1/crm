"""
CSV Handler for importing and exporting CRM data
"""
import pandas as pd
import csv
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from datetime import datetime

from data.data_models import Customer, Sale, Meeting, ActionItem, EmailTemplate, CRMData, CustomerStatus, SaleStatus, MeetingType
from utils.config import CRM_CONFIG
from utils.helpers import setup_logging, validate_email, validate_phone, parse_date

# Setup logging
logger = logging.getLogger(__name__)

class CSVHandler:
    """Handle CSV import/export operations for CRM data"""
    
    def __init__(self):
        self.supported_formats = ['.csv', '.xlsx', '.xls']
        self.encoding_options = ['utf-8', 'latin-1', 'cp1252']
    
    def detect_encoding(self, file_path: Union[str, Path]) -> str:
        """Detect file encoding"""
        file_path = Path(file_path)
        
        for encoding in self.encoding_options:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    f.read()
                return encoding
            except UnicodeDecodeError:
                continue
        
        logger.warning(f"Could not detect encoding for {file_path}, using utf-8")
        return 'utf-8'
    
    def read_csv_file(self, file_path: Union[str, Path], encoding: str = None) -> pd.DataFrame:
        """Read CSV file with error handling"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if file_path.suffix.lower() not in self.supported_formats:
            raise ValueError(f"Unsupported file format: {file_path.suffix}")
        
        # Detect encoding if not provided
        if encoding is None:
            encoding = self.detect_encoding(file_path)
        
        try:
            if file_path.suffix.lower() == '.csv':
                df = pd.read_csv(file_path, encoding=encoding)
            else:
                df = pd.read_excel(file_path)
            
            logger.info(f"Successfully read {file_path} with {len(df)} rows")
            return df
            
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            raise
    
    def import_customers_from_csv(self, file_path: Union[str, Path]) -> List[Customer]:
        """Import customers from CSV file"""
        try:
            df = self.read_csv_file(file_path)
            
            # Standardize column names
            df.columns = df.columns.str.lower().str.replace(' ', '_').str.replace('-', '_')
            
            customers = []
            required_fields = ['name', 'email']
            
            for index, row in df.iterrows():
                try:
                    # Check required fields
                    if not all(row.get(field) for field in required_fields):
                        logger.warning(f"Row {index + 1}: Missing required fields, skipping")
                        continue
                    
                    # Create customer object
                    customer = Customer(
                        name=str(row.get('name', '')).strip(),
                        email=str(row.get('email', '')).strip(),
                        phone=str(row.get('phone', '')).strip(),
                        company=str(row.get('company', '')).strip(),
                        industry=str(row.get('industry', '')).strip(),
                        status=self._parse_customer_status(row.get('status', 'prospect')),
                        created_date=self._parse_date(row.get('created_date')),
                        last_contact=self._parse_date(row.get('last_contact')),
                        total_revenue=self._parse_float(row.get('total_revenue', 0)),
                        last_purchase_date=self._parse_date(row.get('last_purchase_date')),
                        notes=str(row.get('notes', '')).strip(),
                        tags=self._parse_list(row.get('tags', '')),
                        source=str(row.get('source', '')).strip(),
                        assigned_to=str(row.get('assigned_to', '')).strip()
                    )
                    
                    # Validate customer data
                    if self._validate_customer(customer):
                        customers.append(customer)
                    else:
                        logger.warning(f"Row {index + 1}: Invalid customer data, skipping")
                        
                except Exception as e:
                    logger.error(f"Row {index + 1}: Error processing customer: {e}")
                    continue
            
            logger.info(f"Successfully imported {len(customers)} customers from {file_path}")
            return customers
            
        except Exception as e:
            logger.error(f"Error importing customers from {file_path}: {e}")
            raise
    
    def import_sales_from_csv(self, file_path: Union[str, Path]) -> List[Sale]:
        """Import sales from CSV file"""
        try:
            df = self.read_csv_file(file_path)
            
            # Standardize column names
            df.columns = df.columns.str.lower().str.replace(' ', '_').str.replace('-', '_')
            
            sales = []
            required_fields = ['customer_id', 'product', 'amount']
            
            for index, row in df.iterrows():
                try:
                    # Check required fields
                    if not all(row.get(field) for field in required_fields):
                        logger.warning(f"Row {index + 1}: Missing required fields, skipping")
                        continue
                    
                    # Create sale object
                    sale = Sale(
                        customer_id=str(row.get('customer_id', '')).strip(),
                        product=str(row.get('product', '')).strip(),
                        amount=self._parse_float(row.get('amount', 0)),
                        sale_date=self._parse_date(row.get('sale_date')),
                        salesperson=str(row.get('salesperson', '')).strip(),
                        status=self._parse_sale_status(row.get('status', 'pending')),
                        notes=str(row.get('notes', '')).strip(),
                        commission=self._parse_float(row.get('commission', 0)),
                        payment_terms=str(row.get('payment_terms', '')).strip()
                    )
                    
                    # Validate sale data
                    if self._validate_sale(sale):
                        sales.append(sale)
                    else:
                        logger.warning(f"Row {index + 1}: Invalid sale data, skipping")
                        
                except Exception as e:
                    logger.error(f"Row {index + 1}: Error processing sale: {e}")
                    continue
            
            logger.info(f"Successfully imported {len(sales)} sales from {file_path}")
            return sales
            
        except Exception as e:
            logger.error(f"Error importing sales from {file_path}: {e}")
            raise
    
    def import_meetings_from_csv(self, file_path: Union[str, Path]) -> List[Meeting]:
        """Import meetings from CSV file"""
        try:
            df = self.read_csv_file(file_path)
            
            # Standardize column names
            df.columns = df.columns.str.lower().str.replace(' ', '_').str.replace('-', '_')
            
            meetings = []
            required_fields = ['title', 'date']
            
            for index, row in df.iterrows():
                try:
                    # Check required fields
                    if not all(row.get(field) for field in required_fields):
                        logger.warning(f"Row {index + 1}: Missing required fields, skipping")
                        continue
                    
                    # Create meeting object
                    meeting = Meeting(
                        title=str(row.get('title', '')).strip(),
                        meeting_type=self._parse_meeting_type(row.get('meeting_type', 'general')),
                        date=self._parse_date(row.get('date')),
                        duration=self._parse_int(row.get('duration', 60)),
                        attendees=self._parse_list(row.get('attendees', '')),
                        customer_id=str(row.get('customer_id', '')).strip() if row.get('customer_id') else None,
                        notes=str(row.get('notes', '')).strip(),
                        action_items=self._parse_action_items(row.get('action_items', '')),
                        follow_up_date=self._parse_date(row.get('follow_up_date'))
                    )
                    
                    # Validate meeting data
                    if self._validate_meeting(meeting):
                        meetings.append(meeting)
                    else:
                        logger.warning(f"Row {index + 1}: Invalid meeting data, skipping")
                        
                except Exception as e:
                    logger.error(f"Row {index + 1}: Error processing meeting: {e}")
                    continue
            
            logger.info(f"Successfully imported {len(meetings)} meetings from {file_path}")
            return meetings
            
        except Exception as e:
            logger.error(f"Error importing meetings from {file_path}: {e}")
            raise
    
    def export_customers_to_csv(self, customers: List[Customer], file_path: Union[str, Path]) -> bool:
        """Export customers to CSV file"""
        try:
            file_path = Path(file_path)
            
            # Convert customers to list of dictionaries
            data = [customer.to_dict() for customer in customers]
            
            # Create DataFrame
            df = pd.DataFrame(data)
            
            # Export to CSV
            df.to_csv(file_path, index=False, encoding='utf-8')
            
            logger.info(f"Successfully exported {len(customers)} customers to {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting customers to {file_path}: {e}")
            return False
    
    def export_sales_to_csv(self, sales: List[Sale], file_path: Union[str, Path]) -> bool:
        """Export sales to CSV file"""
        try:
            file_path = Path(file_path)
            
            # Convert sales to list of dictionaries
            data = [sale.to_dict() for sale in sales]
            
            # Create DataFrame
            df = pd.DataFrame(data)
            
            # Export to CSV
            df.to_csv(file_path, index=False, encoding='utf-8')
            
            logger.info(f"Successfully exported {len(sales)} sales to {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting sales to {file_path}: {e}")
            return False
    
    def export_meetings_to_csv(self, meetings: List[Meeting], file_path: Union[str, Path]) -> bool:
        """Export meetings to CSV file"""
        try:
            file_path = Path(file_path)
            
            # Convert meetings to list of dictionaries
            data = [meeting.to_dict() for meeting in meetings]
            
            # Create DataFrame
            df = pd.DataFrame(data)
            
            # Export to CSV
            df.to_csv(file_path, index=False, encoding='utf-8')
            
            logger.info(f"Successfully exported {len(meetings)} meetings to {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"Error exporting meetings to {file_path}: {e}")
            return False
    
    def export_crm_data_to_csv(self, crm_data: CRMData, output_dir: Union[str, Path]) -> bool:
        """Export all CRM data to separate CSV files"""
        try:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            
            success = True
            
            # Export customers
            if crm_data.customers:
                success &= self.export_customers_to_csv(
                    crm_data.customers, 
                    output_dir / "customers.csv"
                )
            
            # Export sales
            if crm_data.sales:
                success &= self.export_sales_to_csv(
                    crm_data.sales, 
                    output_dir / "sales.csv"
                )
            
            # Export meetings
            if crm_data.meetings:
                success &= self.export_meetings_to_csv(
                    crm_data.meetings, 
                    output_dir / "meetings.csv"
                )
            
            # Export action items
            if crm_data.action_items:
                action_items_data = [action.to_dict() for action in crm_data.action_items]
                df = pd.DataFrame(action_items_data)
                df.to_csv(output_dir / "action_items.csv", index=False, encoding='utf-8')
            
            # Export email templates
            if crm_data.email_templates:
                templates_data = [template.to_dict() for template in crm_data.email_templates]
                df = pd.DataFrame(templates_data)
                df.to_csv(output_dir / "email_templates.csv", index=False, encoding='utf-8')
            
            if success:
                logger.info(f"Successfully exported all CRM data to {output_dir}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error exporting CRM data to {output_dir}: {e}")
            return False
    
    def _parse_customer_status(self, status: str) -> CustomerStatus:
        """Parse customer status string to enum"""
        if not status:
            return CustomerStatus.PROSPECT
        
        status_lower = str(status).lower().strip()
        try:
            return CustomerStatus(status_lower)
        except ValueError:
            logger.warning(f"Invalid customer status: {status}, using 'prospect'")
            return CustomerStatus.PROSPECT
    
    def _parse_sale_status(self, status: str) -> SaleStatus:
        """Parse sale status string to enum"""
        if not status:
            return SaleStatus.PENDING
        
        status_lower = str(status).lower().strip()
        try:
            return SaleStatus(status_lower)
        except ValueError:
            logger.warning(f"Invalid sale status: {status}, using 'pending'")
            return SaleStatus.PENDING
    
    def _parse_meeting_type(self, meeting_type: str) -> MeetingType:
        """Parse meeting type string to enum"""
        if not meeting_type:
            return MeetingType.GENERAL
        
        type_lower = str(meeting_type).lower().strip()
        try:
            return MeetingType(type_lower)
        except ValueError:
            logger.warning(f"Invalid meeting type: {meeting_type}, using 'general'")
            return MeetingType.GENERAL
    
    def _parse_date(self, date_value: Any) -> Optional[datetime]:
        """Parse date value to datetime object"""
        if not date_value or pd.isna(date_value):
            return None
        
        if isinstance(date_value, datetime):
            return date_value
        
        if isinstance(date_value, str):
            return parse_date(date_value)
        
        try:
            return pd.to_datetime(date_value)
        except:
            logger.warning(f"Could not parse date: {date_value}")
            return None
    
    def _parse_float(self, value: Any) -> float:
        """Parse value to float"""
        if not value or pd.isna(value):
            return 0.0
        
        try:
            return float(value)
        except (ValueError, TypeError):
            logger.warning(f"Could not parse float: {value}, using 0.0")
            return 0.0
    
    def _parse_int(self, value: Any) -> int:
        """Parse value to integer"""
        if not value or pd.isna(value):
            return 0
        
        try:
            return int(float(value))
        except (ValueError, TypeError):
            logger.warning(f"Could not parse int: {value}, using 0")
            return 0
    
    def _parse_list(self, value: Any) -> List[str]:
        """Parse value to list of strings"""
        if not value or pd.isna(value):
            return []
        
        if isinstance(value, list):
            return [str(item).strip() for item in value]
        
        if isinstance(value, str):
            # Try to split by common delimiters
            for delimiter in [',', ';', '|']:
                if delimiter in value:
                    return [item.strip() for item in value.split(delimiter) if item.strip()]
            return [value.strip()]
        
        return [str(value).strip()]
    
    def _parse_action_items(self, value: Any) -> List[Dict[str, Any]]:
        """Parse action items value"""
        if not value or pd.isna(value):
            return []
        
        if isinstance(value, list):
            return value
        
        if isinstance(value, str):
            try:
                import json
                return json.loads(value)
            except:
                logger.warning(f"Could not parse action items JSON: {value}")
                return []
        
        return []
    
    def _validate_customer(self, customer: Customer) -> bool:
        """Validate customer data"""
        if not customer.name or not customer.email:
            return False
        
        if customer.email and not validate_email(customer.email):
            logger.warning(f"Invalid email for customer {customer.name}: {customer.email}")
            return False
        
        if customer.phone and not validate_phone(customer.phone):
            logger.warning(f"Invalid phone for customer {customer.name}: {customer.phone}")
            return False
        
        return True
    
    def _validate_sale(self, sale: Sale) -> bool:
        """Validate sale data"""
        if not sale.customer_id or not sale.product:
            return False
        
        if sale.amount < 0:
            logger.warning(f"Invalid amount for sale {sale.sale_id}: {sale.amount}")
            return False
        
        return True
    
    def _validate_meeting(self, meeting: Meeting) -> bool:
        """Validate meeting data"""
        if not meeting.title:
            return False
        
        if meeting.duration <= 0:
            logger.warning(f"Invalid duration for meeting {meeting.meeting_id}: {meeting.duration}")
            return False
        
        return True
