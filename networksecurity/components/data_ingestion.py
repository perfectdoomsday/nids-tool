import pymongo.mongo_client
from networksecurity.exception.exception import NetworkSecurityException
from networksecurity.logging.logger import logging
from networksecurity.entity.artifact_entity import DataIngestionArtifact
from networksecurity.constants.training_pipeline import TARGET_COLUMN

# Configuration of the data ingestion config
from networksecurity.entity.config_entity import DataIngestionConfig

import os 
import sys
import pymongo
from typing import List
import pandas as pd 
import numpy as np
from sklearn.model_selection import train_test_split


from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv('MONGO_URI')

class DataIngestion :
    def __init__(self,data_ingestion_config : DataIngestionConfig):
        try: 
            self.data_ingestion_config = data_ingestion_config
        except Exception as e:
            raise NetworkSecurityException(e,sys)



    def export_collection_as_dataframe(self):
        '''
        Read the data from the mongoDB.
        '''
        try:
            database_name = self.data_ingestion_config.database_name
            collection_name = self.data_ingestion_config.collection_name
            self.mongo_client = pymongo.MongoClient(MONGO_URI)
            collection = self.mongo_client[database_name][collection_name]

            df = pd.DataFrame(list(collection.find()))

            if "_id" in df.columns.to_list():
                df = df.drop(columns=["_id"], axis=1)

            df.replace({"na":np.nan}, inplace=True)

            print('MongoDB Shape' , df.shape)
            
            return df

        except Exception as e:
            raise NetworkSecurityException(e,sys)

    
    def initiate_date_ingestion(self):
        try:

            dataframe = self.export_collection_as_dataframe()
            dataframe = self.export_data_to_feature_store(dataframe)
            print("dataframe shape " , dataframe.shape)

            self.split_data_as_train_test_split(dataframe)
            dataingestionartifact = DataIngestionArtifact(train_file_path = self.data_ingestion_config.train_file_path,
                                                          test_file_path = self.data_ingestion_config.test_file_path)

            return dataingestionartifact

        except Exception as e:
            raise NetworkSecurityException(e,sys)



    def export_data_to_feature_store(self,dataframe:pd.DataFrame):
        try:
            feature_store_dir_path = self.data_ingestion_config.feature_store_directory
            os.makedirs(feature_store_dir_path, exist_ok=True)
            
            feature_store_file_path = self.data_ingestion_config.artifact_directory
            dataframe.to_csv(feature_store_file_path, index=False, header=True)
            logging.info(f"Exported dataframe to feature store file: {feature_store_file_path}")
            return dataframe
        except Exception as e:
            raise NetworkSecurityException(e,sys)
        
    def split_data_as_train_test_split(self,dataframe:pd.DataFrame):
        try:
            print("dataframe shape " , dataframe.shape)
            train_set, test_set = train_test_split( dataframe, test_size=self.data_ingestion_config.train_test_split_ratio, 
                                                   random_state=42, stratify=dataframe[TARGET_COLUMN] )

            dir_path  = os.path.dirname(self.data_ingestion_config.train_file_path)
            os.makedirs(dir_path,exist_ok=True)

            train_set.to_csv(
                self.data_ingestion_config.train_file_path,
                index=False,
                header = True
            )

            test_set.to_csv(
                self.data_ingestion_config.test_file_path,
                index=False,
                header = True
            )
        except Exception as e:
            raise NetworkSecurityException(e,sys)