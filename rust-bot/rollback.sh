#!/bin/bash
set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

echo -e "${YELLOW}⏪ Rolling back to Python bot...${NC}"
echo ""

# Stop Rust bot
echo -e "${YELLOW}🛑 Stopping Rust bot...${NC}"
sudo systemctl stop valtarobot-rust.service

# Start Python bot
echo -e "${YELLOW}🚀 Starting Python bot...${NC}"
sudo systemctl start valtarobot.service

# Wait for startup
sleep 2

# Check status
echo ""
echo -e "${YELLOW}📊 Python bot status:${NC}"
sudo systemctl status valtarobot.service --no-pager || true

echo ""
echo -e "${GREEN}✅ Rollback complete!${NC}"
echo ""
echo "Python bot is now running"
echo "Monitor with: sudo journalctl -u valtarobot.service -f"
