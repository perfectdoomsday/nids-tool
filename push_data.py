import os 
import sys
import json
import pandas as pd
import numpy as np
import pymongo
from networksecurity.logging.logger import logging
from networksecurity.exception.exception import NetworkSecurityException

from dotenv import load_dotenv

load_dotenv()


MONGO_DB_URL = os.getenv('MONGO_URI')


import certifi
## Certificate Authorities- To see if the server has valid certificates or not.
ca = certifi.where() 



class NetworkDataExtract():
    def __init__(self):
        try:
            pass
        except Exception as e:
            raise NetworkSecurityException(e,sys)
        

    def csv_to_json_convertor(self,filepath):
        try:
            data = pd.read_csv(filepath)
            data.reset_index(drop=True,inplace=True)
            records = list(json.loads(data.T.to_json()).values()) # T-> Making a transpose
            return records
        # Since each record need to be a JSON, whole file should be an array of JSONs
        except Exception as e:
            raise NetworkSecurityException(e,sys)


    def insert_data_mongodb(self,records,database,collection):
        try:
            self.database = database
            self.collection = collection
            self.records = records
            self.mongo_client = pymongo.MongoClient(MONGO_DB_URL, tlsCAFile=ca)
            self.database = self.mongo_client[self.database]
            self.collection = self.database[self.collection]
            self.collection.insert_many(self.records)

            return len(self.records)
        except Exception as e:
            raise NetworkSecurityException(e,sys)
        


if __name__ == "__main__":
    try:
        ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

        filepath = os.path.join(
            ROOT_DIR,
            "Network_Data",
            "phishingData.csv"
        )

        DATABASE = 'NetworkSecurity'
        Collection = "NetworkData"

        print("CSV File Path:", filepath)

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File does not exist: {filepath}")

        network_obj = NetworkDataExtract()

        records = network_obj.csv_to_json_convertor(filepath=filepath)

        print("Total records:", len(records))

        no_of_records = network_obj.insert_data_mongodb(
            records=records,
            database=DATABASE,
            collection=Collection
        )

        print("Successfully inserted records:", no_of_records)

    except Exception as e:
        raise NetworkSecurityException(e, sys)