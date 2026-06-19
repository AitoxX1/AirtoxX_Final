from django.apps import AppConfig
from datetime import datetime


class MlServiceConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "ml_service"

    def ready(self):
        """
        Auto-seed fuzzy logic default config and auto-train XGBoost on startup.
        """
        import logging
        logger = logging.getLogger(__name__)

        # --- Seed fuzzy config ---
        try:
            from .fuzzy_predictor import seed_fuzzy_config
            seed_fuzzy_config()
        except Exception as e:
            logger.warning(f"[FuzzyConfig] Seed skipped: {e}")

        # --- Auto-train XGBoost ---
        try:
            from .xgboost_trainer import train_aqi_prediction_model, ML_AVAILABLE
            from .models import MLModel
            from telemetry.models import GasReading
            import uuid
            if ML_AVAILABLE:
                existing_model = MLModel.objects(model_type='aqi_prediction', status='deployed').first()
                reading_count = GasReading.objects().count()
                if reading_count >= 50:
                    if existing_model:
                        logger.info(f"[XGBoost] Deployed model exists ({reading_count} readings). Retraining...")
                    else:
                        logger.info(f"[XGBoost] No deployed model found ({reading_count} readings). Auto-training...")
                    metrics = train_aqi_prediction_model(GasReading.objects())
                    if metrics:
                        logger.info(f"[XGBoost] Auto-training complete: R²={metrics['r2']:.3f}, RMSE={metrics['rmse']:.2f}")
                        # Create or update MLModel document
                        model = existing_model
                        if not model:
                            model = MLModel(
                                id=str(uuid.uuid4()),
                                model_name='AQI Prediction Model (XGBoost)',
                                model_type='aqi_prediction',
                                model_version=f'v1_{datetime.utcnow().strftime("%Y%m%d%H%M%S")}',
                                status='deployed',
                                deployment_date=datetime.utcnow(),
                                created_at=datetime.utcnow(),
                            )
                        model.accuracy = metrics['r2']
                        model.rmse = metrics['rmse']
                        model.mae = metrics['mae']
                        model.training_data_size = metrics['training_samples']
                        model.feature_count = 12
                        model.status = 'deployed'
                        model.updated_at = datetime.utcnow()
                        model.save()
                        logger.info(f"[XGBoost] MLModel document {'updated' if existing_model else 'created'} in database")
                else:
                    logger.info(f"[XGBoost] Skipped: only {reading_count}/50 readings available")
        except Exception as e:
            logger.warning(f"[XGBoost] Auto-train skipped: {e}")
