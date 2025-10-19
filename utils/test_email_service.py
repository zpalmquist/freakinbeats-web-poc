#!/usr/bin/env python3
"""
Manual test script for OrderService email functionality.

Run this script to validate:
1. Gmail SMTP configuration is correct
2. Customer confirmation emails send successfully
3. Admin warning emails work when customer email fails

Usage:
    python3 utils/test_email_service.py
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app import create_app
from app.services.order_service import OrderService


def test_customer_confirmation():
    """Test sending a customer confirmation email."""
    print("\n" + "="*60)
    print("TEST 1: Customer Confirmation Email")
    print("="*60)
    
    app = create_app()
    with app.app_context():
        service = OrderService()
        
        # Check configuration
        if not service._is_configured():
            print("FAILED: Email not configured")
            print("   Please set MAIL_USERNAME and MAIL_APP_PASSWORD in .env")
            return False
        
        # Test data
        customer_email = input("Enter test customer email (or press Enter for admin email): ").strip()
        if not customer_email:
            customer_email = app.config.get('ORDER_EMAIL_TO')
        
        order_id = service.generate_order_id()
        customer_name = "Test Customer"
        cart_items = [
            {
                'artist': 'Miles Davis',
                'title': 'Kind of Blue',
                'label': 'Columbia',
                'format': 'Vinyl LP',
                'price': 29.99
            },
            {
                'artist': 'John Coltrane',
                'title': 'A Love Supreme',
                'label': 'Impulse!',
                'format': 'Vinyl LP',
                'price': 34.99
            }
        ]
        total_price = 64.98
        payment_method = "PayPal"
        
        print(f"\nSending test confirmation to: {customer_email}")
        print(f"Order ID: {order_id}")
        
        success = service.send_order_confirmation(
            customer_email=customer_email,
            order_id=order_id,
            customer_name=customer_name,
            cart_items=cart_items,
            total_price=total_price,
            payment_method=payment_method
        )
        
        if success:
            print("SUCCESS: Email sent successfully!")
            print(f"   Check inbox: {customer_email}")
            return True
        else:
            print("FAILED: Email not sent")
            print("   Check logs above for error details")
            return False


def test_invalid_email():
    """Test admin warning when customer email fails."""
    print("\n" + "="*60)
    print("TEST 2: Admin Warning on Failed Customer Email")
    print("="*60)
    
    app = create_app()
    with app.app_context():
        service = OrderService()
        
        admin_email = app.config.get('ORDER_EMAIL_TO')
        if not admin_email:
            print("❌ SKIPPED: ORDER_EMAIL_TO not configured")
            return False
        
        # Use invalid email to trigger failure and admin warning
        invalid_email = "invalid-email-format"
        order_id = service.generate_order_id()
        
        print(f"\nSending to INVALID email: {invalid_email}")
        print(f"Admin should receive warning at: {admin_email}")
        print(f"Order ID: {order_id}")
        
        success = service.send_order_confirmation(
            customer_email=invalid_email,
            order_id=order_id,
            customer_name="Test Customer",
            cart_items=[{'artist': 'Test', 'title': 'Test', 'label': 'Test', 'format': 'Vinyl', 'price': 10.00}],
            total_price=10.00,
            payment_method="Test"
        )
        
        if not success:
            print("SUCCESS: Email failed as expected")
            print(f"   Check admin inbox for warning: {admin_email}")
            return True
        else:
            print("UNEXPECTED: Email sent to invalid address")
            return False


def test_email_configuration():
    """Verify email configuration is present."""
    print("\n" + "="*60)
    print("TEST 0: Email Configuration Check")
    print("="*60)
    
    app = create_app()
    with app.app_context():
        config_vars = {
            'MAIL_SERVER': app.config.get('MAIL_SERVER'),
            'MAIL_PORT': app.config.get('MAIL_PORT'),
            'MAIL_USE_TLS': app.config.get('MAIL_USE_TLS'),
            'MAIL_USERNAME': app.config.get('MAIL_USERNAME'),
            'MAIL_PASSWORD': '***' if app.config.get('MAIL_PASSWORD') else None,
            'MAIL_DEFAULT_SENDER': app.config.get('MAIL_DEFAULT_SENDER'),
            'ORDER_EMAIL_TO': app.config.get('ORDER_EMAIL_TO')
        }
        
        all_configured = True
        for key, value in config_vars.items():
            status = "✅" if value else "❌"
            print(f"{status} {key}: {value}")
            if not value:
                all_configured = False
        
        if all_configured:
            print("\n✅ All email configuration present")
            return True
        else:
            print("\n❌ Missing configuration - check .env file")
            return False


def main():
    """Run all email tests."""
    print("\n" + "="*60)
    print("FREAKINBEATS ORDER SERVICE EMAIL TESTS")
    print("="*60)
    
    # Test 0: Configuration
    config_ok = test_email_configuration()
    if not config_ok:
        print("\n⚠️  Fix configuration before running email tests")
        return
    
    # Test 1: Customer confirmation
    test_customer_confirmation()
    
    # Test 2: Admin warning on failure
    response = input("\nTest admin warning email? (y/n): ").strip().lower()
    if response == 'y':
        test_invalid_email()
    
    print("\n" + "="*60)
    print("TESTING COMPLETE")
    print("="*60)
    print("\nNext steps:")
    print("1. Check your email inbox for test messages")
    print("2. Verify email formatting looks correct")
    print("3. If tests passed, commit this validation")
    print("\n")


if __name__ == '__main__':
    main()
