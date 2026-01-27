#!/usr/bin/env python3
"""
Master setup script for Hybrid Movie Recommender System
Handles complete system setup from scratch
"""

import subprocess
import sys
import os
from pathlib import Path


def run_command(command, description, cwd=None):
    """Run a command and handle errors"""
    print(f"🔧 {description}...")
    try:
        result = subprocess.run(
            command,
            shell=True,
            check=True,
            cwd=cwd,
            capture_output=True,
            text=True
        )
        print(f"✅ {description} completed")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"   Command: {command}")
        print(f"   Error: {e.stderr}")
        return False


def setup_python_environment():
    """Setup Python environment and dependencies"""
    print("\n📦 Setting up Python environment...")
    
    # Check Python version
    python_version = sys.version_info
    if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 8):
        print(f"❌ Python 3.8+ required, found {python_version.major}.{python_version.minor}")
        return False
    
    print(f"✅ Python {python_version.major}.{python_version.minor}.{python_version.micro}")
    
    # Install Python dependencies
    if not run_command(
        f"{sys.executable} -m pip install -r requirements.txt",
        "Installing Python dependencies"
    ):
        return False
    
    return True


def setup_frontend():
    """Setup frontend dependencies"""
    print("\n🎨 Setting up frontend...")
    
    frontend_dir = Path('frontend')
    
    # Check if Node.js is available
    try:
        result = subprocess.run(['node', '--version'], capture_output=True, text=True)
        if result.returncode != 0:
            print("❌ Node.js not found")
            print("Install Node.js from: https://nodejs.org/")
            return False
        print(f"✅ Node.js {result.stdout.strip()}")
    except FileNotFoundError:
        print("❌ Node.js not installed")
        print("Install Node.js from: https://nodejs.org/")
        return False
    
    # Install frontend dependencies
    if not run_command(
        "npm install",
        "Installing frontend dependencies",
        cwd=frontend_dir
    ):
        return False
    
    return True


def check_data():
    """Check and setup data files"""
    print("\n📊 Checking data files...")
    
    # Run data checker
    if not run_command(
        f"{sys.executable} check_data.py",
        "Checking data files"
    ):
        print("⚠️  Data check failed, but continuing...")
    
    return True


def run_integration_check():
    """Run integration check"""
    print("\n🔍 Running integration check...")
    
    if not run_command(
        f"{sys.executable} check_integration.py",
        "Running integration check"
    ):
        print("⚠️  Some integration checks failed")
        return False
    
    return True


def train_model():
    """Train the hybrid model"""
    print("\n🤖 Training hybrid model...")
    
    # Check if model already exists
    if Path('models/best_model.pth').exists():
        choice = input("Model already exists. Retrain? (y/n): ").lower().strip()
        if choice != 'y':
            print("✅ Using existing model")
            return True
    
    if not run_command(
        f"{sys.executable} train_complete.py",
        "Training hybrid model (this may take 10-30 minutes)"
    ):
        return False
    
    return True


def test_system():
    """Test the complete system"""
    print("\n🧪 Testing system...")
    
    # Test hybrid system
    if not run_command(
        f"{sys.executable} test_hybrid_system.py",
        "Testing hybrid system"
    ):
        return False
    
    # Test API connection (if model exists)
    if Path('models/best_model.pth').exists():
        if not run_command(
            f"{sys.executable} test_api_connection.py",
            "Testing API connection"
        ):
            print("⚠️  API test failed, but continuing...")
    
    return True


def main():
    """Main setup function"""
    print("🎬 Hybrid Movie Recommender - Complete Setup")
    print("=" * 60)
    print("This script will set up the complete system from scratch.")
    print("Estimated time: 15-45 minutes (depending on your hardware)")
    print()
    
    choice = input("Continue with setup? (y/n): ").lower().strip()
    if choice != 'y':
        print("Setup cancelled.")
        return
    
    setup_steps = [
        ("Python Environment", setup_python_environment),
        ("Frontend Dependencies", setup_frontend),
        ("Data Files", check_data),
        ("Integration Check", run_integration_check),
        ("Model Training", train_model),
        ("System Testing", test_system),
    ]
    
    completed_steps = 0
    
    for step_name, step_function in setup_steps:
        print(f"\n{'='*20} {step_name} {'='*20}")
        
        try:
            if step_function():
                completed_steps += 1
                print(f"✅ {step_name} completed successfully")
            else:
                print(f"❌ {step_name} failed")
                
                if step_name in ["Python Environment", "Integration Check"]:
                    print("This is a critical step. Setup cannot continue.")
                    break
                else:
                    choice = input("Continue anyway? (y/n): ").lower().strip()
                    if choice != 'y':
                        break
        except KeyboardInterrupt:
            print(f"\n⏹️  Setup interrupted during {step_name}")
            break
        except Exception as e:
            print(f"❌ {step_name} failed with error: {e}")
            choice = input("Continue anyway? (y/n): ").lower().strip()
            if choice != 'y':
                break
    
    # Summary
    print("\n" + "=" * 60)
    print("📋 SETUP SUMMARY")
    print("=" * 60)
    print(f"Completed: {completed_steps}/{len(setup_steps)} steps")
    
    if completed_steps == len(setup_steps):
        print("\n🎉 Setup completed successfully!")
        print("\n🚀 Next steps:")
        print("1. Run the complete system:")
        print("   python run_system.py")
        print()
        print("2. Or start components individually:")
        print("   Backend:  python api_hybrid.py")
        print("   Frontend: cd frontend && npm start")
        print()
        print("3. Access the application:")
        print("   Web App: http://localhost:3000")
        print("   API:     http://localhost:8000")
        print("   Docs:    http://localhost:8000/docs")
        
        # Ask if user wants to start the system now
        print()
        choice = input("Start the system now? (y/n): ").lower().strip()
        if choice == 'y':
            print("\n🚀 Starting the complete system...")
            os.system(f"{sys.executable} run_system.py")
    
    else:
        print(f"\n⚠️  Setup incomplete ({completed_steps}/{len(setup_steps)} steps)")
        print("\n🔧 To fix issues:")
        print("1. Check error messages above")
        print("2. Run individual setup steps:")
        print("   python check_integration.py")
        print("   python check_data.py")
        print("   python train_complete.py")
        print("3. Or re-run this setup script")


if __name__ == '__main__':
    main()