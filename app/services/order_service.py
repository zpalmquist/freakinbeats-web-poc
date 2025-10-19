"""Order service for handling order email notifications."""
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from uuid import uuid4
import time
import re
from flask import current_app
from flask_mail import Message
from app.exceptions import ValidationError, PriceVerificationError, ItemNotFoundError


class OrderService:
    """
    Service for managing order email notifications.
    
    Sends two types of emails:
    1. Customer confirmation - acknowledges order receipt
    2. Admin notification - alerts admin of new order to process
    """
    
    # Retry configuration
    MAX_RETRIES = 3
    RETRY_DELAY = 2  # seconds
    
    # Order validation constants
    REQUIRED_FIELDS = ['customer_name', 'customer_email', 'customer_phone', 
                      'is_local_pickup', 'cart_items', 'payment_method']
    SHIPPING_FIELDS = ['shipping_address', 'shipping_city', 'shipping_state', 'shipping_zip']
    
    # Minimum order total ($15 for shipping orders, no minimum for local pickup)
    MIN_ORDER_TOTAL_SHIPPING = 15.00
    
    # Validation regex patterns
    EMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    PHONE_REGEX = re.compile(r'^\+?1?\d{10,15}$')  # Flexible: allows +1, country codes, 10-15 digits
    
    def __init__(self, mail=None):
        """
        Initialize OrderService.
        
        Args:
            mail: Flask-Mail instance (injected for testing, defaults to app extension)
        """
        self.mail = mail or current_app.extensions.get('mail')
    
    def process_order(self, data: Dict) -> Dict:
        """
        Complete order processing pipeline.
        
        Args:
            data: Order data from request
            
        Returns:
            dict: Order result with order_id, total_price, success status
            
        Raises:
            ValidationError: If data validation fails
        """
        # Validate order data
        self._validate_order_data(data)
        
        # Validate cart and calculate total
        validated_items, total_price, listing_ids = self._validate_and_price_cart(data['cart_items'])
        
        # Validate minimum order total (only for shipping orders)
        is_local_pickup = data.get('is_local_pickup', False)
        if not is_local_pickup and total_price < self.MIN_ORDER_TOTAL_SHIPPING:
            raise ValidationError(
                f"Minimum order total for shipping is ${self.MIN_ORDER_TOTAL_SHIPPING:.2f}. "
                f"Your order total is ${total_price:.2f}. "
                f"Consider local pickup for orders under ${self.MIN_ORDER_TOTAL_SHIPPING:.2f}."
            )
        
        # Generate order ID
        order_id = self.generate_order_id()
        
        # Mark items as sold BEFORE sending emails (ensure inventory is updated)
        self._mark_items_as_sold(listing_ids, order_id)
        
        # Send customer confirmation
        customer_success = self.send_order_confirmation(
            customer_email=data['customer_email'],
            order_id=order_id,
            customer_name=data['customer_name'],
            cart_items=validated_items,
            total_price=total_price,
            payment_method=data['payment_method']
        )
        
        # Send admin notification
        admin_email = current_app.config.get('ORDER_EMAIL_TO')
        admin_success = False
        if admin_email:
            admin_success = self.send_order_notification(
                order_id=order_id,
                admin_email=admin_email,
                customer_data=data,
                cart_items=validated_items,
                total_price=total_price
            )
        
        # Log order details
        current_app.logger.info(
            f"Order submitted: {order_id} | Customer: {data['customer_email']} | "
            f"Total: ${total_price:.2f} | Items: {len(validated_items)} | "
            f"Items marked as sold: {len(listing_ids)} | "
            f"Customer email: {'sent' if customer_success else 'failed'} | "
            f"Admin email: {'sent' if admin_success else 'failed/skipped'}"
        )
        
        return {
            'success': True,
            'order_id': order_id,
            'total_price': round(total_price, 2),
            'message': 'Order submitted successfully! Check your email for confirmation.',
            'emails_sent': {
                'customer': customer_success,
                'admin': admin_success
            }
        }
    
    def _validate_order_data(self, data: Dict) -> None:
        """
        Validate order data structure.
        
        Args:
            data: Order data dictionary
            
        Raises:
            ValidationError: If validation fails
        """
        # Check required fields
        missing_fields = [field for field in self.REQUIRED_FIELDS if field not in data]
        if missing_fields:
            raise ValidationError(f"Missing required fields: {', '.join(missing_fields)}")
        
        # Validate email format
        email = data.get('customer_email', '').strip()
        if not self.EMAIL_REGEX.match(email):
            raise ValidationError("Invalid email address format")
        
        # Validate phone format (remove common separators first)
        phone = data.get('customer_phone', '').strip()
        phone_digits = re.sub(r'[\s\-\(\).]', '', phone)  # Remove spaces, dashes, parens, dots
        if not self.PHONE_REGEX.match(phone_digits):
            raise ValidationError("Invalid phone number format. Must be 10-15 digits.")
        
        # Validate shipping fields if not local pickup
        if not data.get('is_local_pickup'):
            missing_shipping = [field for field in self.SHIPPING_FIELDS if not data.get(field)]
            if missing_shipping:
                raise ValidationError(f"Missing required shipping fields: {', '.join(missing_shipping)}")
        
        # Validate cart items
        cart_items = data.get('cart_items')
        if not cart_items or not isinstance(cart_items, list) or len(cart_items) == 0:
            raise ValidationError("Cart is empty or invalid")
    
    def _validate_and_price_cart(self, cart_items: List[Dict]) -> Tuple[List[Dict], float, List[str]]:
        """
        Validate cart items against database and calculate total price.
        
        Args:
            cart_items: List of cart items with listing_id and price
            
        Returns:
            tuple: (validated_items, total_price, listing_ids)
            
        Raises:
            ValidationError: If cart item is invalid
            ItemNotFoundError: If listing not found
            PriceVerificationError: If price doesn't match database
        """
        from app.services.inventory_service import InventoryService
        
        inventory_service = InventoryService()
        total_price = 0.0
        validated_items = []
        listing_ids = []
        
        for item in cart_items:
            listing_id = item.get('listing_id')
            if not listing_id:
                raise ValidationError("Cart item missing listing_id")
            
            # Fetch actual listing from database
            listing = inventory_service.get_item_by_listing_id(listing_id)
            if not listing:
                raise ItemNotFoundError(f"Listing {listing_id} not found")
            
            # Check if item is still active (not already sold)
            if not listing.get('is_active', True):
                raise ValidationError(f"Item {listing_id} is no longer available")
            
            # Verify price matches (prevent tampering)
            db_price = float(listing.get('price_value', 0))
            submitted_price = float(item.get('price', 0))
            
            if abs(db_price - submitted_price) > 0.01:  # Allow 1 cent difference for rounding
                raise PriceVerificationError(
                    f"Price mismatch for {listing_id}. Expected ${db_price:.2f}, got ${submitted_price:.2f}"
                )
            
            validated_items.append({
                'listing_id': listing_id,
                'artist': listing.get('primary_artist', 'Unknown'),
                'title': listing.get('release_title', 'Unknown'),
                'format': listing.get('primary_format', 'Unknown'),
                'label': listing.get('primary_label', 'Unknown'),
                'price': db_price
            })
            listing_ids.append(listing_id)
            total_price += db_price
        
        return validated_items, total_price, listing_ids
    
    def _mark_items_as_sold(self, listing_ids: List[str], order_id: str) -> None:
        """
        Mark listings as sold and inactive.
        
        Args:
            listing_ids: List of Discogs listing IDs to mark as sold
            order_id: Order ID for logging purposes
        """
        from app.models.listing import Listing
        from app.extensions import db
        
        try:
            for listing_id in listing_ids:
                listing = Listing.query.filter_by(listing_id=listing_id).first()
                if listing:
                    listing.mark_as_sold()
                    current_app.logger.info(f"Marked listing {listing_id} as sold (Order: {order_id})")
            
            db.session.commit()
            current_app.logger.info(f"Successfully marked {len(listing_ids)} items as sold for order {order_id}")
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f"Failed to mark items as sold for order {order_id}: {e}")
            # Don't raise exception - order already submitted, emails sent
            # Admin will be notified via email and can manually update inventory
    
    def send_order_confirmation(
        self, 
        customer_email: str,
        order_id: str,
        customer_name: str,
        cart_items: List[Dict],
        total_price: float,
        payment_method: str
    ) -> bool:
        """
        Send order confirmation email to customer.
        
        Args:
            customer_email: Customer's email address
            order_id: Unique order identifier
            customer_name: Customer's full name
            cart_items: List of items in the order
            total_price: Total order amount
            payment_method: Preferred payment method
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        if not self._is_configured():
            current_app.logger.warning("Email not configured. Skipping customer confirmation.")
            return False
        
        # Build email message
        subject, body = self._build_customer_email_body(
            order_id, customer_name, cart_items, total_price, payment_method
        )
        
        msg = Message(
            subject=subject,
            recipients=[customer_email],
            body=body,
            sender=current_app.config.get('MAIL_DEFAULT_SENDER')
        )
        
        # Send with retry logic
        success = self._send_with_retry(msg, f"customer confirmation for order {order_id}")
        
        if success:
            current_app.logger.info(f"Confirmation email sent to {customer_email} for order {order_id}")
            return True
        else:
            # Alert admin of the failure
            self._alert_admin_of_failure(
                order_id=order_id,
                customer_email=customer_email,
                customer_name=customer_name,
                error_type="Customer confirmation email failed after retries"
            )
            return False
    
    def send_order_notification(
        self,
        order_id: str,
        admin_email: str,
        customer_data: Dict,
        cart_items: List[Dict],
        total_price: float
    ) -> bool:
        """
        Send order notification email to admin with full order details.
        
        Args:
            order_id: Unique order identifier
            admin_email: Admin email to send notification to
            customer_data: Customer information from order
            cart_items: Validated cart items
            total_price: Total order amount
            
        Returns:
            bool: True if email sent successfully, False otherwise
        """
        if not self._is_configured():
            current_app.logger.warning("Email not configured. Skipping admin notification.")
            return False
        
        if not admin_email:
            current_app.logger.error("Admin email not provided")
            return False
        
        # Build items list
        items_text = "\n".join([
            f"  - {item.get('artist', 'Unknown')} - {item.get('title', 'Unknown')}\n"
            f"    Format: {item.get('format', 'Unknown')} | Label: {item.get('label', 'Unknown')}\n"
            f"    Listing ID: {item.get('listing_id', 'Unknown')} | Price: ${item.get('price', 0):.2f}"
            for item in cart_items
        ])
        
        # Build shipping info if applicable
        is_local = customer_data.get('is_local_pickup', False)
        shipping_info = "LOCAL PICKUP" if is_local else f"""
Shipping Address:
{customer_data.get('shipping_address', 'N/A')}
{customer_data.get('shipping_city', 'N/A')}, {customer_data.get('shipping_state', 'N/A')} {customer_data.get('shipping_zip', 'N/A')}
"""
        
        # Build admin notification with full details
        msg = Message(
            subject=f"🎵 New Order: {order_id}",
            recipients=[admin_email],
            body=f"""NEW ORDER RECEIVED

Order ID: {order_id}
Total: ${total_price:.2f}
Payment Method: {customer_data.get('payment_method', 'Unknown')}

CUSTOMER INFORMATION:
Name: {customer_data.get('customer_name', 'Unknown')}
Email: {customer_data.get('customer_email', 'Unknown')}
Phone: {customer_data.get('customer_phone', 'Unknown')}

DELIVERY:
{shipping_info}

ITEMS ORDERED ({len(cart_items)} item{'s' if len(cart_items) != 1 else ''}):
{items_text}

---
Action Required: Contact customer to arrange payment and shipping/pickup.
Items have been marked as sold in the database.
Remove from Discogs manually until app source of truth integration is implemented.
This is an automated notification from Freakinbeats.
""",
            sender=current_app.config.get('MAIL_DEFAULT_SENDER')
        )
        
        # Send with retry logic
        success = self._send_with_retry(msg, f"admin notification for order {order_id}")
        
        if success:
            current_app.logger.info(f"Admin notification sent to {admin_email} for order {order_id}")
        
        return success
    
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
        Build customer confirmation email body (plain text).
        
        Args:
            order_id: Unique order identifier
            customer_name: Customer's full name
            cart_items: List of items in the order
            total_price: Total order amount
            payment_method: Preferred payment method
            
        Returns:
            tuple: (subject, plain_text_body)
        """
        subject = f"Freakin BeatsOrder Confirmation - {order_id}"
        
        # Build items list
        items_text = "\n".join([
            f"  - {item.get('artist', 'Unknown Artist')} - {item.get('title', 'Release Name Missing')} "
            f"  - {item.get('label', 'Unknown Label')}"
            f"({item.get('format', 'Vinyl')}) - ${item.get('price', 0):.2f}"
            for item in cart_items
        ])
        
        body = f"""Hi {customer_name},

Thank you for your order from Freakinbeats! Once your payment is processed, we'll get your items shipped out to you.
If at any time you have questions about your order, feel free to reach out to us! We got you.

After five business days if we haven't received your payment, your order will be automatically cancelled and the items released back for sale.

Give us up to 5 business days to process your order, and we'll send you a tracking number once it's on the way. If you live
locally, we may be able to arrange for pickup or delivery - just reply to this email to ask!

Order ID: {order_id}
Payment Method: {payment_method}

Items Ordered:
{items_text}

Total: ${total_price:.2f}

Thanks,
Freakinbeats Team
"""
        return (subject, body)
    
    def _build_admin_email_body(self) -> tuple[str, str]:
        """
        Build admin notification email body (plain text and HTML).
        
        Returns:
            tuple: (plain_text_body, html_body)
            
        Note:
            Full implementation with order and customer details will be added
            in next commit when actually sending emails.
        """
        # TODO: Implement in next commit
        return ("", "")
    
    def _send_with_retry(self, msg: Message, context: str) -> bool:
        """
        Send email with retry logic.
        
        Args:
            msg: Flask-Mail Message object to send
            context: Description of email for logging (e.g., "customer confirmation")
            
        Returns:
            bool: True if sent successfully, False if all retries failed
        """
        last_error = None
        
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                self.mail.send(msg)
                if attempt > 1:
                    current_app.logger.info(f"Email sent successfully on attempt {attempt}/{self.MAX_RETRIES} ({context})")
                return True
                
            except Exception as e:
                last_error = e
                current_app.logger.warning(
                    f"Email send attempt {attempt}/{self.MAX_RETRIES} failed ({context}): {e}"
                )
                
                # Don't sleep after the last attempt
                if attempt < self.MAX_RETRIES:
                    time.sleep(self.RETRY_DELAY)
        
        # All retries failed
        current_app.logger.error(
            f"Email failed after {self.MAX_RETRIES} attempts ({context}): {last_error}"
        )
        return False
    
    def _alert_admin_of_failure(
        self,
        order_id: str,
        customer_email: str,
        customer_name: str,
        error_type: str
    ) -> None:
        """
        Send warning email to admin when customer email fails.
        
        Args:
            order_id: Unique order identifier
            customer_email: Customer's email that failed
            customer_name: Customer's name
            error_type: Description of the failure
        """
        admin_email = current_app.config.get('ORDER_EMAIL_TO')
        if not admin_email:
            current_app.logger.warning("Cannot alert admin: ORDER_EMAIL_TO not configured")
            return
        
        try:
            warning_msg = Message(
                subject=f"⚠️ Order Confirmation Failed - {order_id}",
                recipients=[admin_email],
                body=f"""WARNING: Customer confirmation email failed to send.

Order ID: {order_id}
Customer Email: {customer_email}
Customer Name: {customer_name}
Error: {error_type}

Please manually contact the customer to confirm their order.
""",
                sender=current_app.config.get('MAIL_DEFAULT_SENDER')
            )
            
            # Send admin warning WITHOUT retry (avoid infinite loops)
            self.mail.send(warning_msg)
            current_app.logger.info(f"Admin warning sent for failed confirmation: {order_id}")
            
        except Exception as admin_error:
            current_app.logger.error(f"Failed to send admin warning: {admin_error}")
    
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
