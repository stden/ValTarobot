#!/bin/bash
set -e

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}🚀 Deploying ValTarobot Rust Bot${NC}"
echo ""

# Check we're in the right directory
if [ ! -f "Cargo.toml" ]; then
    echo -e "${RED}Error: Must run from rust-bot directory${NC}"
    exit 1
fi

# Build release binary
echo -e "${YELLOW}📦 Building release binary...${NC}"
cargo build --release

# Check build succeeded
if [ ! -f "target/release/valtarobot" ]; then
    echo -e "${RED}Error: Build failed${NC}"
    exit 1
fi

# Strip binary to reduce size
echo -e "${YELLOW}🔧 Stripping debug symbols...${NC}"
strip target/release/valtarobot || true

# Show binary size
BINARY_SIZE=$(du -h target/release/valtarobot | cut -f1)
echo -e "${GREEN}✅ Binary built: ${BINARY_SIZE}${NC}"

# Run tests
echo -e "${YELLOW}🧪 Running tests...${NC}"
cargo test --release || {
    echo -e "${YELLOW}⚠️  Tests failed, but continuing deployment${NC}"
}

# Copy binary
echo -e "${YELLOW}📋 Installing binary...${NC}"
sudo cp target/release/valtarobot /usr/local/bin/valtarobot
sudo chmod +x /usr/local/bin/valtarobot

# Verify binary
/usr/local/bin/valtarobot --version 2>/dev/null || echo "Version check skipped"

# Check if .env exists
if [ ! -f ".env" ]; then
    echo -e "${RED}Error: .env file not found${NC}"
    echo "Please create .env file with required variables"
    exit 1
fi

# Install systemd service if not exists
if [ ! -f "/etc/systemd/system/valtarobot-rust.service" ]; then
    echo -e "${YELLOW}📝 Installing systemd service...${NC}"
    sudo cp valtarobot-rust.service /etc/systemd/system/
    sudo systemctl daemon-reload
fi

# Ask before stopping old bot
echo ""
echo -e "${YELLOW}⚠️  This will stop the Python bot and start the Rust bot${NC}"
read -p "Continue? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "Deployment cancelled"
    exit 0
fi

# Stop Python bot
echo -e "${YELLOW}🛑 Stopping Python bot...${NC}"
sudo systemctl stop valtarobot.service 2>/dev/null || echo "Python bot not running"

# Start Rust bot
echo -e "${YELLOW}🚀 Starting Rust bot...${NC}"
sudo systemctl enable valtarobot-rust.service
sudo systemctl restart valtarobot-rust.service

# Wait for startup
sleep 3

# Check status
echo ""
echo -e "${YELLOW}📊 Bot status:${NC}"
sudo systemctl status valtarobot-rust.service --no-pager || true

echo ""
echo -e "${GREEN}✅ Deployment complete!${NC}"
echo ""
echo "Monitor logs with:"
echo "  sudo journalctl -u valtarobot-rust.service -f"
echo ""
echo "Check status with:"
echo "  sudo systemctl status valtarobot-rust.service"
echo ""
echo "Rollback with:"
echo "  bash rollback.sh"
