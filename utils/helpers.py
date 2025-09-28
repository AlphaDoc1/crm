"""
Helper utility functions for the Offline AI CRM Assistant
"""
import re
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union
import pandas as pd
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def setup_logging(log_file: str = None, level: str = "INFO"):
    """Setup logging configuration"""
    log_level = getattr(logging, level.upper(), logging.INFO)
    
    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Setup file handler if log_file is provided
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    # Setup console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    logger.setLevel(log_level)

def validate_email(email: str) -> bool:
    """Validate email format"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def validate_phone(phone: str) -> bool:
    """Validate phone number format"""
    # Remove all non-digit characters
    digits_only = re.sub(r'\D', '', phone)
    # Check if it's a valid length (7-15 digits)
    return 7 <= len(digits_only) <= 15

def validate_date(date_str: str, format: str = "%Y-%m-%d") -> bool:
    """Validate date format"""
    try:
        datetime.strptime(date_str, format)
        return True
    except ValueError:
        return False

def parse_date(date_str: str, format: str = "%Y-%m-%d") -> Optional[datetime]:
    """Parse date string to datetime object"""
    try:
        return datetime.strptime(date_str, format)
    except ValueError:
        logger.warning(f"Could not parse date: {date_str}")
        return None

def format_currency(amount: Union[float, int, str]) -> str:
    """Format amount as currency"""
    try:
        amount_float = float(amount)
        return f"${amount_float:,.2f}"
    except (ValueError, TypeError):
        return str(amount)

def calculate_days_between(date1: str, date2: str, format: str = "%Y-%m-%d") -> int:
    """Calculate days between two dates"""
    try:
        d1 = datetime.strptime(date1, format)
        d2 = datetime.strptime(date2, format)
        return abs((d2 - d1).days)
    except ValueError:
        return 0

def get_date_range(days: int, end_date: str = None, format: str = "%Y-%m-%d") -> tuple:
    """Get date range for the last N days"""
    if end_date is None:
        end_date = datetime.now()
    else:
        end_date = parse_date(end_date, format)
        if end_date is None:
            end_date = datetime.now()
    
    start_date = end_date - timedelta(days=days)
    return start_date.strftime(format), end_date.strftime(format)

def clean_text(text: str) -> str:
    """Clean and normalize text"""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text.strip())
    # Remove special characters that might cause issues
    text = re.sub(r'[^\w\s\-.,!?@#$%&*()]', '', text)
    return text

def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to specified length"""
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix

def safe_get(data: Dict, key: str, default: Any = None) -> Any:
    """Safely get value from dictionary with nested key support"""
    keys = key.split('.')
    current = data
    
    for k in keys:
        if isinstance(current, dict) and k in current:
            current = current[k]
        else:
            return default
    
    return current

def flatten_dict(data: Dict, parent_key: str = '', sep: str = '.') -> Dict:
    """Flatten nested dictionary"""
    items = []
    for k, v in data.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)

def chunk_list(lst: List, chunk_size: int) -> List[List]:
    """Split list into chunks of specified size"""
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]

def merge_dataframes(df1: pd.DataFrame, df2: pd.DataFrame, 
                    on: str = None, how: str = 'inner') -> pd.DataFrame:
    """Merge two dataframes with error handling"""
    try:
        if on is None:
            # Try to find common columns
            common_cols = list(set(df1.columns) & set(df2.columns))
            if common_cols:
                on = common_cols[0]
            else:
                raise ValueError("No common columns found for merge")
        
        return pd.merge(df1, df2, on=on, how=how)
    except Exception as e:
        logger.error(f"Error merging dataframes: {e}")
        return pd.DataFrame()

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Calculate percentage change between two values"""
    if old_value == 0:
        return 100.0 if new_value > 0 else 0.0
    
    return ((new_value - old_value) / old_value) * 100

def format_percentage(value: float, decimal_places: int = 1) -> str:
    """Format percentage value"""
    return f"{value:.{decimal_places}f}%"

def create_summary_stats(data: List[float]) -> Dict[str, float]:
    """Create summary statistics for a list of numbers"""
    if not data:
        return {}
    
    return {
        'count': len(data),
        'mean': sum(data) / len(data),
        'min': min(data),
        'max': max(data),
        'sum': sum(data)
    }

def detect_outliers(data: List[float], threshold: float = 1.5) -> List[int]:
    """Detect outliers using IQR method"""
    if len(data) < 4:
        return []
    
    sorted_data = sorted(data)
    q1 = sorted_data[len(sorted_data) // 4]
    q3 = sorted_data[3 * len(sorted_data) // 4]
    iqr = q3 - q1
    
    lower_bound = q1 - threshold * iqr
    upper_bound = q3 + threshold * iqr
    
    outliers = []
    for i, value in enumerate(data):
        if value < lower_bound or value > upper_bound:
            outliers.append(i)
    
    return outliers

def sanitize_filename(filename: str) -> str:
    """Sanitize filename for safe file operations"""
    # Remove or replace invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Remove leading/trailing spaces and dots
    filename = filename.strip(' .')
    # Limit length
    if len(filename) > 255:
        filename = filename[:255]
    return filename

def ensure_directory(path: Union[str, Path]) -> Path:
    """Ensure directory exists, create if it doesn't"""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path

def save_json(data: Any, filepath: Union[str, Path], indent: int = 2) -> bool:
    """Save data to JSON file with error handling"""
    try:
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=indent, ensure_ascii=False, default=str)
        return True
    except Exception as e:
        logger.error(f"Error saving JSON file {filepath}: {e}")
        return False

def load_json(filepath: Union[str, Path]) -> Optional[Any]:
    """Load data from JSON file with error handling"""
    try:
        filepath = Path(filepath)
        if not filepath.exists():
            logger.warning(f"JSON file not found: {filepath}")
            return None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading JSON file {filepath}: {e}")
        return None

def generate_unique_id(prefix: str = "") -> str:
    """Generate unique identifier"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return f"{prefix}{timestamp}" if prefix else timestamp

def is_valid_uuid(uuid_string: str) -> bool:
    """Check if string is valid UUID"""
    uuid_pattern = re.compile(
        r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
        re.IGNORECASE
    )
    return bool(uuid_pattern.match(uuid_string))

def extract_numbers(text: str) -> List[float]:
    """Extract numbers from text"""
    numbers = re.findall(r'-?\d+\.?\d*', text)
    return [float(num) for num in numbers]

def extract_emails(text: str) -> List[str]:
    """Extract email addresses from text"""
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    return re.findall(email_pattern, text)

def extract_phone_numbers(text: str) -> List[str]:
    """Extract phone numbers from text"""
    phone_pattern = r'(\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    return re.findall(phone_pattern, text)

def normalize_whitespace(text: str) -> str:
    """Normalize whitespace in text"""
    return re.sub(r'\s+', ' ', text).strip()

def remove_html_tags(text: str) -> str:
    """Remove HTML tags from text"""
    clean = re.compile('<.*?>')
    return re.sub(clean, '', text)

def count_words(text: str) -> int:
    """Count words in text"""
    if not text:
        return 0
    return len(text.split())

def estimate_reading_time(text: str, words_per_minute: int = 200) -> float:
    """Estimate reading time in minutes"""
    word_count = count_words(text)
    return word_count / words_per_minute

# Initialize logging
setup_logging()
