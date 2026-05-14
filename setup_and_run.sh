#!/bin/bash

# Setup script for Level 1 Agents Guide
# This script helps set up and run the agents

echo "=================================="
echo "Level 1 Agents - Setup & Run Guide"
echo "=================================="
echo ""

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found"
    echo ""
    echo "To run the agents, create a .env file:"
    echo ""
    echo "1. Copy the template:"
    echo "   cp .env.example .env"
    echo ""
    echo "2. Edit .env and add your API key:"
    echo "   ANTHROPIC_API_KEY=sk-ant-..."
    echo ""
    echo "Get your API key from: https://console.anthropic.com/account/keys"
    echo ""
    exit 1
else
    echo "✓ .env file found"
    echo ""
fi

# Check Python installation
echo "Checking Python installation..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed"
    exit 1
else
    echo "✓ Python 3 found: $(python3 --version)"
fi

echo ""

# Install dependencies
echo "Installing dependencies..."
python3 -m pip install -q -r requirements.txt > /dev/null 2>&1

if [ $? -eq 0 ]; then
    echo "✓ Dependencies installed"
else
    echo "❌ Failed to install dependencies"
    echo "Try: python3 -m pip install -r requirements.txt"
    exit 1
fi

echo ""
echo "=================================="
echo "Running Agent 1: Time Calculator"
echo "=================================="
echo ""

python3 agent1_time_calculator.py

echo ""
echo "=================================="
echo "Running Agent 2: File Assistant"
echo "=================================="
echo ""

python3 agent2_file_assistant.py

echo ""
echo "=================================="
echo "✓ All agents completed successfully!"
echo "=================================="
