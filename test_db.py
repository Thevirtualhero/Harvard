import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "gateway01.ap-southeast-1.prod.aws.tidbcloud.com",
    "port": 4000,
    "user": "37ETFJKaU3MvVhJ.root",
    "password": "zWpLjMveS3CATCaj",
    "database": "harvard_project"
}

def test_database():
    try:
        print("🔄 Testing database connection...")
        connection = mysql.connector.connect(**DB_CONFIG)
        cursor = connection.cursor()
        
        # Test 1: Check if tables exist
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        print(f"✅ Found {len(tables)} tables: {[table[0] for table in tables]}")
        
        # Test 2: Check record counts
        test_queries = {
            "artifact_metadata": "SELECT COUNT(*) FROM artifact_metadata",
            "artifact_media": "SELECT COUNT(*) FROM artifact_media", 
            "artifact_colors": "SELECT COUNT(*) FROM artifact_colors"
        }
        
        for table_name, query in test_queries.items():
            cursor.execute(query)
            count = cursor.fetchone()[0]
            print(f"📊 {table_name}: {count:,} records")
        
        # Test 3: Sample data check
        cursor.execute("SELECT title, culture FROM artifact_metadata LIMIT 3")
        samples = cursor.fetchall()
        print(f"📋 Sample data:")
        for title, culture in samples:
            print(f"   - {title} ({culture})")
            
        print("✅ Database test completed successfully!")
        
    except Error as e:
        print(f"❌ Database connection failed: {e}")
    finally:
        if connection and connection.is_connected():
            connection.close()

if __name__ == "__main__":
    test_database()
