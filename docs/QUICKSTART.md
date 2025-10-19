# 🚀 Quick Start Guide

## 10-Minute Setup (with Email Orders)

### Step 1: Get Your Discogs Token

1. Go to https://www.discogs.com/settings/developers
2. Click "Generate new token"
3. Copy the token

### Step 2: Set Up Gmail for Order Emails (NEW!)

**Required for order functionality:**

1. **Enable 2FA on Gmail**: https://myaccount.google.com/security
2. **Create App Password**: https://myaccount.google.com/apppasswords
   - Select "Mail" as the app
   - Select your device
   - Copy the 16-character password (format: `xxxxxxxxxxxxxxxx`)
3. Save this password - you'll add it to `.env` in Step 4

**Why?** This allows the app to send order confirmation emails to customers and notifications to you.

### Step 3: Install Dependencies

```bash
cd freakinbeats-web-poc
pip3 install -r requirements.txt
```

### Step 4: Configure Environment

Create a `.env` file (copy from `.env.example`):

```bash
cp .env.example .env
```

**Edit `.env` with your credentials:**

```bash
# Required: Discogs API
DISCOGS_TOKEN="your_discogs_token_here"
DISCOGS_SELLER_USERNAME="freakin_beats"

# Required: Email for Orders
MAIL_USERNAME="your-email@gmail.com"
MAIL_APP_PASSWORD="xxxx-xxxx-xxxx-xxxx"  # From Step 2
ORDER_EMAIL_TO="orders@yourdomain.com"    # Where order notifications go

# Required: Admin Access
ADMIN_PASSPHRASE="your-secure-phrase"
SECRET_KEY="your-random-secret-key"

# Optional: AI Features
GEMINI_API_KEY="your_gemini_key"  # For AI label overviews
ENABLE_AI_OVERVIEWS=true
```

**Or use environment variables:**

```bash
export DISCOGS_TOKEN="your_token_here"
export DISCOGS_SELLER_USERNAME="your_seller_username"
export MAIL_USERNAME="your-email@gmail.com"
export MAIL_APP_PASSWORD="xxxx-xxxx-xxxx-xxxx"
export ORDER_EMAIL_TO="orders@yourdomain.com"
export ADMIN_PASSPHRASE="your-secure-phrase"
```

### Step 5: Start the Application

```bash
python3 run.py
```

Or use the start script (validates configuration):

```bash
./start_server.sh
```

The start script will check that all required environment variables are set and warn you if anything is missing.

### Step 6: Access the Application

Open your browser to:
```
http://localhost:3000
```

### Step 7: Test Email Orders (NEW!)

1. Add an item to cart
2. Go to checkout
3. Fill out the form (name, email, phone, payment method)
4. Submit order
5. Check your email for confirmation!

## What Happens on Startup?

1. ✅ Validates email configuration (new!)
2. ✅ Creates database tables (if needed)
3. ✅ Performs initial sync with Discogs API
4. ✅ Schedules hourly sync jobs
5. ✅ Starts web server on port 3000

## First Run Example

```bash
$ export DISCOGS_TOKEN="your_token"
$ export DISCOGS_SELLER_USERNAME="freakin_beats"
$ python3 run.py

[INFO] Database tables created
[INFO] Scheduler started. Sync interval: 1 hour(s)
[INFO] Running initial Discogs sync...
[INFO] Starting sync for seller: freakin_beats
[DEBUG] Fetching page 1...
[DEBUG] Page 1: 100 listings (Total: 100)
[DEBUG] Fetching page 2...
[DEBUG] Page 2: 100 listings (Total: 200)
...
[INFO] Total listings fetched: 538
[INFO] Sync completed: 538 added, 0 updated, 0 removed
[INFO] Initial sync completed: {'added': 538, 'updated': 0, 'removed': 0, 'total': 538}
 * Running on http://127.0.0.1:3000
```

## Migrating Existing CSV Data

If you already have CSV data in the `ingest/` directory:

```bash
python3 migrate_csv_to_db.py
```

This will import all CSV data into the database.

## Verifying the Setup

### Check the API

```bash
# Get all listings
curl http://localhost:3000/api/data

# Get statistics
curl http://localhost:3000/api/stats

# Search for an artist
curl "http://localhost:3000/api/search?artist=beatles"
```

### Check the Database

```bash
# View database file
ls -lh freakinbeats.db

# Query database
sqlite3 freakinbeats.db "SELECT COUNT(*) FROM listings;"
```

### Test Email Orders

```bash
# Run manual email test script
python3 utils/test_order_email.py

# This will:
# 1. Verify email configuration
# 2. Send test customer confirmation
# 3. Test admin warning email
```

## Common Issues

### Issue: "MAIL_USERNAME not set"

**Solution**: Set up Gmail App Password (see Step 2):
```bash
export MAIL_USERNAME="your-email@gmail.com"
export MAIL_APP_PASSWORD="xxxx-xxxx-xxxx-xxxx"
export ORDER_EMAIL_TO="orders@yourdomain.com"
```

Or add to `.env` file.

### Issue: "Email sending failed"

**Possible causes**:
1. Invalid Gmail App Password (must be 16 characters)
2. 2FA not enabled on Gmail account
3. Using regular password instead of App Password
4. Network/firewall blocking port 587

**Solution**: 
- Verify 2FA is enabled: https://myaccount.google.com/security
- Create new App Password: https://myaccount.google.com/apppasswords
- Check firewall settings

### Issue: "DISCOGS_TOKEN not set"

**Solution**: Make sure to export the environment variable:
```bash
export DISCOGS_TOKEN="your_actual_token"
```

### Issue: "No listings fetched from API"

**Possible causes**:
1. Invalid token
2. Wrong seller username
3. Seller has no listings
4. Network issues

**Solution**: Check your token and username at Discogs settings.

### Issue: Port 3000 already in use

**Solution**: Stop any existing server:
```bash
lsof -ti:3000 | xargs kill -9
```

Or change the port in `config.py`:
```python
PORT = 3001
```

## Next Steps

### Immediate Actions
- 🛒 **Test the checkout flow** - Add items to cart and submit a test order
- 📧 **Verify emails** - Check that confirmation emails are being sent
- 👨‍💼 **Access admin panel** - Go to `/admin` and enter your passphrase
- 🤖 **Enable AI features** - Add `GEMINI_API_KEY` for label overviews

### Learn More
- 📖 Read `README.md` - Complete feature overview and API reference
- 🏗️ Read `MIGRATION_ARCHITECTURE.md` - Technical architecture details
- 📧 Read `docs/EMAIL_ORDER_SYSTEM_COMPLETE.md` - Email order system documentation
- 🎯 Read `docs/WEEK_1_WORKFLOW.md` - Production launch roadmap
- 🔧 Read `docs/NEXT_SESSION_GUIDE.md` - Current status and next steps

### Advanced Setup
- 🔐 **Set up admin authentication** - Configure `ADMIN_PASSPHRASE`
- 🤖 **Enable AI overviews** - Get Gemini API key from https://ai.google.dev/
- 📊 **View access logs** - Check `/admin` for request statistics
- 🔄 **Manual Discogs sync** - Run `python3 utils/sync_discogs.py`

## Testing Email Orders

Test the email system manually:

```bash
# Run interactive test script
python3 utils/test_order_email.py

# This will:
# 1. Verify email configuration
# 2. Send test customer confirmation email
# 3. Test admin warning email
```

Or test through the UI:
1. Add item to cart
2. Go to `/checkout`
3. Fill out form with your email
4. Submit order
5. Check your inbox for confirmation email

## Stopping the Server

Press `Ctrl+C` in the terminal where the server is running.

The scheduler will automatically shut down gracefully.

## Troubleshooting

Enable debug logging:

```bash
export FLASK_DEBUG=true
python3 run.py
```

Check the console output for detailed information about:
- Database operations
- API requests
- Sync statistics
- Email sending status
- Error messages

**Common troubleshooting tips:**
- Check `.env` file has all required variables
- Verify Gmail App Password is correct (16 characters)
- Ensure 2FA is enabled on Gmail account
- Check firewall isn't blocking port 587 (SMTP) or 3000 (web server)
- Look for error messages in the console output

## Support

For detailed information, see:
- `README.md` - Project overview and features
- `MIGRATION_ARCHITECTURE.md` - Technical documentation
- `docs/EMAIL_ORDER_SYSTEM_COMPLETE.md` - Email system details
- `docs/NEXT_SESSION_GUIDE.md` - Current status
- Discogs API docs: https://www.discogs.com/developers

**Need help with email setup?** See `docs/EMAIL_TESTING_GUIDE.md`

For detailed information, see:
- `README.md` - Project overview
- `MIGRATION_ARCHITECTURE.md` - Technical documentation
- Discogs API docs: https://www.discogs.com/developers

