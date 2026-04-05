#!/bin/bash
# Mnemos Autonomous Recovery Script
# Usage: ./recover.sh [service_name]

SERVICE=$1
echo "🔧 Mnemos SRE: Attempting recovery of $SERVICE..."

# 1. Check if service is actually down
is_down() {
    if [ "$1" = "clickhouse" ]; then
        ! curl -s http://localhost:18090/ping > /dev/null
    elif [ "$1" = "nats" ]; then
        ! nc -zv localhost 18020 > /dev/null 2>&1
    else
        ! systemctl is-active $1 > /dev/null
    fi
}

if is_down $SERVICE; then
    echo "   Confirmed: $SERVICE is down."
    echo "x" | sudo -S systemctl restart ${SERVICE}-server 2>/dev/null || \
    echo "x" | sudo -S systemctl restart ${SERVICE} 2>/dev/null
    
    sleep 5
    
    if is_down $SERVICE; then
        echo "❌ FAILED: Recovery of $SERVICE was unsuccessful."
        exit 1
    else
        echo "✅ SUCCESS: $SERVICE has been recovered."
        exit 0
    fi
else
    echo "✅ $SERVICE is already healthy. No action needed."
    exit 0
fi
