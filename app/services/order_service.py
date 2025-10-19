"""Order service for handling order email notifications."""
from datetime import datetime
from typing import Dict, List, Optional
from uuid import uuid4
from flask import current_app


class OrderService:
    """
    Service for managing order email notifications.
    
    Sends two types of emails:
    1. Customer confirmation - acknowledges order receipt
    2. Admin notification - alerts admin of new order to process
    """
    
    def __init__(self, mail=None):
        """
        Initialize OrderService.
        
        Args:
            mail: Flask-Mail instance (injected for testing, defaults to app extension)
        """
        self.mail = mail or current_app.extensions.get('mail')
    
    def send_order_confirmation(
        self, 
        customer_email: str,
        order_id: str,
        customer_name: str,
        cart_items: List[Dict],
        shipping_address: Dict,
        total_price: float,
        payment_method: str,
        notes: Optional[str] = None
    ) -> bool:
        """
        Send order confirmation email to customer.
        
        Args:
            customer_email: Customer's email address
            order_id: Unique order identifier
            customer_name: Customer's full name
            cart_items: List of items in the order
            shipping_address: Dictionary with address fields
            total_price: Total order amount
            payment_method: Preferred payment method (PayPal, Venmo, etc.)
            notes: Optional special instructions
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        if not self._is_configured():
            current_app.logger.warning("Email not configured. Skipping customer confirmation.")
            return False
        
        # TODO: Implement in next commit
        current_app.logger.info(f"[STUB] Would send confirmation to {customer_email} for order {order_id}")
        return True
    
    def send_order_notification(
        self,
        order_id: str,
        customer_name: str,
        customer_email: str,
        customer_phone: Optional[str],
        cart_items: List[Dict],
        shipping_address: Dict,
        total_price: float,
        payment_method: str,
        notes: Optional[str] = None
    ) -> bool:
        """
        Send order notification email to admin.
        
        Args:
            order_id: Unique order identifier
            customer_name: Customer's full name
            customer_email: Customer's email for reply
            customer_phone: Customer's phone number (optional)
            cart_items: List of items in the order
            shipping_address: Dictionary with address fields
            total_price: Total order amount
            payment_method: Preferred payment method
            notes: Optional special instructions
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        if not self._is_configured():
            current_app.logger.warning("Email not configured. Skipping admin notification.")
            return False
        
        admin_email = current_app.config.get('ORDER_EMAIL_TO')
        if not admin_email:
            current_app.logger.error("ORDER_EMAIL_TO not configured")
            return False
        
        # TODO: Implement in next commit
        current_app.logger.info(f"[STUB] Would send notification to {admin_email} for order {order_id}")
        return True
    
    def _is_configured(self) -> bool:
        """
        Check if email settings are properly configured.
        
        Returns:
            bool: True if MAIL_USERNAME and MAIL_PASSWORD are set
        """
        return bool(
            current_app.config.get('MAIL_USERNAME') and 
            current_app.config.get('MAIL_PASSWORD')
        )
    
    def _build_customer_email_body(
        self,
        order_id: str,
        customer_name: str,
        cart_items: List[Dict],
        total_price: float,
        payment_method: str
    ) -> tuple[str, str]:
        """
        Build customer confirmation email body (plain text and HTML).
        
        Args:
            order_id: Unique order identifier
            customer_name: Customer's full name
            cart_items: List of items in the order
            total_price: Total order amount
            payment_method: Preferred payment method
            
        Returns:
            tuple: (plain_text_body, html_body)
        """
        # TODO: Implement in next commit
        return ("", "")
    
    def _build_admin_email_body(
        self,
        order_id: str,
        customer_name: str,
        customer_email: str,
        customer_phone: Optional[str],
        cart_items: List[Dict],
        shipping_address: Dict,
        total_price: float,
        payment_method: str,
        notes: Optional[str]
    ) -> tuple[str, str]:
        """
        Build admin notification email body (plain text and HTML).
        
        Args:
            order_id: Unique order identifier
            customer_name: Customer's full name
            customer_email: Customer's email
            customer_phone: Customer's phone (optional)
            cart_items: List of items in the order
            shipping_address: Shipping address dictionary
            total_price: Total order amount
            payment_method: Preferred payment method
            notes: Special instructions (optional)
            
        Returns:
            tuple: (plain_text_body, html_body)
        """
        # TODO: Implement in next commit
        return ("", "")
    
    @staticmethod
    def generate_order_id() -> str:
        """
        Generate a unique order ID.
        
        Format: FB-YYYYMMDD-XXXX (FB = Freakinbeats, date, random suffix)
        
        Returns:
            str: Unique order identifier
        """
        date_str = datetime.now().strftime('%Y%m%d')
        random_suffix = str(uuid4())[:8].upper()
        return f"FB-{date_str}-{random_suffix}"
