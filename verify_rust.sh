#!/bin/bash
# Quick verification script for Rust implementation

echo "🦀 ValTarobot Rust Implementation Verification"
echo "=============================================="
echo ""

# Check Rust installation
echo "📦 Checking Rust installation..."
if command -v cargo &> /dev/null; then
    echo "✅ Rust is installed: $(rustc --version)"
else
    echo "❌ Rust is not installed"
    echo "   Install with: curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh"
    exit 1
fi
echo ""

# Check required files
echo "📁 Checking Rust source files..."
REQUIRED_FILES=(
    "Cargo.toml"
    "valtarobot/Cargo.toml"
    "valtarobot/src/main.rs"
    "valtarobot/src/lib.rs"
    "valtarobot/src/config.rs"
    "valtarobot/src/models.rs"
    "valtarobot/src/database.rs"
    "valtarobot/src/bot.rs"
    "valtarobot/src/web.rs"
    "valtarobot/src/services/mod.rs"
    "valtarobot/src/services/openai.rs"
    "valtarobot/src/services/s3.rs"
)

MISSING=0
for file in "${REQUIRED_FILES[@]}"; do
    if [ -f "$file" ]; then
        echo "✅ $file"
    else
        echo "❌ $file (MISSING)"
        MISSING=$((MISSING + 1))
    fi
done

if [ $MISSING -gt 0 ]; then
    echo ""
    echo "❌ $MISSING required files are missing!"
    exit 1
fi
echo ""

# Check deployment files
echo "🚀 Checking deployment files..."
DEPLOYMENT_FILES=(
    "Dockerfile.rust"
    "valtarobot.service"
    "build_and_install.sh"
)

for file in "${DEPLOYMENT_FILES[@]}"; do
    if [ -f "$file" ]; then
        echo "✅ $file"
    else
        echo "⚠️  $file (MISSING - optional)"
    fi
done
echo ""

# Check documentation
echo "📚 Checking documentation..."
DOC_FILES=(
    "RUST_MIGRATION.md"
    "README.RUST.md"
    "RUST_FILES_SUMMARY.md"
)

for file in "${DOC_FILES[@]}"; do
    if [ -f "$file" ]; then
        echo "✅ $file"
    else
        echo "⚠️  $file (MISSING)"
    fi
done
echo ""

# Check environment
echo "⚙️  Checking environment..."
if [ -f ".env" ]; then
    echo "✅ .env file exists"
    
    # Check critical env vars
    if grep -q "TELEGRAM_TOKEN" .env; then
        echo "✅ TELEGRAM_TOKEN is set"
    else
        echo "⚠️  TELEGRAM_TOKEN not found in .env"
    fi
    
    if grep -q "DATABASE_URL" .env; then
        echo "✅ DATABASE_URL is set"
    else
        echo "⚠️  DATABASE_URL not found in .env"
    fi
else
    echo "⚠️  .env file not found (create from .env.example)"
fi
echo ""

# Try to build
echo "🔨 Testing build (this may take a while)..."
if cargo check --manifest-path valtarobot/Cargo.toml 2>/dev/null; then
    echo "✅ Rust code compiles successfully!"
else
    echo "⚠️  Build check failed (run 'cargo check' for details)"
fi
echo ""

# Summary
echo "=============================================="
echo "✨ Verification Summary"
echo "=============================================="
echo ""
echo "If all checks passed, you can:"
echo "1. Build: cargo build --release"
echo "2. Run: ./target/release/valtarobot"
echo "3. Or use: ./build_and_install.sh"
echo ""
echo "For detailed instructions, see:"
echo "- README.RUST.md (quick start)"
echo "- RUST_MIGRATION.md (full guide)"
echo ""
