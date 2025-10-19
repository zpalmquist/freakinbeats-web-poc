#!/bin/bash
# Quick start script for Freakinbeats Web Application

echo "======================================"
echo "🎵 Freakinbeats Server Startup"
echo "======================================"
echo ""

# Track if any warnings occurred
WARNINGS=0

# Check DISCOGS_TOKEN
if [ -z "$DISCOGS_TOKEN" ]; then
    echo "⚠️  WARNING: DISCOGS_TOKEN environment variable not set!"
    echo "   Auto-sync will be disabled."
    echo "   Get token from: https://www.discogs.com/settings/developers"
    echo ""
    WARNINGS=$((WARNINGS + 1))
else
    echo "✅ DISCOGS_TOKEN is set"
    echo "   Seller: ${DISCOGS_SELLER_USERNAME:-freakin_beats}"
    echo ""
fi

# Check Email Configuration
if [ -z "$MAIL_USERNAME" ]; then
    echo "⚠️  WARNING: MAIL_USERNAME environment variable not set!"
    echo "   Order confirmation emails will be disabled."
    echo ""
    WARNINGS=$((WARNINGS + 1))
else
    echo "✅ MAIL_USERNAME is set: $MAIL_USERNAME"
fi

if [ -z "$MAIL_APP_PASSWORD" ]; then
    echo "⚠️  WARNING: MAIL_APP_PASSWORD environment variable not set!"
    echo "   Order confirmation emails will be disabled."
    echo "   Generate Gmail App Password: https://myaccount.google.com/security"
    echo ""
    WARNINGS=$((WARNINGS + 1))
else
    echo "✅ MAIL_APP_PASSWORD is set"
fi

if [ -z "$ORDER_EMAIL_TO" ]; then
    if [ -z "$MAIL_USERNAME" ]; then
        echo "⚠️  WARNING: ORDER_EMAIL_TO environment variable not set!"
        echo "   Admin notifications will be disabled."
        echo ""
        WARNINGS=$((WARNINGS + 1))
    else
        echo "ℹ️  ORDER_EMAIL_TO not set, defaulting to MAIL_USERNAME"
    fi
else
    echo "✅ ORDER_EMAIL_TO is set: $ORDER_EMAIL_TO"
fi

# Check Admin Passphrase
if [ -z "$ADMIN_PASSPHRASE" ]; then
    echo "⚠️  WARNING: ADMIN_PASSPHRASE environment variable not set!"
    echo "   Admin panel will be inaccessible."
    echo "   Set in .env: ADMIN_PASSPHRASE='your-secure-phrase'"
    echo ""
    WARNINGS=$((WARNINGS + 1))
else
    echo "✅ ADMIN_PASSPHRASE is set"
fi

# Check Secret Key
if [ "$SECRET_KEY" == "dev-secret-key-change-in-production" ] || [ -z "$SECRET_KEY" ]; then
    echo "⚠️  WARNING: SECRET_KEY is using default/missing value!"
    echo "   This is INSECURE for production."
    echo "   Set in .env: SECRET_KEY='random-secure-string'"
    echo ""
    WARNINGS=$((WARNINGS + 1))
else
    echo "✅ SECRET_KEY is set"
fi

echo ""

# Summary
if [ $WARNINGS -gt 0 ]; then
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "⚠️  $WARNINGS configuration warning(s) detected"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    echo "The server will start with limited functionality."
    echo "Update your .env file to enable all features."
    echo ""
    read -p "Press Enter to continue anyway, or Ctrl+C to cancel..."
    echo ""
else
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "✅ All configuration checks passed!"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
fi

# Kill any existing server processes
echo "🔍 Checking for existing server processes..."
pkill -f "python.*run.py" 2>/dev/null || true
lsof -ti:3000 | xargs kill -9 2>/dev/null || true

# Wait a moment
sleep 1

# Start the server
echo ""
echo "🚀 Starting Freakinbeats server..."
echo "======================================"
echo ""
python3 run.py

# When stopped
trap ctrl_c INT

function ctrl_c() {
    echo ""
    echo "🛑 Stopping server..."
    pkill -f "python.*run.py" 2>/dev/null || true
    exit 0
}
