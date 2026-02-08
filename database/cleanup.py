from db_connector import get_connection

def cleanup_all_data():
    """
    Delete all data from the tables in reverse order of dependencies.
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        print("Starting cleanup")
        
        # Delete in order of foreign key dependencies
        cursor.execute("DELETE FROM PAGE_CONTACT")
        print(f"Deleted {cursor.rowcount} contacts")
        
        cursor.execute("DELETE FROM PAGE_LINK")
        print(f"Deleted {cursor.rowcount} links")
        
        cursor.execute("DELETE FROM SCRAPED_CONTENT")
        print(f"Deleted {cursor.rowcount} scraped content records")
        
        cursor.execute("DELETE FROM WEBSITE_PAGE")
        print(f"Deleted {cursor.rowcount} pages")
        
        conn.commit()
        print("\n✓ Cleanup complete!")
        
    except Exception as e:
        conn.rollback()
        print(f"✗ Cleanup failed: {e}")
        raise e
    
    finally:
        cursor.close()
        conn.close()


if __name__ == "__main__":
    response = input("This will delete ALL data from the database. Continue? (yes/no): ")
    if response.lower() == 'yes':
        cleanup_all_data()
    else:
        print("Cleanup cancelled.")
