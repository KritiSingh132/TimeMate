#!/usr/bin/env python
"""
Test script to verify TimeMate application setup
"""

import os
import sys
import django
from django.conf import settings

def test_setup():
    """Test the TimeMate application setup"""
    print("🧪 Testing TimeMate Application Setup...")
    print("=" * 50)
    
    # Test 1: Check if Django is properly configured
    try:
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'timemate.settings')
        django.setup()
        print("✅ Django is properly configured")
    except Exception as e:
        print(f"❌ Django configuration error: {e}")
        return False
    
    # Test 2: Check if all apps are installed
    required_apps = ['accounts', 'tasks', 'dashboard', 'api']
    for app in required_apps:
        if app in settings.INSTALLED_APPS:
            print(f"✅ {app} app is installed")
        else:
            print(f"❌ {app} app is missing")
            return False
    
    # Test 3: Check if models can be imported
    try:
        from accounts.models import UserProfile
        from tasks.models import Task, Reminder
        print("✅ All models can be imported")
    except Exception as e:
        print(f"❌ Model import error: {e}")
        return False
    
    # Test 4: Check if database is accessible
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        print("✅ Database connection is working")
    except Exception as e:
        print(f"❌ Database connection error: {e}")
        return False
    
    # Test 5: Check if templates directory exists
    template_dir = os.path.join(settings.BASE_DIR, 'templates')
    if os.path.exists(template_dir):
        print("✅ Templates directory exists")
    else:
        print("❌ Templates directory is missing")
        return False
    
    # Test 6: Check if static directory exists
    static_dir = os.path.join(settings.BASE_DIR, 'static')
    if os.path.exists(static_dir):
        print("✅ Static directory exists")
    else:
        print("❌ Static directory is missing")
        return False
    
    print("\n🎉 All tests passed! TimeMate is ready to use.")
    print("\n📋 Next steps:")
    print("1. Run: python manage.py runserver")
    print("2. Open: http://127.0.0.1:8000/")
    print("3. Login with: admin / admin123")
    print("4. Start creating tasks and managing your time!")
    
    return True

if __name__ == "__main__":
    success = test_setup()
    sys.exit(0 if success else 1)
