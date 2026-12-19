# mongodb+srv://harshmishra7225_db_user:<db_password>@cluster0.fm93nhf.mongodb.net/
from pymongo import MongoClient
uri = "mongodb+srv://harshmishra7225_db_user:<db_password>@cluster0.fm93nhf.mongodb.net/"
client = MongoClient(uri)
try:
    client.admin.command("ping")
    print("Connected successfully")
    client.close()

except Exception as e:
    raise Exception(
        "The following error occurred: ", e)