#!/bin/bash

# Instagram Automation Launcher
# Quick access to all scripts

echo ""
echo "=========================================="
echo "🤖 INSTAGRAM AUTOMATION - @vastarastore"
echo "=========================================="
echo ""

PS3="Select an option: "
options=(
    "🔑 Get Access Token (Web Interface)"
    "✅ Verify Setup"
    "🚀 Start Engagement Bot (Auto DM/Like/Comment)"
    "📊 Start Webhook Bot (DM Only)"
    "📖 View Setup Guide"
    "📚 View Full Documentation"
    "❌ Exit"
)

select opt in "${options[@]}"
do
    case $opt in
        "🔑 Get Access Token (Web Interface)")
            echo ""
            echo "Starting token generator..."
            echo "Open http://localhost:8000 in your browser"
            echo ""
            python3 get_token.py
            ;;
        "✅ Verify Setup")
            echo ""
            echo "Verifying Instagram connection..."
            echo ""
            python3 setup_instagram.py
            ;;
        "🚀 Start Engagement Bot (Auto DM/Like/Comment)")
            echo ""
            echo "Starting engagement automation..."
            echo "Press Ctrl+C to stop"
            echo ""
            python3 instagram_engagement.py
            ;;
        "📊 Start Webhook Bot (DM Only)")
            echo ""
            echo "Starting webhook bot..."
            echo "Press Ctrl+C to stop"
            echo ""
            python3 automation.py
            ;;
        "📖 View Setup Guide")
            echo ""
            cat TOKEN_SETUP_GUIDE.md | less
            ;;
        "📚 View Full Documentation")
            echo ""
            cat README_AUTOMATION.md | less
            ;;
        "❌ Exit")
            echo ""
            echo "👋 Goodbye!"
            echo ""
            break
            ;;
        *) 
            echo ""
            echo "❌ Invalid option $REPLY"
            echo ""
            ;;
    esac
done
