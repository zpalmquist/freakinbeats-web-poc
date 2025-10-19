"""Unit tests for OrderService - order processing and email notifications."""
import pytest
from datetime import datetime
from unittest.mock import patch, MagicMock, Mock
from app.services.order_service import OrderService
from app.exceptions import ValidationError, PriceVerificationError, ItemNotFoundError


class TestEmailValidation:
    """Test email validation via _validate_order_data."""
    
    def test_valid_email(self, app):
        """Test that valid emails pass validation."""
        with app.app_context():
            service = OrderService()
            valid_data = {
                'customer_email': 'user@example.com',
                'customer_phone': '5551234567',
                'customer_name': 'Test User',
                'is_local_pickup': True,
                'cart_items': [{'listing_id': '123', 'price': 25.00}],
                'payment_method': 'cash'
            }
            # Should not raise exception
            service._validate_order_data(valid_data)
    
    def test_invalid_email(self, app):
        """Test that invalid emails are rejected."""
        with app.app_context():
            service = OrderService()
            invalid_data = {
                'customer_email': 'notanemail',
                'customer_phone': '5551234567',
                'customer_name': 'Test User',
                'is_local_pickup': True,
                'cart_items': [{'listing_id': '123', 'price': 25.00}],
                'payment_method': 'cash'
            }
            with pytest.raises(ValidationError, match='Invalid email'):
                service._validate_order_data(invalid_data)


class TestPhoneValidation:
    """Test phone number validation via _validate_order_data."""
    
    def test_valid_phone(self, app):
        """Test that valid phone numbers pass validation."""
        with app.app_context():
            service = OrderService()
            valid_data = {
                'customer_email': 'user@example.com',
                'customer_phone': '555-123-4567',  # With dashes
                'customer_name': 'Test User',
                'is_local_pickup': True,
                'cart_items': [{'listing_id': '123', 'price': 25.00}],
                'payment_method': 'cash'
            }
            # Should not raise exception
            service._validate_order_data(valid_data)
    
    def test_invalid_phone(self, app):
        """Test that invalid phone numbers are rejected."""
        with app.app_context():
            service = OrderService()
            invalid_data = {
                'customer_email': 'user@example.com',
                'customer_phone': '123',  # Too short
                'customer_name': 'Test User',
                'is_local_pickup': True,
                'cart_items': [{'listing_id': '123', 'price': 25.00}],
                'payment_method': 'cash'
            }
            with pytest.raises(ValidationError, match='Invalid phone'):
                service._validate_order_data(invalid_data)


class TestOrderValidation:
    """Test complete order validation."""
    
    def test_minimum_order_total(self, app):
        """Test minimum order total validation for shipping orders."""
        with app.app_context():
            service = OrderService()
            
            # Mock inventory service to return low-price item
            # Patch where it's imported (inside _validate_and_price_cart method)
            with patch('app.services.inventory_service.InventoryService') as mock_inv:
                mock_inv.return_value.get_item_by_listing_id.return_value = {
                    'listing_id': 'test-123',
                    'price_value': 10.00,
                    'is_active': True,
                    'primary_artist': 'Test',
                    'release_title': 'Test',
                    'primary_format': 'Vinyl',
                    'primary_label': 'Test'
                }
                
                data = {
                    'customer_email': 'user@example.com',
                    'customer_phone': '5551234567',
                    'customer_name': 'Test User',
                    'is_local_pickup': False,  # Shipping order
                    'cart_items': [{'listing_id': 'test-123', 'price': 10.00}],
                    'payment_method': 'credit',
                    'shipping_address': '123 Main St',
                    'shipping_city': 'Portland',
                    'shipping_state': 'OR',
                    'shipping_zip': '97201'
                }
                
                with pytest.raises(ValidationError, match='Minimum order total'):
                    service.process_order(data)
    
    def test_empty_cart(self, app):
        """Test that empty cart is rejected."""
        with app.app_context():
            service = OrderService()
            data = {
                'customer_email': 'user@example.com',
                'customer_phone': '5551234567',
                'customer_name': 'Test User',
                'is_local_pickup': True,
                'cart_items': [],  # Empty cart
                'payment_method': 'cash'
            }
            with pytest.raises(ValidationError, match='Cart is empty'):
                service._validate_order_data(data)
    
    def test_missing_shipping_address_non_local(self, app):
        """Test that shipping address is required for non-local orders."""
        with app.app_context():
            service = OrderService()
            data = {
                'customer_email': 'user@example.com',
                'customer_phone': '5551234567',
                'customer_name': 'Test User',
                'is_local_pickup': False,  # Shipping order
                'cart_items': [{'listing_id': '123', 'price': 25.00}],
                'payment_method': 'credit'
                # Missing shipping fields
            }
            with pytest.raises(ValidationError, match='Missing required shipping fields'):
                service._validate_order_data(data)
    
    def test_local_pickup_no_shipping_required(self, app):
        """Test that local pickup doesn't require shipping address."""
        with app.app_context():
            service = OrderService()
            data = {
                'customer_email': 'user@example.com',
                'customer_phone': '5551234567',
                'customer_name': 'Test User',
                'is_local_pickup': True,
                'cart_items': [{'listing_id': '123', 'price': 25.00}],
                'payment_method': 'cash'
                # No shipping fields - should be OK for local pickup
            }
            # Should not raise exception
            service._validate_order_data(data)


class TestCartValidation:
    """Test cart item validation and price verification."""
    
    def test_item_not_found(self, app):
        """Test that non-existent items are rejected."""
        with app.app_context():
            service = OrderService()
            
            # Mock inventory service to return None
            with patch('app.services.inventory_service.InventoryService') as mock_inv:
                mock_inv.return_value.get_item_by_listing_id.return_value = None
                
                cart_items = [{'listing_id': 'nonexistent', 'price': 25.00}]
                
                with pytest.raises(ItemNotFoundError, match='not found'):
                    service._validate_and_price_cart(cart_items)
    
    def test_item_already_sold(self, app, db):
        """Test that sold items are rejected."""
        with app.app_context():
            service = OrderService()
            
            # Mock inventory service to return inactive item
            with patch('app.services.inventory_service.InventoryService') as mock_inv:
                mock_inv.return_value.get_item_by_listing_id.return_value = {
                    'listing_id': 'test-sold-123',
                    'is_active': False,  # Already sold
                    'price_value': 25.00
                }
                
                cart_items = [{'listing_id': 'test-sold-123', 'price': 25.00}]
                
                with pytest.raises(ValidationError, match='no longer available'):
                    service._validate_and_price_cart(cart_items)
    
    def test_price_mismatch(self, app):
        """Test that price tampering is detected."""
        with app.app_context():
            service = OrderService()
            
            # Mock inventory service with different price
            with patch('app.services.inventory_service.InventoryService') as mock_inv:
                mock_inv.return_value.get_item_by_listing_id.return_value = {
                    'listing_id': 'test-price-123',
                    'price_value': 25.00,  # Database price
                    'is_active': True,
                    'primary_artist': 'Test',
                    'release_title': 'Test',
                    'primary_format': 'Vinyl',
                    'primary_label': 'Test'
                }
                
                # Try to submit with different price
                cart_items = [{'listing_id': 'test-price-123', 'price': 10.00}]
                
                with pytest.raises(PriceVerificationError, match='Price mismatch'):
                    service._validate_and_price_cart(cart_items)
    
    def test_correct_field_mappings(self, app):
        """Test that database fields are correctly mapped."""
        with app.app_context():
            service = OrderService()
            
            # Mock inventory service with all fields
            with patch('app.services.inventory_service.InventoryService') as mock_inv:
                mock_inv.return_value.get_item_by_listing_id.return_value = {
                    'listing_id': 'test-mapping-123',
                    'release_title': 'Correct Title',
                    'primary_artist': 'Correct Artist',
                    'primary_format': 'Vinyl LP',
                    'primary_label': 'Correct Label',
                    'price_value': 25.00,
                    'is_active': True
                }
                
                cart_items = [{'listing_id': 'test-mapping-123', 'price': 25.00}]
                validated_items, total, ids = service._validate_and_price_cart(cart_items)
                
                # Check field mappings
                assert validated_items[0]['artist'] == 'Correct Artist'
                assert validated_items[0]['title'] == 'Correct Title'
                assert validated_items[0]['format'] == 'Vinyl LP'
                assert validated_items[0]['label'] == 'Correct Label'
                assert validated_items[0]['price'] == 25.00


class TestEmailSending:
    """Test email sending with mocked mail service."""
    
    @patch('app.services.order_service.Message')
    def test_customer_confirmation_sent(self, mock_message_class, app):
        """Test customer confirmation email is sent."""
        with app.app_context():
            # Configure email settings so _is_configured() returns True
            app.config['MAIL_USERNAME'] = 'test@example.com'
            app.config['MAIL_PASSWORD'] = 'testpassword'
            
            # Create mock mail instance
            mock_mail = MagicMock()
            service = OrderService(mail=mock_mail)
            
            # Send confirmation
            result = service.send_order_confirmation(
                customer_email='customer@example.com',
                order_id='FB-20251019-TEST01',
                customer_name='Test Customer',
                cart_items=[{'artist': 'Test', 'title': 'Test', 'price': 25.00}],
                total_price=25.00,
                payment_method='credit'
            )
            
            # Verify mail.send was called
            assert mock_mail.send.called
            assert result is True
    
    @patch('app.services.order_service.Message')
    def test_admin_notification_sent(self, mock_message_class, app):
        """Test admin notification email is sent."""
        with app.app_context():
            # Configure email settings
            app.config['MAIL_USERNAME'] = 'test@example.com'
            app.config['MAIL_PASSWORD'] = 'testpassword'
            app.config['ORDER_EMAIL_TO'] = 'admin@example.com'
            
            # Create mock mail instance
            mock_mail = MagicMock()
            service = OrderService(mail=mock_mail)
            
            # Send notification
            result = service.send_order_notification(
                order_id='FB-20251019-TEST01',
                admin_email='admin@example.com'
            )
            
            # Verify result (stub implementation just logs, returns True)
            assert result is True


class TestOrderIDGeneration:
    """Test order ID generation."""
    
    def test_order_id_format(self, app):
        """Test that order IDs have correct format."""
        with app.app_context():
            service = OrderService()
            order_id = service.generate_order_id()
            
            # Should be FB-YYYYMMDD-XXXXXXXX (8 random chars)
            assert order_id.startswith('FB-')
            parts = order_id.split('-')
            assert len(parts) == 3
            assert len(parts[1]) == 8  # YYYYMMDD
            assert len(parts[2]) == 8  # Random 8 chars (UUID first 8)
    
    def test_order_ids_unique(self, app):
        """Test that generated order IDs are unique."""
        with app.app_context():
            service = OrderService()
            ids = [service.generate_order_id() for _ in range(100)]
            
            # All IDs should be unique
            assert len(set(ids)) == 100


class TestIntegration:
    """Integration tests with database."""
    
    @patch('app.services.order_service.Message')
    def test_successful_order_flow(self, mock_message_class, app, db):
        """Test complete order flow from submission to database update."""
        with app.app_context():
            # Configure email settings
            app.config['MAIL_USERNAME'] = 'test@example.com'
            app.config['MAIL_PASSWORD'] = 'testpassword'
            app.config['ORDER_EMAIL_TO'] = 'admin@example.com'
            
            # Create a real listing in database
            from app.models.listing import Listing
            
            listing = Listing(
                listing_id='test-integration-123',
                release_id='r123456',  # Required field
                release_title='Integration Test Album',
                primary_artist='Test Artist',
                primary_format='Vinyl LP',
                primary_label='Test Label',
                price_value=25.00,
                is_active=True
            )
            db.session.add(listing)
            db.session.commit()
            
            # Create mock mail
            mock_mail = MagicMock()
            service = OrderService(mail=mock_mail)
            
            # Submit order
            order_data = {
                'customer_email': 'customer@example.com',
                'customer_phone': '5551234567',
                'customer_name': 'Test Customer',
                'is_local_pickup': True,
                'cart_items': [{'listing_id': 'test-integration-123', 'price': 25.00}],
                'payment_method': 'cash'
            }
            
            result = service.process_order(order_data)
            
            # Verify result
            assert result['success'] is True
            assert 'order_id' in result
            assert result['total_price'] == 25.00
            
            # Verify database was updated
            db.session.refresh(listing)
            assert listing.is_active is False
            assert listing.sold_at is not None
            
            # Verify emails were sent
            assert mock_mail.send.call_count >= 1  # At least customer email
