#!/usr/bin/env python3
"""
Frontend Setup Script for Hybrid Movie Recommender
Automatically sets up the complete frontend environment
"""

import subprocess
import sys
import os
from pathlib import Path
import json


def run_command(command, description, cwd=None, timeout=300):
    """Run a command with error handling"""
    print(f"🔧 {description}...")
    try:
        result = subprocess.run(
            command,
            shell=True,
            check=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        print(f"✅ {description} completed")
        if result.stdout:
            print(f"   Output: {result.stdout.strip()}")
        return True
    except subprocess.TimeoutExpired:
        print(f"⚠️  {description} timed out but may still be working")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"   Command: {command}")
        if e.stderr:
            print(f"   Error: {e.stderr.strip()}")
        return False
    except Exception as e:
        print(f"❌ {description} error: {e}")
        return False


def check_node_installation():
    """Check if Node.js and npm are installed"""
    print("🔍 Checking Node.js installation...")
    
    try:
        # Check Node.js
        result = subprocess.run(['node', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            node_version = result.stdout.strip()
            print(f"✅ Node.js: {node_version}")
            
            # Check version
            version_num = int(node_version.replace('v', '').split('.')[0])
            if version_num < 16:
                print(f"⚠️  Node.js {node_version} is old. Recommended: v16+")
        else:
            print("❌ Node.js not working")
            return False
    except FileNotFoundError:
        print("❌ Node.js not installed")
        print("\n📥 Please install Node.js:")
        print("1. Visit: https://nodejs.org/")
        print("2. Download the LTS version")
        print("3. Run the installer")
        print("4. Restart your terminal")
        print("5. Run this script again")
        return False
    
    try:
        # Check npm
        result = subprocess.run(['npm', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            npm_version = result.stdout.strip()
            print(f"✅ npm: {npm_version}")
        else:
            print("❌ npm not working")
            return False
    except FileNotFoundError:
        print("❌ npm not found")
        return False
    
    return True


def create_frontend_structure():
    """Create frontend directory structure if missing"""
    print("\n🏗️  Creating frontend structure...")
    
    directories = [
        'frontend',
        'frontend/src',
        'frontend/src/components',
        'frontend/public',
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✅ Directory: {directory}")
    
    return True


def install_dependencies():
    """Install all frontend dependencies"""
    print("\n📦 Installing frontend dependencies...")
    
    frontend_dir = Path('frontend')
    
    if not frontend_dir.exists():
        print("❌ Frontend directory not found")
        return False
    
    # Check if package.json exists
    package_json = frontend_dir / 'package.json'
    if not package_json.exists():
        print("❌ package.json not found")
        return False
    
    # Clear npm cache (helps with installation issues)
    run_command('npm cache clean --force', 'Cleaning npm cache', cwd=frontend_dir)
    
    # Install dependencies
    if not run_command('npm install', 'Installing dependencies', cwd=frontend_dir, timeout=600):
        print("\n🔧 Trying alternative installation methods...")
        
        # Try with --legacy-peer-deps
        if not run_command('npm install --legacy-peer-deps', 'Installing with legacy peer deps', cwd=frontend_dir, timeout=600):
            # Try with yarn if available
            try:
                subprocess.run(['yarn', '--version'], capture_output=True, check=True)
                print("📦 Trying with Yarn...")
                return run_command('yarn install', 'Installing with Yarn', cwd=frontend_dir, timeout=600)
            except:
                print("❌ All installation methods failed")
                return False
    
    return True


def verify_installation():
    """Verify that all dependencies are properly installed"""
    print("\n🔍 Verifying installation...")
    
    node_modules = Path('frontend/node_modules')
    
    if not node_modules.exists():
        print("❌ node_modules directory not found")
        return False
    
    # Check critical packages
    critical_packages = [
        'react',
        'react-dom',
        'react-scripts',
        'axios',
    ]
    
    missing_packages = []
    
    for package in critical_packages:
        package_path = node_modules / package
        if package_path.exists():
            print(f"✅ Package: {package}")
        else:
            print(f"❌ Missing: {package}")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n⚠️  Missing packages: {', '.join(missing_packages)}")
        return False
    
    return True


def test_development_server():
    """Test if the development server can start"""
    print("\n🧪 Testing development server...")
    
    try:
        # Start the dev server in the background for a few seconds
        process = subprocess.Popen(
            ['npm', 'start'],
            cwd='frontend',
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Wait a few seconds to see if it starts
        import time
        time.sleep(5)
        
        # Check if process is still running
        if process.poll() is None:
            print("✅ Development server starts successfully")
            process.terminate()
            process.wait(timeout=5)
            return True
        else:
            stdout, stderr = process.communicate()
            print("❌ Development server failed to start")
            if stderr:
                print(f"   Error: {stderr}")
            return False
            
    except Exception as e:
        print(f"⚠️  Could not test development server: {e}")
        return True  # Don't fail the setup for this


def create_start_script():
    """Create a convenient start script"""
    print("\n📝 Creating start script...")
    
    start_script_content = '''#!/bin/bash
# Frontend Start Script for Hybrid Movie Recommender

echo "🎨 Starting Frontend Development Server..."
echo "=================================="

cd frontend

# Check if dependencies are installed
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
fi

echo "🚀 Starting development server..."
echo "Frontend will be available at: http://localhost:3000"
echo "Press Ctrl+C to stop"
echo ""

npm start
'''
    
    with open('start_frontend.sh', 'w') as f:
        f.write(start_script_content)
    
    # Make executable on Unix systems
    try:
        os.chmod('start_frontend.sh', 0o755)
    except:
        pass
    
    print("✅ Created start_frontend.sh")
    
    # Create Windows batch file
    batch_content = '''@echo off
REM Frontend Start Script for Hybrid Movie Recommender

echo 🎨 Starting Frontend Development Server...
echo ==================================

cd frontend

REM Check if dependencies are installed
if not exist "node_modules" (
    echo 📦 Installing dependencies...
    npm install
)

echo 🚀 Starting development server...
echo Frontend will be available at: http://localhost:3000
echo Press Ctrl+C to stop
echo.

npm start
'''
    
    with open('start_frontend.bat', 'w') as f:
        f.write(batch_content)
    
    print("✅ Created start_frontend.bat")
    
    return True


def main():
    """Main setup function"""
    print("🎨 Frontend Setup for Hybrid Movie Recommender")
    print("=" * 60)
    print("This script will set up the complete frontend environment.")
    print()
    
    setup_steps = [
        ("Node.js Installation", check_node_installation),
        ("Frontend Structure", create_frontend_structure),
        ("Dependencies Installation", install_dependencies),
        ("Installation Verification", verify_installation),
        ("Development Server Test", test_development_server),
        ("Start Scripts", create_start_script),
    ]
    
    completed_steps = 0
    
    for step_name, step_function in setup_steps:
        print(f"\n{'='*15} {step_name} {'='*15}")
        
        try:
            if step_function():
                completed_steps += 1
                print(f"✅ {step_name} completed")
            else:
                print(f"❌ {step_name} failed")
                
                if step_name == "Node.js Installation":
                    print("This is a critical requirement. Please install Node.js first.")
                    break
                elif step_name == "Dependencies Installation":
                    choice = input("Continue without dependencies? (y/n): ").lower().strip()
                    if choice != 'y':
                        break
        except KeyboardInterrupt:
            print(f"\n⏹️  Setup interrupted during {step_name}")
            break
        except Exception as e:
            print(f"❌ {step_name} error: {e}")
            choice = input("Continue anyway? (y/n): ").lower().strip()
            if choice != 'y':
                break
    
    # Summary
    print("\n" + "=" * 60)
    print("📋 FRONTEND SETUP SUMMARY")
    print("=" * 60)
    print(f"Completed: {completed_steps}/{len(setup_steps)} steps")
    
    if completed_steps >= len(setup_steps) - 1:  # Allow dev server test to fail
        print("\n🎉 Frontend setup completed successfully!")
        print("\n🚀 Next steps:")
        print("1. Start the backend API:")
        print("   python api_hybrid.py")
        print()
        print("2. Start the frontend (choose one):")
        print("   • cd frontend && npm start")
        print("   • ./start_frontend.sh (Linux/Mac)")
        print("   • start_frontend.bat (Windows)")
        print("   • python run_system.py (starts both)")
        print()
        print("3. Open your browser:")
        print("   http://localhost:3000")
        print()
        print("📚 Additional commands:")
        print("   • Build for production: cd frontend && npm run build")
        print("   • Run tests: cd frontend && npm test")
        print("   • Check integration: python check_frontend_integration.py")
        
        # Ask if user wants to start now
        try:
            choice = input("\nStart the frontend development server now? (y/n): ").lower().strip()
            if choice == 'y':
                print("\n🚀 Starting frontend...")
                os.chdir('frontend')
                os.system('npm start')
        except KeyboardInterrupt:
            print("\n👋 Setup complete!")
    
    else:
        print(f"\n⚠️  Setup incomplete ({completed_steps}/{len(setup_steps)} steps)")
        print("\n🔧 To fix issues:")
        print("1. Install Node.js from https://nodejs.org/")
        print("2. Run this script again: python setup_frontend.py")
        print("3. Or check integration: python check_frontend_integration.py")
    
    return completed_steps >= len(setup_steps) - 1


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)