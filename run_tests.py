#!/usr/bin/env python3
"""
RFID Access Control System - Test Runner
This script runs both basic simulation tests and hardware failure tests.
"""

import os
import sys
import subprocess
import argparse
from datetime import datetime

def load_env_config():
    """Load configuration from .env file"""
    config = {}
    if os.path.exists('.env'):
        with open('.env', 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    config[key] = value
    return config

def run_test_script(script_name, args):
    """Run a test script with given arguments"""
    print(f"\n🚀 Running {script_name}...")
    print("=" * 50)
    
    try:
        result = subprocess.run([sys.executable, script_name] + args, 
                              capture_output=False, text=True)
        return result.returncode == 0
    except Exception as e:
        print(f"❌ Error running {script_name}: {str(e)}")
        return False

def main():
    """Main test runner function"""
    parser = argparse.ArgumentParser(description="RFID Access Control System Test Runner")
    parser.add_argument("--url", default="http://localhost:5001", 
                       help="Base URL of the RFID system (default: http://localhost:5001)")
    parser.add_argument("--api-key", help="API key for testing (default: from .env)")
    parser.add_argument("--basic-only", action="store_true", 
                       help="Run only basic simulation tests")
    parser.add_argument("--hardware-only", action="store_true", 
                       help="Run only hardware failure tests")
    parser.add_argument("--skip-hardware", action="store_true", 
                       help="Skip hardware failure tests (useful for CI/CD)")
    
    args = parser.parse_args()
    
    # Load configuration from .env
    config = load_env_config()
    
    # Set API key
    api_key = args.api_key or config.get('API_KEY', 'your-secure-api-key-change-this-in-production')
    
    print("🔐 RFID Access Control System - Test Runner")
    print("=" * 60)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Target URL: {args.url}")
    print(f"API Key: {api_key[:10]}..." if len(api_key) > 10 else f"API Key: {api_key}")
    print()
    
    # Check if system is running
    print("🔍 Checking if RFID system is running...")
    try:
        import requests
        response = requests.get(f"{args.url}/status", timeout=5)
        if response.status_code == 200:
            print("✅ RFID system is running and accessible")
        else:
            print(f"⚠️  RFID system responded with HTTP {response.status_code}")
    except Exception as e:
        print(f"❌ Cannot connect to RFID system: {str(e)}")
        print("💡 Make sure the RFID system is running before running tests")
        return 1
    
    # Prepare common arguments
    common_args = ["--url", args.url, "--api-key", api_key]
    
    # Run basic simulation tests
    if not args.hardware_only:
        print("\n📋 Running Basic Simulation Tests...")
        success = run_test_script("test_simulation.py", common_args)
        if not success:
            print("❌ Basic simulation tests failed")
            if args.basic_only:
                return 1
    
    # Run hardware failure tests
    if not args.basic_only and not args.skip_hardware:
        print("\n📋 Running Hardware Failure Tests...")
        print("⚠️  Note: Hardware failure tests may require manual intervention")
        print("   Some tests will ask you to disconnect internet or restart services")
        
        response = input("\nDo you want to continue with hardware failure tests? (y/N): ")
        if response.lower() in ['y', 'yes']:
            success = run_test_script("test_hardware_simulation.py", common_args)
            if not success:
                print("❌ Hardware failure tests failed")
        else:
            print("⏭️  Skipping hardware failure tests")
    
    # Generate final summary
    print("\n" + "=" * 60)
    print("📊 TEST RUNNER SUMMARY")
    print("=" * 60)
    
    # Check for result files
    basic_results = os.path.exists("test_results.json")
    hardware_results = os.path.exists("hardware_test_results.json")
    
    if basic_results:
        print("✅ Basic simulation tests completed - see test_results.json")
    if hardware_results:
        print("✅ Hardware failure tests completed - see hardware_test_results.json")
    
    if not basic_results and not hardware_results:
        print("❌ No test results found")
        return 1
    
    print("\n🎉 Test execution completed!")
    print("📄 Check the result files for detailed test outcomes")
    
    return 0

if __name__ == "__main__":
    exit(main())
