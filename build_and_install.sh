#!/bin/bash
set -e

echo "Building ValTarobot Rust version..."

# Build the Rust binary
cargo build --release

echo "Build complete! Binary location: target/release/valtarobot"

# Copy binary to /usr/local/bin if running as root
if [ "$EUID" -eq 0 ]; then
    echo "Installing binary to /usr/local/bin..."
    cp target/release/valtarobot /usr/local/bin/
    chmod +x /usr/local/bin/valtarobot
    echo "Binary installed to /usr/local/bin/valtarobot"
    
    # Install systemd service
    if [ -f "valtarobot.service" ]; then
        echo "Installing systemd service..."
        cp valtarobot.service /etc/systemd/system/
        systemctl daemon-reload
        echo "Systemd service installed. Enable with: systemctl enable valtarobot"
        echo "Start with: systemctl start valtarobot"
    fi
else
    echo "Run 'sudo ./build_and_install.sh' to install the binary system-wide"
fi

echo ""
echo "To run directly: ./target/release/valtarobot"
echo "Or: cargo run --release"
