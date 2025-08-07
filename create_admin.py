#!/usr/bin/env python
"""
Script to create an admin user for the Complaint Management System.
Run this script to set up the initial admin user.
"""

import os
import sys
import django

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

def create_admin_user():
    """Create an admin user with all permissions."""
    
    # Admin credentials
    admin_username = 'admin'
    admin_email = 'admin@complaintsystem.com'
    admin_password = 'admin123456'
    admin_first_name = 'System'
    admin_last_name = 'Administrator'
    
    User = get_user_model()
    
    # Check if admin user already exists
    if User.objects.filter(username=admin_username).exists():
        print(f"❌ Admin user '{admin_username}' already exists!")
        return False
    
    # Check if bavesh1 exists and delete it (only if tables exist)
    if check_table_exists('users_user') and User.objects.filter(username='bavesh1').exists():
        try:
            bavesh1_user = User.objects.get(username='bavesh1')
            bavesh1_user.delete()
            print("✅ Deleted user 'bavesh1'")
        except Exception as e:
            print(f"⚠️  Could not delete bavesh1 user: {e}")
    
    # Create admin user
    try:
        admin_user = User.objects.create_user(
            username=admin_username,
            email=admin_email,
            password=admin_password,
            first_name=admin_first_name,
            last_name=admin_last_name,
            is_staff=True,
            is_superuser=True,
            user_type='admin'
        )
        
        print("✅ Admin user created successfully!")
        print(f"   Username: {admin_username}")
        print(f"   Password: {admin_password}")
        print(f"   Email: {admin_email}")
        print(f"   Full Name: {admin_first_name} {admin_last_name}")
        print(f"   Is Staff: {admin_user.is_staff}")
        print(f"   Is Superuser: {admin_user.is_superuser}")
        print(f"   User Type: {admin_user.user_type}")
        
        # Test admin properties
        print(f"   Is Admin: {admin_user.is_admin}")
        print(f"   Can Manage Tickets: {admin_user.can_manage_tickets}")
        print(f"   Display Name: {admin_user.get_display_name()}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        print("💡 Make sure to run migrations first:")
        print("   python manage.py makemigrations")
        print("   python manage.py migrate")
        return False

def test_admin_profile():
    """Test admin profile functionality."""
    User = get_user_model()
    
    try:
        admin_user = User.objects.get(username='admin')
        print("\n🧪 Testing Admin Profile Functionality:")
        print(f"   User ID: {admin_user.id}")
        print(f"   Username: {admin_user.username}")
        print(f"   Email: {admin_user.email}")
        print(f"   First Name: {admin_user.first_name}")
        print(f"   Last Name: {admin_user.last_name}")
        print(f"   Phone: {admin_user.phone_number}")
        print(f"   Address: {admin_user.address}")
        print(f"   User Type: {admin_user.user_type}")
        print(f"   Is Staff: {admin_user.is_staff}")
        print(f"   Is Superuser: {admin_user.is_superuser}")
        print(f"   Is Admin: {admin_user.is_admin}")
        print(f"   Can Manage Tickets: {admin_user.can_manage_tickets}")
        print(f"   Display Name: {admin_user.get_display_name()}")
        
        # Test profile update
        admin_user.first_name = "Updated"
        admin_user.last_name = "Admin"
        admin_user.phone_number = "+1234567890"
        admin_user.address = "123 Admin Street, Admin City"
        admin_user.save()
        
        print("\n✅ Profile update test successful!")
        print(f"   Updated Name: {admin_user.get_display_name()}")
        print(f"   Updated Phone: {admin_user.phone_number}")
        print(f"   Updated Address: {admin_user.address}")
        
        return True
        
    except User.DoesNotExist:
        print("❌ Admin user not found. Please create admin user first.")
        return False
    except Exception as e:
        print(f"❌ Error testing admin profile: {e}")
        return False

def main():
    """Main function."""
    print("🚀 Admin User Setup for Complaint Management System")
    print("=" * 60)
    
    # Check if database is ready
    if not check_table_exists('users_user'):
        print("❌ Database tables not found!")
        print("💡 Please run migrations first:")
        print("   python manage.py makemigrations")
        print("   python manage.py migrate")
        sys.exit(1)
    
    # Create admin user
    success = create_admin_user()
    
    if success:
        # Test admin profile functionality
        test_admin_profile()
        
        print("\n🎉 Setup completed successfully!")
        print("\n📋 Next steps:")
        print("1. Start the server: python manage.py runserver")
        print("2. Login with admin credentials:")
        print("   Username: admin")
        print("3. Access admin profile at: /users/profile/")
        print("4. Access admin dashboard at: /dashboard/")
    else:
        print("\n💥 Setup failed. Please check the errors above.")
        sys.exit(1)

if __name__ == "__main__":
    main()
