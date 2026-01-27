#!/usr/bin/env python3
"""
Complete system runner for Hybrid Movie Recommender
Starts both backend API and frontend development server
"""

import subprocess
import sys
import time
import os
import signal
from pathlib import Path
import threading


def check_requirements():
    """Check if all requirements are met"""
    print("🔍 Checking system requirements...")
    
    # Check Python packages
    try:
        import torch
        import fastapi
        import uvicorn
        print("✅ Python packages installed")
    except ImportError as e:
        print(f"❌ Missing Python package: {e}")
        print("Run: pip install -r requirements.txt")
        return False
    
    # Check if Node.js is available
    try:
        result = subprocess.run(['node', '--version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ Node.js installed: {result.stdout.strip()}")
        else:
            print("❌ Node.js not found")
            return False
    except FileNotFoundError:
        print("❌ Node.js not installed")
        print("Install Node.js from: https://nodejs.org/")
        return False
    
    # Check if models exist
    model_files = ['models/best_model.pth', 'models/metadata.json', 'data/movies.json']
    missing_models = [f for f in model_files if not Path(f).exists()]
    
    if missing_models:
        print("⚠️  Trained model files not found:")
        for f in missing_models:
            print(f"   • {f}")
        print("Run: python train_complete.py")
        return False
    
    print("✅ All requirements met!")
    return True


def setup_frontend():
    """Setup frontend dependencies"""
    frontend_dir = Path('frontend')
    
    if not frontend_dir.exists():
        print("❌ Frontend directory not found")
        return False
    
    # Check if node_modules exists
    if not (frontend_dir / 'node_modules').exists():
        print("📦 Installing frontend dependencies...")
        try:
            subprocess.run(['npm', 'install'], cwd=frontend_dir, check=True)
            print("✅ Frontend dependencies installed")
        except subprocess.CalledProcessError:
            print("❌ Failed to install frontend dependencies")
            return False
    else:
        print("✅ Frontend dependencies already installed")
    
    return True


def start_backend():
    """Start the FastAPI backend server"""
    print("🚀 Starting backend API server...")
    try:
        # Start uvicorn server
        process = subprocess.Popen([
            sys.executable, '-m', 'uvicorn', 
            'api_hybrid:app', 
            '--host', '0.0.0.0', 
            '--port', '8000',
            '--reload'
        ])
        return process
    except Exception as e:
        print(f"❌ Failed to start backend: {e}")
        return None


def start_frontend():
    """Start the React frontend development server"""
    print("🎨 Starting frontend development server...")
    try:
        process = subprocess.Popen([
            'npm', 'start'
        ], cwd='frontend')
        return process
    except Exception as e:
        print(f"❌ Failed to start frontend: {e}")
        return None


def wait_for_server(url, timeout=30):
    """Wait for server to be ready"""
    import requests
    
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            response = requests.get(url, timeout=1)
            if response.status_code == 200:
                return True
        except:
            pass
        time.sleep(1)
    return False


def main():
    """Main function to run the complete system"""
    print("🎬 Hybrid Movie Recommender System")
    print("=" * 50)
    
    # Check requirements
    if not check_requirements():
        sys.exit(1)
    
    # Setup frontend
    if not setup_frontend():
        sys.exit(1)
    
    processes = []
    
    try:
        # Start backend
        backend_process = start_backend()
        if backend_process:
            processes.append(backend_process)
            print("⏳ Waiting for backend to start...")
            
            # Wait for backend to be ready
            if wait_for_server('http://localhost:8000'):
                print("✅ Backend API ready at http://localhost:8000")
                print("📚 API docs available at http://localhost:8000/docs")
            else:
                print("⚠️  Backend may still be starting...")
        
        # Start frontend
        frontend_process = start_frontend()
        if frontend_process:
            processes.append(frontend_process)
            print("⏳ Starting frontend...")
            time.sleep(3)  # Give frontend time to start
            print("✅ Frontend ready at http://localhost:3000")
        
        print("\n" + "=" * 50)
        print("🎉 System is running!")
        print("=" * 50)
        print("🌐 Frontend: http://localhost:3000")
        print("🔧 Backend API: http://localhost:8000")
        print("📚 API Docs: http://localhost:8000/docs")
        print("\n💡 Tips:")
        print("  • Change User ID in the frontend to test different users")
        print("  • Use the diversity slider to control recommendation variety")
        print("  • Rate movies to see real-time recommendation updates")
        print("  • Check the browser console for WebSocket connection status")
        print("\n⏹️  Press Ctrl+C to stop all servers")
        
        # Wait for user interrupt
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Shutting down servers...")
    
    except Exception as e:
        print(f"❌ Error: {e}")
    
    finally:
        # Clean up processes
        for process in processes:
            try:
                process.terminate()
                process.wait(timeout=5)
            except:
                try:
                    process.kill()
                except:
                    pass
        
        print("✅ All servers stopped")


if __name__ == '__main__':
    main()