import os
import sys

import mlflow

from networksecurity.exception.exception import NetworkSecurityException 
from networksecurity.logging.logger import logging

from networksecurity.entity.artifact_entity import DataTransformationArtifact,ModelTrainerArtifact
from networksecurity.entity.config_entity import ModelTrainerConfig



from networksecurity.utils.ml_utils.models.estimator import NetworkModel
from networksecurity.utils.main_utils.utils import save_object,load_object
from networksecurity.utils.main_utils.utils import load_numpy_array_data,evaluate_models
from networksecurity.utils.ml_utils.metric.classification_metric import get_classification_score
import mlflow  


from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import (
    AdaBoostClassifier,
    GradientBoostingClassifier,
    RandomForestClassifier,
)

import dagshub
dagshub.init(repo_owner='perfectdoomsday', repo_name='nids-tool', mlflow=True)

class ModelTrainer:
    def __init__(self,model_trainer_config:ModelTrainerConfig,data_transformation_artifact:DataTransformationArtifact):
        try:
            self.model_trainer_config=model_trainer_config
            self.data_transformation_artifact=data_transformation_artifact
        except Exception as e:
            raise NetworkSecurityException(e,sys)
    def track_mlflow(
        self,
        best_model,
        classification_metric,
        cv_f1_macro
    ):

        with mlflow.start_run():
            mlflow.log_metric(
                "cv_f1_macro",
                float(cv_f1_macro)
            )

            mlflow.log_metric(
                "test_f1_macro",
                classification_metric.f1_score
            )

            mlflow.log_metric(
                "test_precision_macro",
                classification_metric.precision_score
            )

            mlflow.log_metric(
                "test_recall_macro",
                classification_metric.recall_score
            )

            mlflow.sklearn.log_model(
                best_model,
                "model"
            )


    def train_model(self, x_train, y_train, x_test, y_test):
        try:
            models = {
                "Random Forest": RandomForestClassifier(verbose=1),
                "Decision Tree": DecisionTreeClassifier(),
                "Gradient Boosting": GradientBoostingClassifier(verbose=1),
                "Logistic Regression": LogisticRegression(verbose=1),
                "AdaBoost": AdaBoostClassifier(),
            }

            params = {
                "Decision Tree": {
                    'criterion': ['gini', 'entropy', 'log_loss'],
                },
                "Random Forest": {
                    'criterion': ['gini', 'entropy', 'log_loss'],
                    'max_features': ['sqrt', 'log2', None],
                    'n_estimators': [8, 16, 32, 128, 256]
                },
                "Gradient Boosting": {
                    'learning_rate': [.1, .01, .05, .001],
                    'subsample': [0.6, 0.7, 0.75, 0.85, 0.9],
                    'n_estimators': [8, 16, 32, 64, 128, 256]
                },
                "Logistic Regression": {},
                "AdaBoost": {
                    'learning_rate': [.1, .01, .001],
                    'n_estimators': [8, 16, 32, 64, 128, 256]
                }
            }

            # Evaluate models using cross-validation
            model_report = evaluate_models(
                X_train=x_train,
                y_train=y_train,
                models=models,
                param=params
            )

            # Select the model with the highest CV Macro F1-score
            best_model_name, best_cv_f1_score = max(
                model_report.items(),
                key=lambda item: item[1]
            )

            best_model = models[best_model_name]

            logging.info(
                f"Best Model: {best_model_name}, "
                f"Cross Validation Macro F1: {best_cv_f1_score:.4f}"
            )

            # Predictions
            y_train_pred = best_model.predict(x_train)
            y_test_pred = best_model.predict(x_test)

            # Classification metrics
            classification_train_metric = get_classification_score(
                y_true=y_train,
                y_pred=y_train_pred
            )

            classification_test_metric = get_classification_score(
                y_true=y_test,
                y_pred=y_test_pred
            )

            # MLflow tracking
            self.track_mlflow(best_model, classification_test_metric, best_cv_f1_score)
            # Load preprocessor
            preprocessor = load_object(
                file_path=self.data_transformation_artifact.transformed_object_file_path
            )
            # Create model directory
            model_dir_path = os.path.dirname(
                self.model_trainer_config.trained_model_file_path
            )
            os.makedirs(model_dir_path, exist_ok=True)
            # Create Network Model
            network_model = NetworkModel(
                preprocessor=preprocessor,
                model=best_model
            )
            # Save trained model
            save_object(
                self.model_trainer_config.trained_model_file_path,
                obj=network_model
            )
            # Save model for model pusher
            save_object(
                "final_model/model.pkl",
                best_model
            )

            # Model Trainer Artifact
            model_trainer_artifact = ModelTrainerArtifact(
                trained_model_file_path=self.model_trainer_config.trained_model_file_path,
                train_metric_artifact=classification_train_metric,
                test_metric_artifact=classification_test_metric
            )

            logging.info(
                f"Model trainer artifact: {model_trainer_artifact}"
            )

            return model_trainer_artifact

        except Exception as e:
            raise NetworkSecurityException(e, sys)

    
    

    def initiate_model_trainer(self)->ModelTrainerArtifact:
        try:
            train_file_path = self.data_transformation_artifact.transformed_train_file_path
            test_file_path = self.data_transformation_artifact.transformed_test_file_path

            #loading training array and testing array
            train_arr = load_numpy_array_data(train_file_path)
            test_arr = load_numpy_array_data(test_file_path)

            x_train, y_train, x_test, y_test = (
                train_arr[:, :-1],
                train_arr[:, -1],
                test_arr[:, :-1],
                test_arr[:, -1],
            )

            model = self.train_model(x_train,y_train,x_test,y_test)

        except Exception as e:
            raise NetworkSecurityException(e,sys)