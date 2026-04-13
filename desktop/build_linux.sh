#!/bin/bash
set -e

echo "=== Building Linux Desktop App ==="
echo ""

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
FRONTEND_DIST="$PROJECT_DIR/frontend/dist"
DESKTOP_DIR="$PROJECT_DIR/desktop"
OUTPUT_DIR="$DESKTOP_DIR/dist"

# Create output directory
mkdir -p "$OUTPUT_DIR"

echo "Step 1: Checking Python..."
if ! command -v python3 &> /dev/null; then
    echo "Python3 not found. Installing..."
    sudo apt-get update -qq
    sudo apt-get install -y -qq python3 python3-pip python3-venv
fi

echo "Step 2: Creating virtual environment..."
cd "$DESKTOP_DIR"
python3 -m venv .venv_linux
source .venv_linux/bin/activate

echo "Step 3: Installing dependencies..."
pip install -q pywebview pyinstaller

echo "Step 4: Installing system dependencies..."
sudo apt-get update -qq
sudo apt-get install -y -qq \
    python3-gi \
    python3-gi-cairo \
    gir1.2-gtk-3.0 \
    gir1.2-webkit2-4.1 \
    libgirepository1.0-dev \
    2>/dev/null || echo "Note: Some packages may already be installed"

echo "Step 5: Checking frontend..."
if [ ! -f "$FRONTEND_DIST/index.html" ]; then
    echo "ERROR: Frontend not built. Run 'npm run build' in frontend/ first."
    exit 1
fi

echo "Step 6: Building with PyInstaller..."
cd "$DESKTOP_DIR"
pyinstaller --onefile --noconsole --name="desktop-app-linux" --clean \
    --add-data "$FRONTEND_DIST:frontend/dist" \
    --hidden-import=webview \
    main_linux.py

echo ""
echo "=== Build Complete ==="
echo "Output: $OUTPUT_DIR/desktop-app-linux"
echo ""
echo "To run on Linux:"
echo "  chmod +x desktop/dist/desktop-app-linux"
echo "  ./desktop/dist/desktop-app-linux"
