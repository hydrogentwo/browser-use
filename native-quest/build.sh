#!/bin/bash
# Build script for Browser-Use Quest Native
#
# Builds the Rust library and packages it into an APK for Meta Quest.

set -e

echo "🔨 Building Browser-Use Quest Native"
echo "===================================="

# Colors
GREEN='\033[0.32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check for required tools
check_tool() {
    if ! command -v $1 &> /dev/null; then
        echo -e "${RED}❌ $1 not found. Please install it.${NC}"
        exit 1
    fi
}

echo -e "${BLUE}📋 Checking required tools...${NC}"
check_tool cargo
check_tool rustup
check_tool adb

# Check for Android NDK
if [ -z "$ANDROID_NDK_HOME" ]; then
    echo -e "${RED}❌ ANDROID_NDK_HOME not set${NC}"
    echo "Please set ANDROID_NDK_HOME to your Android NDK installation"
    exit 1
fi

echo -e "${GREEN}✅ All required tools found${NC}"

# Add Android targets
echo -e "${BLUE}📦 Adding Rust Android targets...${NC}"
rustup target add aarch64-linux-android
rustup target add armv7-linux-androideabi

# Build for Quest (ARM64)
echo -e "${BLUE}🔨 Building for Quest (ARM64)...${NC}"
cargo build --release --target aarch64-linux-android

# Create APK structure
echo -e "${BLUE}📦 Creating APK structure...${NC}"
rm -rf build/apk
mkdir -p build/apk/lib/arm64-v8a
mkdir -p build/apk/assets

# Copy native library
cp target/aarch64-linux-android/release/libbrowser_use_quest.so build/apk/lib/arm64-v8a/

# Copy assets
cp config.json build/apk/assets/ 2>/dev/null || echo "No config.json found, using defaults"

# Copy manifest
cp AndroidManifest.xml build/apk/

# Create unaligned APK
echo -e "${BLUE}📦 Creating APK...${NC}"
cd build/apk
zip -r ../browser-use-quest-unaligned.apk ./*
cd ../..

# Align APK
echo -e "${BLUE}🔧 Aligning APK...${NC}"
zipalign -f -p 4 build/browser-use-quest-unaligned.apk build/browser-use-quest-aligned.apk

# Sign APK (debug key for development)
echo -e "${BLUE}✍️  Signing APK...${NC}"
if [ ! -f ~/.android/debug.keystore ]; then
    echo "Creating debug keystore..."
    keytool -genkey -v -keystore ~/.android/debug.keystore -alias androiddebugkey \
        -keyalg RSA -keysize 2048 -validity 10000 \
        -storepass android -keypass android \
        -dname "CN=Android Debug,O=Android,C=US"
fi

apksigner sign --ks ~/.android/debug.keystore --ks-pass pass:android \
    --key-pass pass:android --out build/browser-use-quest.apk \
    build/browser-use-quest-aligned.apk

echo -e "${GREEN}✅ Build complete!${NC}"
echo -e "${GREEN}📦 APK: build/browser-use-quest.apk${NC}"

# Optionally install to connected Quest
if adb devices | grep -q "device$"; then
    echo -e "${BLUE}📱 Quest device detected. Install? (y/n)${NC}"
    read -r response
    if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then
        echo -e "${BLUE}📲 Installing to Quest...${NC}"
        adb install -r build/browser-use-quest.apk
        echo -e "${GREEN}✅ Installed!${NC}"
        echo -e "${BLUE}💡 Launch 'Browser-Use Quest' from your Quest library${NC}"
    fi
else
    echo -e "${BLUE}💡 No Quest device detected. Connect via USB and run:${NC}"
    echo -e "   adb install -r build/browser-use-quest.apk"
fi

echo ""
echo -e "${GREEN}🎉 Build complete!${NC}"
