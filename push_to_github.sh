#!/bin/bash
cd ~/Desktop/instagram-automation
git init
git add .
git commit -m "Initial commit - Smart Agent Bot"
git remote add origin https://github.com/andreajoa/Smart-Agent.git
git branch -M main
git push -u origin main --force
echo Done!

