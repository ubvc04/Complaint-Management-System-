#!/usr/bin/env python
"""
Script to remove all user profiles from the Complaint Management System.
This will delete all users including admin users.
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

def remove_all_users():
    """Remove all user profiles from the database."""
    
    User = get_user_model()
    
    # Check if users table exists
    if not check_table_exists('users_user'):
        print("❌ Users table does not exist. Run migrations first:")
        print("   python manage.py makemigrations")
        print("   python manage.py migrate")
        return False
    
    # Get all users
    all_users = User.objects.all()
    user_count = all_users.count()
    
    if user_count == 0:
        print("✅ No users found in the database.")
        return True
    
    print(f"🔍 Found {user_count} user(s) in the database:")
    
    # List all users before deletion
    for user in all_users:
        print(f"   - {user.username} ({user.get_full_name() or 'No name'}) - {'Admin' if user.is_staff else 'User'}")
    
    # Confirm deletion
    print("\n⚠️  WARNING: This will delete ALL users including admin users!")
    print("This action cannot be undone.")
    
    confirm = input("\nType 'DELETE ALL USERS' to confirm: ")
    
    if confirm != 'DELETE ALL USERS':
        print("❌ Operation cancelled.")
        return False
    
    try:
        # Delete all users
        deleted_count = all_users.delete()[0]
        print(f"\n✅ Successfully deleted {deleted_count} user(s)!")
        print("All user profiles have been removed.")
        
        return True
        
    except Exception as e:
        print(f"❌ Error deleting users: {e}")
        return False

if __name__ == '__main__':
    print("🗑️  Remove All Users from Complaint Management System")
    print("=" * 55)
    
    success = remove_all_users()
    
    if success:
        print("\n🎉 All users removed successfully!")
        print("You can now create a fresh admin user using:")
        print("   python manage.py createsuperuser")
    else:
        print("\n❌ Failed to remove users!")
        sys.exit(1)
