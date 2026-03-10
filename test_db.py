import os, mysql.connector
from dotenv import load_dotenv

load_dotenv()

print("ENV read:")
print("  DB_HOST =", os.getenv("DB_HOST"))
print("  DB_PORT =", os.getenv("DB_PORT"))
print("  DB_USER =", os.getenv("DB_USER"))
print("  DB_NAME =", os.getenv("DB_NAME"))

try:
    cnx = mysql.connector.connect(
        host=os.getenv('DB_HOST'),
        port=int(os.getenv('DB_PORT')),
        user=os.getenv('DB_USER'),
        password=os.getenv('DB_PASSWORD'),
        database=os.getenv('DB_NAME'),
    )
    print("\nDirect test connection: SUCCESS")
    cnx.close()
except Exception as e:
    print("\nDirect test connection: FAILED ->", e)