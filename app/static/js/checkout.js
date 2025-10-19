class CheckoutPage {
    constructor() {
        this.cart = [];
        this.orderData = null;
        this.init();
    }

    init() {
        this.loadCartAndValidate();
        this.setupEventListeners();
    }

    setupEventListeners() {
        // Back to cart button
        document.getElementById('back-to-cart').addEventListener('click', () => {
            window.location.href = '/cart';
        });

        // Toggle shipping fields based on local pickup checkbox
        const localPickupCheckbox = document.getElementById('is-local-pickup');
        const shippingFields = document.getElementById('shipping-fields');
        
        localPickupCheckbox.addEventListener('change', (e) => {
            if (e.target.checked) {
                shippingFields.style.display = 'none';
                // Remove required attribute from shipping fields
                this.setShippingFieldsRequired(false);
            } else {
                shippingFields.style.display = 'block';
                // Add required attribute back to shipping fields
                this.setShippingFieldsRequired(true);
            }
        });

        // Form submission
        const form = document.getElementById('checkout-form');
        form.addEventListener('submit', (e) => {
            e.preventDefault();
            this.submitOrder();
        });
    }

    setShippingFieldsRequired(required) {
        const shippingInputs = [
            'shipping-address',
            'shipping-city',
            'shipping-state',
            'shipping-zip'
        ];
        
        shippingInputs.forEach(id => {
            const input = document.getElementById(id);
            if (input) {
                input.required = required;
            }
        });
    }

    async submitOrder() {
        const form = document.getElementById('checkout-form');
        
        // Let browser validate form first
        if (!form.checkValidity()) {
            form.reportValidity();
            return;
        }
        
        const submitBtn = document.getElementById('submit-order-btn');
        const originalBtnText = submitBtn.innerHTML;
        
        try {
            // Disable button and show loading state
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i data-lucide="loader" class="spinning"></i> Submitting...';
            lucide.createIcons();
            
            // Gather form data
            const formData = {
                customer_name: document.getElementById('customer-name').value,
                customer_email: document.getElementById('customer-email').value,
                customer_phone: document.getElementById('customer-phone').value,
                is_local_pickup: document.getElementById('is-local-pickup').checked,
                payment_method: document.getElementById('payment-method').value,
                notes: document.getElementById('notes').value,
                cart_items: this.cart.map(item => ({
                    listing_id: item.listing_id,
                    artist: item.artist,
                    title: item.title,
                    format: item.format,
                    price: item.price
                }))
            };
            
            // Add shipping fields if not local pickup
            if (!formData.is_local_pickup) {
                formData.shipping_address = document.getElementById('shipping-address').value;
                formData.shipping_city = document.getElementById('shipping-city').value;
                formData.shipping_state = document.getElementById('shipping-state').value;
                formData.shipping_zip = document.getElementById('shipping-zip').value;
            }
            
            // Submit order to backend
            const response = await fetch('/api/orders/submit', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(formData)
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || 'Failed to submit order');
            }

            // Success! Clear cart and show confirmation
            CartUtils.clearCart();
            this.showSuccessMessage(result.order_id, result.message);

        } catch (error) {
            console.error('Order submission error:', error);
            this.showError(error.message);
            
            // Re-enable button
            submitBtn.disabled = false;
            submitBtn.innerHTML = originalBtnText;
            lucide.createIcons();
        }
    }

    showSuccessMessage(orderId, message) {
        // Replace entire checkout content with success message
        const checkoutContent = document.getElementById('checkout-content');
        checkoutContent.innerHTML = `
            <div class="success-container">
                <div class="success-icon">
                    <i data-lucide="check-circle"></i>
                </div>
                <h2>Order Submitted Successfully!</h2>
                <div class="order-id">
                    <strong>Order ID:</strong> ${orderId}
                </div>
                <p class="success-message">${message}</p>
                <div class="next-steps">
                    <h3>What's Next?</h3>
                    <ol>
                        <li>Check your email for order confirmation</li>
                        <li>We'll contact you within 24 hours with payment instructions</li>
                        <li>Once payment is received, we'll ship your order</li>
                    </ol>
                </div>
                <div class="success-actions">
                    <a href="/" class="primary-btn">
                        <i data-lucide="home"></i>
                        Continue Shopping
                    </a>
                </div>
            </div>
        `;
        lucide.createIcons();
        
        // Scroll to top
        window.scrollTo({ top: 0, behavior: 'smooth' });
    }

    async loadCartAndValidate() {
        try {
            this.cart = CartUtils.getCart();
            
            if (this.cart.length === 0) {
                this.showEmptyCart();
                return;
            }

            // Validate cart with server
            const response = await fetch('/checkout/validate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    items: this.cart.map(item => ({
                        listing_id: item.listing_id,
                        quantity: item.quantity
                    }))
                })
            });

            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.error || 'Failed to validate cart');
            }

            this.orderData = await response.json();
            this.renderCheckout();

        } catch (error) {
            console.error('Checkout validation error:', error);
            this.showError(error.message);
        }
    }

    renderCheckout() {
        document.getElementById('loading').style.display = 'none';
        document.getElementById('checkout-content').style.display = 'block';
        
        this.renderOrderItems();
        this.renderOrderTotal();
    }

    renderOrderItems() {
        const container = document.getElementById('order-items');
        container.innerHTML = '';

        this.orderData.items.forEach(item => {
            const div = document.createElement('div');
            div.className = 'order-item';
            
            div.innerHTML = `
                <div class="order-item-info">
                    <div class="order-item-title">${item.title}</div>
                    <div class="order-item-artist">${item.artist}</div>
                    <div class="order-item-quantity">Qty: ${item.quantity}</div>
                </div>
                <div class="order-item-price">
                    ${CartUtils.formatPrice(item.item_total, item.currency)}
                </div>
            `;
            
            container.appendChild(div);
        });
    }

    renderOrderTotal() {
        const total = this.orderData.total;
        const currency = this.orderData.currency;
        const itemCount = this.orderData.items.reduce((sum, item) => sum + item.quantity, 0);
        
        document.getElementById('order-item-count').textContent = itemCount;
        document.getElementById('order-subtotal').textContent = CartUtils.formatPrice(total, currency);
        document.getElementById('order-total').textContent = CartUtils.formatPrice(total, currency);
    }

    showEmptyCart() {
        document.getElementById('loading').style.display = 'none';
        document.getElementById('empty-cart').style.display = 'block';
    }

    showError(message) {
        // Create a toast-style error notification
        const errorToast = document.createElement('div');
        errorToast.className = 'error-toast';
        errorToast.innerHTML = `
            <div class="error-toast-content">
                <i data-lucide="alert-circle"></i>
                <span>${message}</span>
            </div>
        `;
        document.body.appendChild(errorToast);
        lucide.createIcons();
        
        // Auto-remove after 5 seconds
        setTimeout(() => {
            errorToast.classList.add('fade-out');
            setTimeout(() => errorToast.remove(), 300);
        }, 5000);
    }

    showMessage(message, type = 'info') {
        // Simple alert for now - can be enhanced with toast notifications later
        alert(message);
    }
}

// Initialize checkout when page loads
let checkout;
document.addEventListener('DOMContentLoaded', () => {
    checkout = new CheckoutPage();
});