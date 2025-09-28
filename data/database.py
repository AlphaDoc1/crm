"""
Database operations for the Offline AI CRM Assistant
"""
import sqlite3
import logging
import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Union
from datetime import datetime
import pandas as pd

from data.data_models import (
    Customer, Sale, Meeting, ActionItem, EmailTemplate, CRMData,
    CustomerStatus, SaleStatus, MeetingType
)
from utils.config import DATABASE_CONFIG
from utils.helpers import setup_logging, save_json, load_json

# Setup logging
logger = logging.getLogger(__name__)

class CRMDatabase:
    """SQLite database manager for CRM data"""
    
    def __init__(self, db_path: Union[str, Path]):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_database()
    
    def init_database(self):
        """Initialize database with required tables"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create customers table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS customers (
                        customer_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        email TEXT UNIQUE NOT NULL,
                        phone TEXT,
                        company TEXT,
                        industry TEXT,
                        status TEXT NOT NULL,
                        created_date TEXT NOT NULL,
                        last_contact TEXT,
                        total_revenue REAL DEFAULT 0.0,
                        last_purchase_date TEXT,
                        notes TEXT,
                        tags TEXT,
                        source TEXT,
                        assigned_to TEXT
                    )
                ''')
                
                # Create sales table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS sales (
                        sale_id TEXT PRIMARY KEY,
                        customer_id TEXT NOT NULL,
                        product TEXT NOT NULL,
                        amount REAL NOT NULL,
                        sale_date TEXT NOT NULL,
                        salesperson TEXT,
                        status TEXT NOT NULL,
                        notes TEXT,
                        commission REAL DEFAULT 0.0,
                        payment_terms TEXT,
                        FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
                    )
                ''')
                
                # Create meetings table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS meetings (
                        meeting_id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        meeting_type TEXT NOT NULL,
                        date TEXT NOT NULL,
                        duration INTEGER DEFAULT 60,
                        attendees TEXT,
                        customer_id TEXT,
                        notes TEXT,
                        action_items TEXT,
                        follow_up_date TEXT,
                        FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
                    )
                ''')
                
                # Create action_items table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS action_items (
                        action_id TEXT PRIMARY KEY,
                        description TEXT NOT NULL,
                        assigned_to TEXT NOT NULL,
                        due_date TEXT,
                        priority TEXT DEFAULT 'medium',
                        status TEXT DEFAULT 'pending',
                        notes TEXT,
                        meeting_id TEXT,
                        FOREIGN KEY (meeting_id) REFERENCES meetings (meeting_id)
                    )
                ''')
                
                # Create email_templates table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS email_templates (
                        template_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        subject TEXT NOT NULL,
                        body TEXT NOT NULL,
                        template_type TEXT NOT NULL,
                        variables TEXT,
                        created_date TEXT NOT NULL,
                        is_active INTEGER DEFAULT 1
                    )
                ''')
                
                # Create indexes for better performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_email ON customers (email)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_customers_status ON customers (status)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_sales_customer_id ON sales (customer_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_sales_date ON sales (sale_date)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_meetings_customer_id ON meetings (customer_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_meetings_date ON meetings (date)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_action_items_assignee ON action_items (assigned_to)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_action_items_status ON action_items (status)')
                
                conn.commit()
                logger.info(f"Database initialized successfully: {self.db_path}")
                
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
    
    def add_customer(self, customer: Customer) -> bool:
        """Add a new customer to the database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO customers (
                        customer_id, name, email, phone, company, industry, status,
                        created_date, last_contact, total_revenue, last_purchase_date,
                        notes, tags, source, assigned_to
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    customer.customer_id, customer.name, customer.email, customer.phone,
                    customer.company, customer.industry, customer.status.value,
                    customer.created_date.isoformat(),
                    customer.last_contact.isoformat() if customer.last_contact else None,
                    customer.total_revenue,
                    customer.last_purchase_date.isoformat() if customer.last_purchase_date else None,
                    customer.notes, json.dumps(customer.tags), customer.source, customer.assigned_to
                ))
                
                conn.commit()
                logger.info(f"Customer added successfully: {customer.name}")
                return True
                
        except sqlite3.IntegrityError as e:
            logger.error(f"Integrity error adding customer {customer.name}: {e}")
            return False
        except Exception as e:
            logger.error(f"Error adding customer {customer.name}: {e}")
            return False
    
    def update_customer(self, customer: Customer) -> bool:
        """Update an existing customer in the database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    UPDATE customers SET
                        name = ?, email = ?, phone = ?, company = ?, industry = ?,
                        status = ?, last_contact = ?, total_revenue = ?,
                        last_purchase_date = ?, notes = ?, tags = ?, source = ?, assigned_to = ?
                    WHERE customer_id = ?
                ''', (
                    customer.name, customer.email, customer.phone, customer.company,
                    customer.industry, customer.status.value,
                    customer.last_contact.isoformat() if customer.last_contact else None,
                    customer.total_revenue,
                    customer.last_purchase_date.isoformat() if customer.last_purchase_date else None,
                    customer.notes, json.dumps(customer.tags), customer.source,
                    customer.assigned_to, customer.customer_id
                ))
                
                if cursor.rowcount > 0:
                    conn.commit()
                    logger.info(f"Customer updated successfully: {customer.name}")
                    return True
                else:
                    logger.warning(f"Customer not found for update: {customer.customer_id}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error updating customer {customer.name}: {e}")
            return False
    
    def get_customer(self, customer_id: str) -> Optional[Customer]:
        """Get customer by ID"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('SELECT * FROM customers WHERE customer_id = ?', (customer_id,))
                row = cursor.fetchone()
                
                if row:
                    return self._row_to_customer(row)
                return None
                
        except Exception as e:
            logger.error(f"Error getting customer {customer_id}: {e}")
            return None
    
    def get_customers(self, status: Optional[CustomerStatus] = None, 
                     limit: Optional[int] = None) -> List[Customer]:
        """Get customers with optional filtering"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                query = 'SELECT * FROM customers'
                params = []
                
                if status:
                    query += ' WHERE status = ?'
                    params.append(status.value)
                
                query += ' ORDER BY created_date DESC'
                
                if limit:
                    query += ' LIMIT ?'
                    params.append(limit)
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                return [self._row_to_customer(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error getting customers: {e}")
            return []
    
    def add_sale(self, sale: Sale) -> bool:
        """Add a new sale to the database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO sales (
                        sale_id, customer_id, product, amount, sale_date,
                        salesperson, status, notes, commission, payment_terms
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    sale.sale_id, sale.customer_id, sale.product, sale.amount,
                    sale.sale_date.isoformat(), sale.salesperson, sale.status.value,
                    sale.notes, sale.commission, sale.payment_terms
                ))
                
                # Update customer's total revenue
                cursor.execute('''
                    UPDATE customers 
                    SET total_revenue = total_revenue + ?, last_purchase_date = ?
                    WHERE customer_id = ?
                ''', (sale.amount, sale.sale_date.isoformat(), sale.customer_id))
                
                conn.commit()
                logger.info(f"Sale added successfully: {sale.sale_id}")
                return True
                
        except Exception as e:
            logger.error(f"Error adding sale {sale.sale_id}: {e}")
            return False
    
    def get_sales(self, customer_id: Optional[str] = None, 
                  start_date: Optional[datetime] = None,
                  end_date: Optional[datetime] = None) -> List[Sale]:
        """Get sales with optional filtering"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                query = 'SELECT * FROM sales'
                params = []
                conditions = []
                
                if customer_id:
                    conditions.append('customer_id = ?')
                    params.append(customer_id)
                
                if start_date:
                    conditions.append('sale_date >= ?')
                    params.append(start_date.isoformat())
                
                if end_date:
                    conditions.append('sale_date <= ?')
                    params.append(end_date.isoformat())
                
                if conditions:
                    query += ' WHERE ' + ' AND '.join(conditions)
                
                query += ' ORDER BY sale_date DESC'
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                return [self._row_to_sale(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error getting sales: {e}")
            return []
    
    def add_meeting(self, meeting: Meeting) -> bool:
        """Add a new meeting to the database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO meetings (
                        meeting_id, title, meeting_type, date, duration,
                        attendees, customer_id, notes, action_items, follow_up_date
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    meeting.meeting_id, meeting.title, meeting.meeting_type.value,
                    meeting.date.isoformat(), meeting.duration,
                    json.dumps(meeting.attendees), meeting.customer_id,
                    meeting.notes, json.dumps(meeting.action_items),
                    meeting.follow_up_date.isoformat() if meeting.follow_up_date else None
                ))
                
                conn.commit()
                logger.info(f"Meeting added successfully: {meeting.title}")
                return True
                
        except Exception as e:
            logger.error(f"Error adding meeting {meeting.meeting_id}: {e}")
            return False
    
    def get_meetings(self, customer_id: Optional[str] = None,
                    start_date: Optional[datetime] = None,
                    end_date: Optional[datetime] = None) -> List[Meeting]:
        """Get meetings with optional filtering"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                query = 'SELECT * FROM meetings'
                params = []
                conditions = []
                
                if customer_id:
                    conditions.append('customer_id = ?')
                    params.append(customer_id)
                
                if start_date:
                    conditions.append('date >= ?')
                    params.append(start_date.isoformat())
                
                if end_date:
                    conditions.append('date <= ?')
                    params.append(end_date.isoformat())
                
                if conditions:
                    query += ' WHERE ' + ' AND '.join(conditions)
                
                query += ' ORDER BY date DESC'
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                return [self._row_to_meeting(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error getting meetings: {e}")
            return []
    
    def add_action_item(self, action_item: ActionItem) -> bool:
        """Add a new action item to the database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO action_items (
                        action_id, description, assigned_to, due_date,
                        priority, status, notes, meeting_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    action_item.action_id, action_item.description,
                    action_item.assigned_to,
                    action_item.due_date.isoformat() if action_item.due_date else None,
                    action_item.priority, action_item.status,
                    action_item.notes, action_item.meeting_id
                ))
                
                conn.commit()
                logger.info(f"Action item added successfully: {action_item.description}")
                return True
                
        except Exception as e:
            logger.error(f"Error adding action item {action_item.action_id}: {e}")
            return False
    
    def get_action_items(self, assignee: Optional[str] = None,
                        status: Optional[str] = None) -> List[ActionItem]:
        """Get action items with optional filtering"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                query = 'SELECT * FROM action_items'
                params = []
                conditions = []
                
                if assignee:
                    conditions.append('assigned_to = ?')
                    params.append(assignee)
                
                if status:
                    conditions.append('status = ?')
                    params.append(status)
                
                if conditions:
                    query += ' WHERE ' + ' AND '.join(conditions)
                
                query += ' ORDER BY due_date ASC, priority DESC'
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                return [self._row_to_action_item(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error getting action items: {e}")
            return []
    
    def add_email_template(self, template: EmailTemplate) -> bool:
        """Add a new email template to the database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO email_templates (
                        template_id, name, subject, body, template_type,
                        variables, created_date, is_active
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    template.template_id, template.name, template.subject,
                    template.body, template.template_type,
                    json.dumps(template.variables),
                    template.created_date.isoformat(),
                    1 if template.is_active else 0
                ))
                
                conn.commit()
                logger.info(f"Email template added successfully: {template.name}")
                return True
                
        except Exception as e:
            logger.error(f"Error adding email template {template.template_id}: {e}")
            return False
    
    def get_email_templates(self, template_type: Optional[str] = None) -> List[EmailTemplate]:
        """Get email templates with optional filtering"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                query = 'SELECT * FROM email_templates WHERE is_active = 1'
                params = []
                
                if template_type:
                    query += ' AND template_type = ?'
                    params.append(template_type)
                
                query += ' ORDER BY created_date DESC'
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                return [self._row_to_email_template(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error getting email templates: {e}")
            return []
    
    def get_crm_data(self) -> CRMData:
        """Get all CRM data from database"""
        try:
            customers = self.get_customers()
            sales = self.get_sales()
            meetings = self.get_meetings()
            action_items = self.get_action_items()
            email_templates = self.get_email_templates()
            
            return CRMData(
                customers=customers,
                sales=sales,
                meetings=meetings,
                action_items=action_items,
                email_templates=email_templates
            )
            
        except Exception as e:
            logger.error(f"Error getting CRM data: {e}")
            return CRMData()
    
    def export_to_json(self, file_path: Union[str, Path]) -> bool:
        """Export all CRM data to JSON file"""
        try:
            crm_data = self.get_crm_data()
            return save_json(crm_data.to_dict(), file_path)
        except Exception as e:
            logger.error(f"Error exporting to JSON: {e}")
            return False
    
    def import_from_json(self, file_path: Union[str, Path]) -> bool:
        """Import CRM data from JSON file"""
        try:
            data = load_json(file_path)
            if not data:
                return False
            
            crm_data = CRMData.from_dict(data)
            
            # Clear existing data and import new data
            self.clear_database()
            
            success = True
            
            # Import customers
            for customer in crm_data.customers:
                success &= self.add_customer(customer)
            
            # Import sales
            for sale in crm_data.sales:
                success &= self.add_sale(sale)
            
            # Import meetings
            for meeting in crm_data.meetings:
                success &= self.add_meeting(meeting)
            
            # Import action items
            for action_item in crm_data.action_items:
                success &= self.add_action_item(action_item)
            
            # Import email templates
            for template in crm_data.email_templates:
                success &= self.add_email_template(template)
            
            if success:
                logger.info(f"Successfully imported CRM data from {file_path}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error importing from JSON: {e}")
            return False
    
    def clear_database(self):
        """Clear all data from database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('DELETE FROM action_items')
                cursor.execute('DELETE FROM meetings')
                cursor.execute('DELETE FROM sales')
                cursor.execute('DELETE FROM customers')
                cursor.execute('DELETE FROM email_templates')
                
                conn.commit()
                logger.info("Database cleared successfully")
                
        except Exception as e:
            logger.error(f"Error clearing database: {e}")
    
    def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                stats = {}
                
                # Count records in each table
                tables = ['customers', 'sales', 'meetings', 'action_items', 'email_templates']
                for table in tables:
                    cursor.execute(f'SELECT COUNT(*) FROM {table}')
                    count = cursor.fetchone()[0]
                    stats[f'{table}_count'] = count
                
                # Get revenue statistics
                cursor.execute('SELECT SUM(amount) FROM sales WHERE status = "completed"')
                total_revenue = cursor.fetchone()[0] or 0
                stats['total_revenue'] = total_revenue
                
                # Get customer status distribution
                cursor.execute('SELECT status, COUNT(*) FROM customers GROUP BY status')
                status_distribution = dict(cursor.fetchall())
                stats['customer_status_distribution'] = status_distribution
                
                # Get industry distribution
                cursor.execute('SELECT industry, COUNT(*) FROM customers GROUP BY industry')
                industry_distribution = dict(cursor.fetchall())
                stats['industry_distribution'] = industry_distribution
                
                return stats
                
        except Exception as e:
            logger.error(f"Error getting database stats: {e}")
            return {}
    
    # Helper methods for converting database rows to objects
    def _row_to_customer(self, row) -> Customer:
        """Convert database row to Customer object"""
        return Customer(
            customer_id=row[0], name=row[1], email=row[2], phone=row[3],
            company=row[4], industry=row[5], status=CustomerStatus(row[6]),
            created_date=datetime.fromisoformat(row[7]) if row[7] else datetime.now(),
            last_contact=datetime.fromisoformat(row[8]) if row[8] else None,
            total_revenue=row[9] or 0.0,
            last_purchase_date=datetime.fromisoformat(row[10]) if row[10] else None,
            notes=row[11] or '', tags=json.loads(row[12]) if row[12] else [],
            source=row[13] or '', assigned_to=row[14] or ''
        )
    
    def _row_to_sale(self, row) -> Sale:
        """Convert database row to Sale object"""
        return Sale(
            sale_id=row[0], customer_id=row[1], product=row[2], amount=row[3],
            sale_date=datetime.fromisoformat(row[4]) if row[4] else datetime.now(),
            salesperson=row[5] or '', status=SaleStatus(row[6]), notes=row[7] or '',
            commission=row[8] or 0.0, payment_terms=row[9] or ''
        )
    
    def _row_to_meeting(self, row) -> Meeting:
        """Convert database row to Meeting object"""
        return Meeting(
            meeting_id=row[0], title=row[1], meeting_type=MeetingType(row[2]),
            date=datetime.fromisoformat(row[3]) if row[3] else datetime.now(),
            duration=row[4] or 60, attendees=json.loads(row[5]) if row[5] else [],
            customer_id=row[6], notes=row[7] or '',
            action_items=json.loads(row[8]) if row[8] else [],
            follow_up_date=datetime.fromisoformat(row[9]) if row[9] else None
        )
    
    def _row_to_action_item(self, row) -> ActionItem:
        """Convert database row to ActionItem object"""
        return ActionItem(
            action_id=row[0], description=row[1], assigned_to=row[2],
            due_date=datetime.fromisoformat(row[3]) if row[3] else None,
            priority=row[4] or 'medium', status=row[5] or 'pending',
            notes=row[6] or '', meeting_id=row[7]
        )
    
    def _row_to_email_template(self, row) -> EmailTemplate:
        """Convert database row to EmailTemplate object"""
        return EmailTemplate(
            template_id=row[0], name=row[1], subject=row[2], body=row[3],
            template_type=row[4], variables=json.loads(row[5]) if row[5] else [],
            created_date=datetime.fromisoformat(row[6]) if row[6] else datetime.now(),
            is_active=bool(row[7])
        )
