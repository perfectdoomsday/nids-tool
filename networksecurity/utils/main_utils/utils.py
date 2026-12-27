from networksecurity.exception.exception import NetworkSecurityException
from networksecurity.logging.logger import logging
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.metrics import r2_score
import yaml
import dill 
import numpy as np
import pickle
import sys
import os


def read_yaml_file(filepath: str) -> dict:
    try:
        with open(filepath, 'r') as yaml_file:
            return yaml.safe_load(yaml_file)
    except Exception as e:
        raise NetworkSecurityException(e, sys)

def write_yaml_file(filepath : str , content : object , replace:bool = False )->None:
    try:
        if replace:
            if os.path.exists(filepath):
                os.remove(filepath)
        
        os.makedirs(os.path.dirname(filepath),exist_ok=True)
        with open(filepath,'w') as file :
            yaml.dump(content,file)
    except Exception as e:
        raise NetworkSecurityException(e,sys)
    

def save_numpy_array_data(file_path: str, array: np.array):
    """
    Save numpy array data to file
    file_path: str location of file to save
    array: np.array data to save
    """
    try:
        dir_path = os.path.dirname(file_path)
        os.makedirs(dir_path, exist_ok=True)
        with open(file_path, "wb") as file_obj:
            np.save(file_obj, array)
    except Exception as e:
        raise NetworkSecurityException(e, sys) 



def save_object(file_path: str, obj: object) -> None:
    try:
        logging.info("Entered the save_object method of MainUtils class")
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "wb") as file_obj:
            pickle.dump(obj, file_obj)
        logging.info("Exited the save_object method of MainUtils class")
    except Exception as e:
        raise NetworkSecurityException(e, sys) 
    



def load_object(file_path: str, ) -> object:
    try:
        if not os.path.exists(file_path):
            raise Exception(f"The file: {file_path} is not exists")
        with open(file_path, "rb") as file_obj:
            print(file_obj)
            return pickle.load(file_obj)
    except Exception as e:
        raise NetworkSecurityException(e, sys) from e
    



    
def load_numpy_array_data(file_path: str) -> np.array:
    """
    load numpy array data from file
    file_path: str location of file to load
    return: np.array data loaded
    """
    try:
        with open(file_path, "rb") as file_obj:
            return np.load(file_obj)
    except Exception as e:
        raise NetworkSecurityException(e, sys) from e
    


def evaluate_models(X_train, y_train, models, param):
    try:
        report = {}

        # Determine the smallest class size
        _, class_counts = np.unique(y_train, return_counts=True)

        if len(class_counts) < 2:
            raise ValueError(
                "Classification requires at least two target classes."
            )

        min_class_count = int(class_counts.min())

        # Use up to 3 stratified folds
        n_splits = min(3, min_class_count)

        if n_splits < 2:
            raise ValueError(
                "Each class must have at least two samples "
                "for stratified cross-validation."
            )

        # Stratified cross-validation
        cv_strategy = StratifiedKFold(
            n_splits=n_splits,
            shuffle=True,
            random_state=42
        )

        for model_name, model in models.items():

            logging.info(f"Training model: {model_name}")

            grid_search = GridSearchCV(
                estimator=model,
                param_grid=param.get(model_name, {}),
                scoring="f1_macro",
                cv=cv_strategy,
                n_jobs=-1,
                refit=True,
                error_score="raise"
            )

            # Hyperparameter tuning using training data only
            grid_search.fit(X_train, y_train)

            # Get best estimator and its cross-validation score
            best_model = grid_search.best_estimator_
            best_score = grid_search.best_score_

            # Update original model dictionary
            models[model_name] = best_model

            report[model_name] = float(best_score)

            logging.info(
                f"Model: {model_name}, "
                f"Best CV Macro F1: {best_score:.4f}, "
                f"Best Parameters: {grid_search.best_params_}"
            )

        return report

    except Exception as e:
        raise NetworkSecurityException(e, sys)

# refit=True is already the default in GridSearchCV, but we explicitly specify it here. 
# It ensures that the best estimator is fitted again on the complete training partition.

# The function no longer needs X_test or y_test. This is intentional: the test set must remain untouched until final evaluation.