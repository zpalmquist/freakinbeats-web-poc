"""
Manual test script for order email functionality.

This script validates that:
1. Flask-Mail is properly configured
2. Gmail SMTP connection works
3. Customer confirmation emails send successfully
4. Admin warning emails work when customer email fails

Usage:
    python3 utils/test_order_email.py
"""
from app import create_app
from app.services.order_service import OrderService


def test_email_configuration():
    """Test that email is properly configured."""
    print("\n=== Testing Email Configuration ===")
    app = create_app()
    
    with app.app_context():
        config = app.config
        
        print(f"MAIL_SERVER: {config.get('MAIL_SERVER')}")
        print(f"MAIL_PORT: {config.get('MAIL_PORT')}")
        print(f"MAIL_USE_TLS: {config.get('MAIL_USE_TLS')}")
        print(f"MAIL_USERNAME: {config.get('MAIL_USERNAME')}")
        print(f"MAIL_PASSWORD: {'***' if config.get('MAIL_PASSWORD') else 'NOT SET'}")
        print(f"MAIL_DEFAULT_SENDER: {config.get('MAIL_DEFAULT_SENDER')}")
        print(f"ORDER_EMAIL_TO: {config.get('ORDER_EMAIL_TO')}")
        
        if not config.get('MAIL_USERNAME') or not config.get('MAIL_PASSWORD'):
            print("\n❌ FAILED: Email credentials not configured")
            print("Please set MAIL_USERNAME and MAIL_APP_PASSWORD in .env")
            return False
        
        print("\n✅ Email configuration looks good")
        return True


def test_customer_confirmation():
    """Test sending a customer confirmation email."""
    print("\n=== Testing Customer Confirmation Email ===")
    app = create_app()
    
    with app.app_context():
        service = OrderService()
        
        # Test data
        test_email = input("Enter email to send test confirmation to: ").strip()
        if not test_email:
            print("❌ No email provided, skipping test")
            return False
        
        test_order = {
            'order_id': service.generate_order_id(),
            'customer_name': 'Test Customer',
            'customer_email': test_email,
            'cart_items': [
                {
                    'artist': 'The Beatles',
                    'title': 'Abbey Road',
                    'label': 'Apple Records',
                    'format': 'Vinyl LP',
                    'price': 29.99
                },
                {
                    'artist': 'Pink Floyd',
                    'title': 'Dark Side of the Moon',
                    'label': 'Harvest',
                    'format': 'Vinyl LP',
                    'price': 34.99
                }
            ],
            'total_price': 64.98,
            'payment_method': 'PayPal'
        }
        
        print(f"\nSending test confirmation to: {test_email}")
        print(f"Order ID: {test_order['order_id']}")
        
        success = service.send_order_confirmation(
            customer_email=test_order['customer_email'],
            order_id=test_order['order_id'],
            customer_name=test_order['customer_name'],
            cart_items=test_order['cart_items'],
            total_price=test_order['total_price'],
            payment_method=test_order['payment_method']
        )
        
        if success:
            print(f"\n✅ SUCCESS: Confirmation email sent to {test_email}")
            print("Check your inbox (and spam folder) for the email")
            return True
        else:
            print(f"\n❌ FAILED: Could not send confirmation email")
            print("Check the logs above for error details")
            return False


def test_admin_warning():
    """Test admin warning email when customer email fails."""
    print("\n=== Testing Admin Warning Email ===")
    app = create_app()
    
    with app.app_context():
        service = OrderService()
        
        # Use invalid email to trigger failure
        test_order = {
            'order_id': service.generate_order_id(),
            'customer_name': 'Test Customer',
            'customer_email': 'invalid-email-address',  # Invalid email
            'cart_items': [{'artist': 'Test', 'title': 'Test', 'format': 'Vinyl', 'price': 10.00}],
            'total_price': 10.00,
            'payment_method': 'PayPal'
        }
        
        print(f"\nAttempting to send to invalid email: {test_order['customer_email']}")
        print(f"Order ID: {test_order['order_id']}")
        print("This should fail and trigger an admin warning email...")
        
        success = service.send_order_confirmation(
            customer_email=test_order['customer_email'],
            order_id=test_order['order_id'],
            customer_name=test_order['customer_name'],
            cart_items=test_order['cart_items'],
            total_price=test_order['total_price'],
            payment_method=test_order['payment_method']
        )
        
        if not success:
            print(f"\n✅ Customer email failed as expected")
            print("Check admin email for warning notification")
            return True
        else:
            print(f"\n⚠️ Email unexpectedly succeeded (invalid email accepted?)")
            return False


def main():
    """Run all email tests."""
    print("╔════════════════════════════════════════╗")
    print("║   Order Email System - Manual Tests   ║")
    print("╚════════════════════════════════════════╝")
    
    # Test 1: Configuration
    if not test_email_configuration():
        print("\n❌ Configuration test failed. Fix configuration before proceeding.")
        return
    
    # Test 2: Customer confirmation
    print("\n" + "="*50)
    customer_test = input("\nTest customer confirmation email? (y/n): ").strip().lower()
    if customer_test == 'y':
        test_customer_confirmation()
    
    # Test 3: Admin warning
    print("\n" + "="*50)
    admin_test = input("\nTest admin warning email (uses invalid email)? (y/n): ").strip().lower()
    if admin_test == 'y':
        test_admin_warning()
    
    print("\n" + "="*50)
    print("\n✅ Manual testing complete!")
    print("\nNext steps:")
    print("1. Verify emails were received")
    print("2. Check email content and formatting")
    print("3. If all looks good, proceed to Commit 5 (retry logic)")


if __name__ == '__main__':
    main()
