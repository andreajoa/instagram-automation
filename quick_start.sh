#!/bin/bash

echo "======================================"
echo "Instagram DM Bot - Quick Start"
echo "======================================"
echo ""
echo "1. Instalando dependencias..."
python3 -m pip install -q instagrapi python-dotenv requests

echo ""
echo "2. Executando bot..."
python3 instagram_dm_sender.py
