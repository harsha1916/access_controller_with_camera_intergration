#!/usr/bin/env python3
"""
RFID Access Control System - Logo Setup Script
This script helps you add your custom logo files to the system.
"""

import os
import shutil
import sys

def main():
    print("🔐 RFID Access Control System - Logo Setup")
    print("=" * 50)
    
    # Check if static/images directory exists
    images_dir = "static/images"
    if not os.path.exists(images_dir):
        os.makedirs(images_dir)
        print(f"✅ Created directory: {images_dir}")
    
    print("\n📁 Logo files should be placed in: static/images/")
    print("\n📋 Required logo files:")
    print("1. logo.png (or .jpg, .svg) - Main header logo (80x80px recommended)")
    print("2. login-logo.png (or .jpg, .svg) - Login page logo (100x100px recommended)")
    print("3. favicon.ico (or favicon.png) - Browser tab icon (32x32px recommended)")
    
    print("\n🎨 Logo specifications:")
    print("- Format: PNG, JPG, or SVG (SVG recommended for best quality)")
    print("- Background: Transparent or white background")
    print("- Colors: Should work well on dark backgrounds")
    print("- Style: Professional, clean, and recognizable")
    
    print(f"\n📂 Current directory contents ({images_dir}/):")
    if os.path.exists(images_dir):
        files = os.listdir(images_dir)
        if files:
            for file in files:
                print(f"  - {file}")
        else:
            print("  (No files found)")
    
    print("\n💡 Instructions:")
    print("1. Prepare your logo files with the recommended sizes")
    print("2. Copy them to the static/images/ directory")
    print("3. Restart the RFID access control system")
    print("4. The web interface will automatically use your logos")
    
    print("\n⚠️  Note: If logo files are not found, the system will fall back to emoji logos")
    
    # Check for common logo files
    common_logos = ['logo.png', 'logo.jpg', 'logo.svg', 'login-logo.png', 'login-logo.jpg', 'login-logo.svg', 'favicon.ico', 'favicon.png']
    found_logos = []
    
    for logo in common_logos:
        if os.path.exists(os.path.join(images_dir, logo)):
            found_logos.append(logo)
    
    if found_logos:
        print(f"\n✅ Found logo files: {', '.join(found_logos)}")
        print("Your logos will be used in the web interface!")
    else:
        print("\n❌ No logo files found. The system will use emoji logos.")
    
    print("\n🚀 To restart the system after adding logos:")
    print("  sudo systemctl restart rfid-access-control")

if __name__ == "__main__":
    main()
