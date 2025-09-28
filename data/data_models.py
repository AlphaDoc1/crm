"""
Data models and structures for the Offline AI CRM Assistant
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional, Union
from enum import Enum
import uuid

class CustomerStatus(Enum):
    """Customer status enumeration"""
    PROSPECT = "prospect"
    LEAD = "lead"
    ACTIVE = "active"
    INACTIVE = "inactive"
    CHURNED = "churned"

class SaleStatus(Enum):
    """Sale status enumeration"""
    PENDING = "pending"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"

class MeetingType(Enum):
    """Meeting type enumeration"""
    SALES_CALL = "sales_call"
    FOLLOW_UP = "follow_up"
    DEMO = "demo"
    NEGOTIATION = "negotiation"
    CLOSING = "closing"
    GENERAL = "general"

@dataclass
class Customer:
    """Customer data model"""
    customer_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    email: str = ""
    phone: str = ""
    company: str = ""
    industry: str = ""
    status: CustomerStatus = CustomerStatus.PROSPECT
    created_date: datetime = field(default_factory=datetime.now)
    last_contact: Optional[datetime] = None
    total_revenue: float = 0.0
    last_purchase_date: Optional[datetime] = None
    notes: str = ""
    tags: List[str] = field(default_factory=list)
    source: str = ""
    assigned_to: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'customer_id': self.customer_id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'company': self.company,
            'industry': self.industry,
            'status': self.status.value,
            'created_date': self.created_date.isoformat() if self.created_date else None,
            'last_contact': self.last_contact.isoformat() if self.last_contact else None,
            'total_revenue': self.total_revenue,
            'last_purchase_date': self.last_purchase_date.isoformat() if self.last_purchase_date else None,
            'notes': self.notes,
            'tags': self.tags,
            'source': self.source,
            'assigned_to': self.assigned_to
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Customer':
        """Create from dictionary"""
        # Parse dates
        created_date = None
        if data.get('created_date'):
            try:
                created_date = datetime.fromisoformat(data['created_date'])
            except ValueError:
                created_date = datetime.now()
        
        last_contact = None
        if data.get('last_contact'):
            try:
                last_contact = datetime.fromisoformat(data['last_contact'])
            except ValueError:
                pass
        
        last_purchase_date = None
        if data.get('last_purchase_date'):
            try:
                last_purchase_date = datetime.fromisoformat(data['last_purchase_date'])
            except ValueError:
                pass
        
        return cls(
            customer_id=data.get('customer_id', str(uuid.uuid4())),
            name=data.get('name', ''),
            email=data.get('email', ''),
            phone=data.get('phone', ''),
            company=data.get('company', ''),
            industry=data.get('industry', ''),
            status=CustomerStatus(data.get('status', 'prospect')),
            created_date=created_date or datetime.now(),
            last_contact=last_contact,
            total_revenue=float(data.get('total_revenue', 0.0)),
            last_purchase_date=last_purchase_date,
            notes=data.get('notes', ''),
            tags=data.get('tags', []),
            source=data.get('source', ''),
            assigned_to=data.get('assigned_to', '')
        )

@dataclass
class Sale:
    """Sale data model"""
    sale_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: str = ""
    product: str = ""
    amount: float = 0.0
    sale_date: datetime = field(default_factory=datetime.now)
    salesperson: str = ""
    status: SaleStatus = SaleStatus.PENDING
    notes: str = ""
    commission: float = 0.0
    payment_terms: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'sale_id': self.sale_id,
            'customer_id': self.customer_id,
            'product': self.product,
            'amount': self.amount,
            'sale_date': self.sale_date.isoformat(),
            'salesperson': self.salesperson,
            'status': self.status.value,
            'notes': self.notes,
            'commission': self.commission,
            'payment_terms': self.payment_terms
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Sale':
        """Create from dictionary"""
        sale_date = datetime.now()
        if data.get('sale_date'):
            try:
                sale_date = datetime.fromisoformat(data['sale_date'])
            except ValueError:
                pass
        
        return cls(
            sale_id=data.get('sale_id', str(uuid.uuid4())),
            customer_id=data.get('customer_id', ''),
            product=data.get('product', ''),
            amount=float(data.get('amount', 0.0)),
            sale_date=sale_date,
            salesperson=data.get('salesperson', ''),
            status=SaleStatus(data.get('status', 'pending')),
            notes=data.get('notes', ''),
            commission=float(data.get('commission', 0.0)),
            payment_terms=data.get('payment_terms', '')
        )

@dataclass
class Meeting:
    """Meeting data model"""
    meeting_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    meeting_type: MeetingType = MeetingType.GENERAL
    date: datetime = field(default_factory=datetime.now)
    duration: int = 60  # minutes
    attendees: List[str] = field(default_factory=list)
    customer_id: Optional[str] = None
    notes: str = ""
    action_items: List[Dict[str, Any]] = field(default_factory=list)
    follow_up_date: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'meeting_id': self.meeting_id,
            'title': self.title,
            'meeting_type': self.meeting_type.value,
            'date': self.date.isoformat(),
            'duration': self.duration,
            'attendees': self.attendees,
            'customer_id': self.customer_id,
            'notes': self.notes,
            'action_items': self.action_items,
            'follow_up_date': self.follow_up_date.isoformat() if self.follow_up_date else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Meeting':
        """Create from dictionary"""
        date = datetime.now()
        if data.get('date'):
            try:
                date = datetime.fromisoformat(data['date'])
            except ValueError:
                pass
        
        follow_up_date = None
        if data.get('follow_up_date'):
            try:
                follow_up_date = datetime.fromisoformat(data['follow_up_date'])
            except ValueError:
                pass
        
        return cls(
            meeting_id=data.get('meeting_id', str(uuid.uuid4())),
            title=data.get('title', ''),
            meeting_type=MeetingType(data.get('meeting_type', 'general')),
            date=date,
            duration=int(data.get('duration', 60)),
            attendees=data.get('attendees', []),
            customer_id=data.get('customer_id'),
            notes=data.get('notes', ''),
            action_items=data.get('action_items', []),
            follow_up_date=follow_up_date
        )

@dataclass
class ActionItem:
    """Action item data model"""
    action_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    description: str = ""
    assigned_to: str = ""
    due_date: Optional[datetime] = None
    priority: str = "medium"  # high, medium, low
    status: str = "pending"  # pending, in_progress, completed
    notes: str = ""
    meeting_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'action_id': self.action_id,
            'description': self.description,
            'assigned_to': self.assigned_to,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'priority': self.priority,
            'status': self.status,
            'notes': self.notes,
            'meeting_id': self.meeting_id
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ActionItem':
        """Create from dictionary"""
        due_date = None
        if data.get('due_date'):
            try:
                due_date = datetime.fromisoformat(data['due_date'])
            except ValueError:
                pass
        
        return cls(
            action_id=data.get('action_id', str(uuid.uuid4())),
            description=data.get('description', ''),
            assigned_to=data.get('assigned_to', ''),
            due_date=due_date,
            priority=data.get('priority', 'medium'),
            status=data.get('status', 'pending'),
            notes=data.get('notes', ''),
            meeting_id=data.get('meeting_id')
        )

@dataclass
class EmailTemplate:
    """Email template data model"""
    template_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    subject: str = ""
    body: str = ""
    template_type: str = ""  # follow_up, welcome, promotional
    variables: List[str] = field(default_factory=list)
    created_date: datetime = field(default_factory=datetime.now)
    is_active: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'template_id': self.template_id,
            'name': self.name,
            'subject': self.subject,
            'body': self.body,
            'template_type': self.template_type,
            'variables': self.variables,
            'created_date': self.created_date.isoformat(),
            'is_active': self.is_active
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'EmailTemplate':
        """Create from dictionary"""
        created_date = datetime.now()
        if data.get('created_date'):
            try:
                created_date = datetime.fromisoformat(data['created_date'])
            except ValueError:
                pass
        
        return cls(
            template_id=data.get('template_id', str(uuid.uuid4())),
            name=data.get('name', ''),
            subject=data.get('subject', ''),
            body=data.get('body', ''),
            template_type=data.get('template_type', ''),
            variables=data.get('variables', []),
            created_date=created_date,
            is_active=data.get('is_active', True)
        )

@dataclass
class CRMData:
    """Container for all CRM data"""
    customers: List[Customer] = field(default_factory=list)
    sales: List[Sale] = field(default_factory=list)
    meetings: List[Meeting] = field(default_factory=list)
    action_items: List[ActionItem] = field(default_factory=list)
    email_templates: List[EmailTemplate] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'customers': [customer.to_dict() for customer in self.customers],
            'sales': [sale.to_dict() for sale in self.sales],
            'meetings': [meeting.to_dict() for meeting in self.meetings],
            'action_items': [action.to_dict() for action in self.action_items],
            'email_templates': [template.to_dict() for template in self.email_templates]
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CRMData':
        """Create from dictionary"""
        return cls(
            customers=[Customer.from_dict(c) for c in data.get('customers', [])],
            sales=[Sale.from_dict(s) for s in data.get('sales', [])],
            meetings=[Meeting.from_dict(m) for m in data.get('meetings', [])],
            action_items=[ActionItem.from_dict(a) for a in data.get('action_items', [])],
            email_templates=[EmailTemplate.from_dict(t) for t in data.get('email_templates', [])]
        )
    
    def get_customer_by_id(self, customer_id: str) -> Optional[Customer]:
        """Get customer by ID"""
        for customer in self.customers:
            if customer.customer_id == customer_id:
                return customer
        return None
    
    def get_sales_by_customer(self, customer_id: str) -> List[Sale]:
        """Get sales by customer ID"""
        return [sale for sale in self.sales if sale.customer_id == customer_id]
    
    def get_meetings_by_customer(self, customer_id: str) -> List[Meeting]:
        """Get meetings by customer ID"""
        return [meeting for meeting in self.meetings if meeting.customer_id == customer_id]
    
    def get_action_items_by_assignee(self, assignee: str) -> List[ActionItem]:
        """Get action items by assignee"""
        return [action for action in self.action_items if action.assigned_to == assignee]
    
    def get_customers_by_status(self, status: CustomerStatus) -> List[Customer]:
        """Get customers by status"""
        return [customer for customer in self.customers if customer.status == status]
    
    def get_top_customers_by_revenue(self, limit: int = 10) -> List[Customer]:
        """Get top customers by revenue"""
        sorted_customers = sorted(self.customers, key=lambda x: x.total_revenue, reverse=True)
        return sorted_customers[:limit]
    
    def get_revenue_by_period(self, start_date: datetime, end_date: datetime) -> float:
        """Get total revenue for a period"""
        period_sales = [
            sale for sale in self.sales 
            if start_date <= sale.sale_date <= end_date and sale.status == SaleStatus.COMPLETED
        ]
        return sum(sale.amount for sale in period_sales)
    
    def get_customer_count_by_industry(self) -> Dict[str, int]:
        """Get customer count by industry"""
        industry_counts = {}
        for customer in self.customers:
            industry = customer.industry or "Unknown"
            industry_counts[industry] = industry_counts.get(industry, 0) + 1
        return industry_counts
