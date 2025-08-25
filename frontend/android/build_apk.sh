#!/bin/bash

# CardVault APK Build Script
echo "🚀 Building CardVault APK..."

# Set Android environment
export ANDROID_HOME=${ANDROID_HOME:-"/opt/android-sdk"}
export PATH=$PATH:$ANDROID_HOME/platform-tools:$ANDROID_HOME/cmdline-tools/latest/bin

# Check if Android SDK is available
if [ ! -d "$ANDROID_HOME" ]; then
    echo "❌ Android SDK not found at $ANDROID_HOME"
    echo "Please install Android SDK and set ANDROID_HOME"
    exit 1
fi

# Check Java version
java_version=$(java -version 2>&1 | head -n 1 | cut -d'"' -f2 | cut -d'.' -f1)
if [ "$java_version" != "17" ]; then
    echo "⚠️  Warning: Java $java_version detected. Java 17 recommended."
fi

# Clean and build
echo "🧹 Cleaning previous builds..."
./gradlew clean

echo "🔨 Building debug APK..."
./gradlew assembleDebug

# Check if build was successful
apk_path="app/build/outputs/apk/debug/app-debug.apk"
if [ -f "$apk_path" ]; then
    echo "✅ SUCCESS! APK generated at:"
    echo "   $(pwd)/$apk_path"
    echo ""
    echo "📱 App Details:"
    echo "   Name: CardVault"
    echo "   Package: com.cardvault.app"
    echo "   Version: 1.0"
    echo ""
    echo "🎉 Your Trading Card Collection Manager APK is ready!"
else
    echo "❌ Build failed. Check the error messages above."
    echo "💡 Try running with --stacktrace for more details:"
    echo "   ./gradlew assembleDebug --stacktrace"
    exit 1
fi