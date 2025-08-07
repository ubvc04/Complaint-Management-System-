#!/usr/bin/env python
"""
Script to check and list all users in the Complaint Management System.
This script only lists users without modifying anything.
"""

import os
import sys
import django

# Add the project directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'complaint_system.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.db import connection

def check_table_exists(table_name):
    """Check if a table exists in the database."""
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name=%s
        """, [table_name])
        return cursor.fetchone() is not None

def list_all_users():
    """List all users in the database."""
    
    User = get_user_model()
    
    # Check if users table exists
    if not check_table_exists('users_user'):
        print("❌ Users table does not exist.")
        print("💡 Run migrations first:")
        print("   python manage.py makemigrations")
        print("   python manage.py migrate")
        return False
    
    # Get all users
    all_users = User.objects.all()
    user_count = all_users.count()
    
    print(f"🔍 Database Status: Found {user_count} user(s)")
    print("=" * 50)
    
    if user_count == 0:
        print("✅ No users found in the database.")
        print("The database is clean and ready for a new admin user.")
        return True
    
    print("📋 Current Users:")
    print("-" * 30)
    
    # List all users
    for i, user in enumerate(all_users, 1):
        user_type = "Admin" if user.is_staff else "User"
        full_name = user.get_full_name() or "No name"
        print(f"{i}. Username: {user.username}")
        print(f"   Name: {full_name}")
        print(f"   Email: {user.email}")
        print(f"   Type: {user_type}")
        print(f"   Staff: {user.is_staff}")
        print(f"   Superuser: {user.is_superuser}")
        print(f"   Active: {user.is_active}")
        print(f"   Date Joined: {user.date_joined.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
    
    return True

if __name__ == '__main__':
    print("🔍 Check Users in Complaint Management System")
    print("=" * 50)
    
    success = list_all_users()
    
    if success:
        print("\n💡 To create a new admin user, run:")
        print("   python manage.py createsuperuser")
    else:
        print("\n❌ Failed to check users!")
        sys.exit(1)
