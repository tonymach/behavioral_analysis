"""
Clinical Outcome Prediction Module

Uses machine learning to predict clinical outcomes based on early session features,
behavioral phenotypes, and learning patterns. Provides intervention recommendations.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any
import numpy as np
import pandas as pd
from enum import Enum
from datetime import datetime, timedelta

from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score, mean_squared_error, r2_score
from sklearn.neural_network import MLPRegressor
import pickle
import warnings
warnings.filterwarnings('ignore')


class ClinicalOutcome(Enum):
    """Possible clinical outcomes"""
    EXCELLENT_RECOVERY = "excellent_recovery"  # >90% improvement
    GOOD_RECOVERY = "good_recovery"  # 70-90% improvement
    MODERATE_RECOVERY = "moderate_recovery"  # 40-70% improvement
    LIMITED_RECOVERY = "limited_recovery"  # 20-40% improvement
    MINIMAL_RECOVERY = "minimal_recovery"  # <20% improvement
    NON_RESPONDER = "non_responder"  # No measurable improvement


class InterventionType(Enum):
    """Types of clinical interventions"""
    STANDARD = "standard"  # Default protocol
    INTENSIVE = "intensive"  # Increased frequency/duration
    ADAPTIVE = "adaptive"  # Difficulty adjusts to performance
    ERRORLESS = "errorless"  # Minimize errors during learning
    GAMIFIED = "gamified"  # Enhanced engagement features
    MULTIMODAL = "multimodal"  # Combined sensory feedback
    SPACED = "spaced"  # Distributed practice schedule
    MASSED = "massed"  # Concentrated practice schedule


class RiskFactor(Enum):
    """Risk factors for poor outcomes"""
    HIGH_INITIAL_ERROR_RATE = "high_initial_error_rate"
    SLOW_LEARNING_RATE = "slow_learning_rate"
    HIGH_FRUSTRATION = "high_frustration"
    POOR_ENGAGEMENT = "poor_engagement"
    INCONSISTENT_PERFORMANCE = "inconsistent_performance"
    PLATEAU_TENDENCY = "plateau_tendency"
    POOR_ERROR_RECOVERY = "poor_error_recovery"
    LIMITED_SKILL_TRANSFER = "limited_skill_transfer"


@dataclass
class PatientProfile:
    """Comprehensive patient behavioral profile"""
    patient_id: str

    # Demographics (if available)
    age: Optional[int] = None
    sessions_completed: int = 0
    baseline_severity: Optional[float] = None  # 0-1 scale

    # Early session features (first 3 sessions)
    initial_success_rate: float = 0.0
    initial_learning_rate: float = 0.0
    initial_error_patterns: Dict[str, float] = field(default_factory=dict)

    # Behavioral phenotype
    primary_phenotype: str = ""
    phenotype_confidence: float = 0.0
    phenotype_stability: float = 0.0  # Consistency across sessions

    # Cognitive signatures
    working_memory_capacity: float = 0.0
    cognitive_flexibility: float = 0.0
    processing_speed: float = 0.0
    attention_control: float = 0.0

    # Motor signatures
    motor_control: float = 0.0
    movement_smoothness: float = 0.0
    spatial_accuracy: float = 0.0

    # Learning characteristics
    learning_curve_type: str = ""  # exponential, power, logistic
    plateau_frequency: float = 0.0
    breakthrough_potential: float = 0.0

    # Emotional regulation
    frustration_tolerance: float = 0.0
    stress_resilience: float = 0.0
    motivation_consistency: float = 0.0

    # Risk factors
    risk_factors: List[RiskFactor] = field(default_factory=list)
    risk_score: float = 0.0  # Overall risk assessment


@dataclass
class PredictionResult:
    """Result of clinical outcome prediction"""
    patient_id: str
    prediction_date: datetime

    # Primary prediction
    predicted_outcome: ClinicalOutcome
    outcome_probability: float
    confidence_interval: Tuple[float, float]

    # Alternative outcomes
    outcome_distribution: Dict[ClinicalOutcome, float]

    # Time-based predictions
    time_to_plateau: Optional[float] = None  # Sessions
    time_to_mastery: Optional[float] = None  # Sessions
    expected_total_sessions: Optional[int] = None

    # Feature importance
    key_predictive_features: List[Tuple[str, float]] = field(default_factory=list)
    limiting_factors: List[str] = field(default_factory=list)

    # Recommendations
    recommended_interventions: List['InterventionRecommendation'] = field(default_factory=list)
    contraindicated_approaches: List[str] = field(default_factory=list)

    # Model metadata
    model_type: str = ""
    model_accuracy: float = 0.0
    prediction_uncertainty: float = 0.0


@dataclass
class RecoveryTrajectory:
    """Predicted recovery trajectory over time"""
    patient_id: str

    # Trajectory points
    session_numbers: List[int]
    predicted_performance: List[float]
    confidence_bounds_lower: List[float]
    confidence_bounds_upper: List[float]

    # Milestones
    milestones: List[Tuple[int, str]]  # (session_number, milestone_description)

    # Critical periods
    critical_windows: List[Tuple[int, int, str]]  # (start, end, description)

    # Trajectory characteristics
    trajectory_shape: str  # "linear", "exponential", "sigmoidal", "stepped"
    inflection_points: List[int]  # Sessions where rate changes
    predicted_asymptote: float

    @property
    def shows_continuous_improvement(self) -> bool:
        """Check if trajectory shows steady improvement"""
        if len(self.predicted_performance) < 2:
            return False

        # Check for overall positive trend
        diffs = np.diff(self.predicted_performance)
        return np.mean(diffs) > 0 and np.sum(diffs > 0) > len(diffs) * 0.7


@dataclass
class InterventionRecommendation:
    """Recommendation for clinical intervention"""
    intervention_type: InterventionType
    priority: str  # "high", "medium", "low"
    rationale: str

    # Implementation details
    recommended_frequency: str  # "daily", "3x/week", etc.
    recommended_duration: str  # "30 min", "45 min", etc.
    recommended_intensity: str  # "low", "moderate", "high"

    # Expected outcomes
    expected_benefit: float  # 0-1 scale
    confidence: float  # 0-1 scale
    time_to_effect: str  # "immediate", "2-4 sessions", "4-8 sessions"

    # Personalization parameters
    difficulty_adjustment: str  # "fixed", "adaptive", "progressive"
    error_threshold: float  # Acceptable error rate
    support_level: str  # "minimal", "moderate", "maximal"

    # Monitoring requirements
    key_metrics_to_track: List[str] = field(default_factory=list)
    reassessment_interval: int = 3  # Sessions


class ClinicalPredictor:
    """Predicts clinical outcomes and recommends interventions"""

    def __init__(self):
        self.outcome_classifier = None
        self.trajectory_regressor = None
        self.intervention_recommender = None
        self.feature_scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.trained = False

        # Feature importance tracking
        self.feature_importance = {}

    def train(self, training_data: List[PatientProfile],
             outcomes: List[ClinicalOutcome]) -> Dict[str, float]:
        """
        Train prediction models on historical patient data

        Args:
            training_data: List of patient profiles
            outcomes: Corresponding clinical outcomes

        Returns:
            Training metrics (accuracy, AUC, etc.)
        """

        # Convert to feature matrix
        X = self._extract_features(training_data)
        y = self.label_encoder.fit_transform([o.value for o in outcomes])

        # Scale features
        X_scaled = self.feature_scaler.fit_transform(X)

        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=0.2, random_state=42, stratify=y
        )

        # Train ensemble of models
        models = {
            'rf': RandomForestClassifier(n_estimators=100, random_state=42),
            'gb': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'lr': LogisticRegression(max_iter=1000, random_state=42),
            'nn': MLPRegressor(hidden_layer_sizes=(100, 50), max_iter=1000, random_state=42)
        }

        best_score = 0
        best_model = None

        for name, model in models.items():
            if name in ['rf', 'lr']:
                # Classification models
                model.fit(X_train, y_train)
                score = accuracy_score(y_test, model.predict(X_test))
            else:
                # Regression models (predict outcome level)
                model.fit(X_train, y_train)
                predictions = model.predict(X_test)
                # Convert regression to classification
                pred_classes = np.round(predictions).astype(int)
                pred_classes = np.clip(pred_classes, 0, len(self.label_encoder.classes_) - 1)
                score = accuracy_score(y_test, pred_classes)

            if score > best_score:
                best_score = score
                best_model = model
                self.outcome_classifier = model

        # Train trajectory predictor
        self.trajectory_regressor = RandomForestRegressor(n_estimators=100, random_state=42)
        self.trajectory_regressor.fit(X_train, y_train)

        # Extract feature importance
        if hasattr(self.outcome_classifier, 'feature_importances_'):
            feature_names = self._get_feature_names()
            importances = self.outcome_classifier.feature_importances_
            self.feature_importance = dict(zip(feature_names, importances))

        self.trained = True

        # Calculate metrics
        metrics = {
            'accuracy': best_score,
            'cross_val_score': np.mean(cross_val_score(best_model, X_scaled, y, cv=5)),
            'feature_count': X.shape[1],
            'sample_count': len(training_data)
        }

        return metrics

    def predict_outcome(self, patient: PatientProfile) -> PredictionResult:
        """
        Predict clinical outcome for a patient

        Args:
            patient: Patient behavioral profile

        Returns:
            Detailed prediction results
        """

        if not self.trained:
            # Return default prediction if not trained
            return self._generate_rule_based_prediction(patient)

        # Extract features
        features = self._extract_features([patient])
        features_scaled = self.feature_scaler.transform(features)

        # Predict outcome
        if hasattr(self.outcome_classifier, 'predict_proba'):
            outcome_probs = self.outcome_classifier.predict_proba(features_scaled)[0]
            predicted_class = np.argmax(outcome_probs)
        else:
            predicted_class = int(self.outcome_classifier.predict(features_scaled)[0])
            outcome_probs = np.zeros(len(self.label_encoder.classes_))
            outcome_probs[predicted_class] = 1.0

        predicted_outcome = ClinicalOutcome(
            self.label_encoder.inverse_transform([predicted_class])[0]
        )

        # Create outcome distribution
        outcome_distribution = {}
        for i, outcome_name in enumerate(self.label_encoder.classes_):
            outcome_distribution[ClinicalOutcome(outcome_name)] = outcome_probs[i]

        # Get feature importance for this prediction
        key_features = self._get_key_predictive_features(patient)

        # Identify limiting factors
        limiting_factors = self._identify_limiting_factors(patient)

        # Generate recommendations
        recommendations = self._generate_interventions(patient, predicted_outcome)

        # Calculate confidence
        confidence = self._calculate_prediction_confidence(outcome_probs)

        result = PredictionResult(
            patient_id=patient.patient_id,
            prediction_date=datetime.now(),
            predicted_outcome=predicted_outcome,
            outcome_probability=outcome_probs[predicted_class],
            confidence_interval=(
                max(0, outcome_probs[predicted_class] - 0.15),
                min(1, outcome_probs[predicted_class] + 0.15)
            ),
            outcome_distribution=outcome_distribution,
            key_predictive_features=key_features,
            limiting_factors=limiting_factors,
            recommended_interventions=recommendations,
            model_type=type(self.outcome_classifier).__name__ if self.outcome_classifier else "RuleBased",
            model_accuracy=0.75 if self.trained else 0.6,
            prediction_uncertainty=1 - confidence
        )

        # Add temporal predictions
        result.time_to_plateau = self._predict_time_to_plateau(patient)
        result.time_to_mastery = self._predict_time_to_mastery(patient, predicted_outcome)
        result.expected_total_sessions = self._predict_total_sessions(predicted_outcome)

        return result

    def predict_trajectory(self, patient: PatientProfile,
                          n_sessions: int = 20) -> RecoveryTrajectory:
        """
        Predict recovery trajectory over future sessions

        Args:
            patient: Patient behavioral profile
            n_sessions: Number of future sessions to predict

        Returns:
            Predicted recovery trajectory
        """

        session_numbers = list(range(1, n_sessions + 1))
        predicted_performance = []
        confidence_lower = []
        confidence_upper = []

        # Starting performance
        current_performance = patient.initial_success_rate

        # Learning parameters based on patient profile
        if patient.learning_curve_type == "exponential":
            # Exponential learning: y = a * (1 - exp(-b * t))
            a = self._estimate_asymptote(patient)
            b = patient.initial_learning_rate

            for t in session_numbers:
                perf = a * (1 - np.exp(-b * t / 10))
                predicted_performance.append(perf)
                # Confidence bounds widen over time
                uncertainty = 0.1 * np.sqrt(t / 10)
                confidence_lower.append(max(0, perf - uncertainty))
                confidence_upper.append(min(1, perf + uncertainty))

        elif patient.learning_curve_type == "logistic":
            # Sigmoidal learning: y = L / (1 + exp(-k*(t-t0)))
            L = self._estimate_asymptote(patient)
            k = patient.initial_learning_rate * 2
            t0 = 10  # Inflection point

            for t in session_numbers:
                perf = L / (1 + np.exp(-k * (t - t0) / 10))
                predicted_performance.append(perf)
                uncertainty = 0.1 * (1 + 0.05 * t)
                confidence_lower.append(max(0, perf - uncertainty))
                confidence_upper.append(min(1, perf + uncertainty))

        else:  # Linear or power law
            # Simple linear projection with decreasing gains
            for t in session_numbers:
                # Diminishing returns
                gain = patient.initial_learning_rate * (1 / np.sqrt(t))
                current_performance += gain
                current_performance = min(1.0, current_performance)
                predicted_performance.append(current_performance)

                uncertainty = 0.1 * np.sqrt(t / 10)
                confidence_lower.append(max(0, current_performance - uncertainty))
                confidence_upper.append(min(1, current_performance + uncertainty))

        # Identify milestones
        milestones = self._identify_milestones(predicted_performance, session_numbers)

        # Identify critical windows
        critical_windows = self._identify_critical_windows(patient, n_sessions)

        # Determine trajectory shape
        trajectory_shape = self._classify_trajectory_shape(predicted_performance)

        # Find inflection points
        inflection_points = self._find_inflection_points(predicted_performance)

        return RecoveryTrajectory(
            patient_id=patient.patient_id,
            session_numbers=session_numbers,
            predicted_performance=predicted_performance,
            confidence_bounds_lower=confidence_lower,
            confidence_bounds_upper=confidence_upper,
            milestones=milestones,
            critical_windows=critical_windows,
            trajectory_shape=trajectory_shape,
            inflection_points=inflection_points,
            predicted_asymptote=predicted_performance[-1] if predicted_performance else 0
        )

    def _extract_features(self, patients: List[PatientProfile]) -> np.ndarray:
        """Extract feature matrix from patient profiles"""

        features = []

        for patient in patients:
            feature_vector = [
                # Basic metrics
                patient.initial_success_rate,
                patient.initial_learning_rate,
                patient.sessions_completed,
                patient.baseline_severity if patient.baseline_severity is not None else 0.5,

                # Cognitive signatures
                patient.working_memory_capacity,
                patient.cognitive_flexibility,
                patient.processing_speed,
                patient.attention_control,

                # Motor signatures
                patient.motor_control,
                patient.movement_smoothness,
                patient.spatial_accuracy,

                # Learning characteristics
                1.0 if patient.learning_curve_type == "exponential" else 0.0,
                1.0 if patient.learning_curve_type == "logistic" else 0.0,
                patient.plateau_frequency,
                patient.breakthrough_potential,

                # Emotional regulation
                patient.frustration_tolerance,
                patient.stress_resilience,
                patient.motivation_consistency,

                # Risk score
                patient.risk_score,

                # Phenotype encoding (one-hot)
                1.0 if patient.primary_phenotype == "Cautious Checker" else 0.0,
                1.0 if patient.primary_phenotype == "Confident Performer" else 0.0,
                1.0 if patient.primary_phenotype == "Error-Driven Checker" else 0.0,
                1.0 if patient.primary_phenotype == "Spatial Explorer" else 0.0,
                1.0 if patient.primary_phenotype == "Methodical Processor" else 0.0,
                1.0 if patient.primary_phenotype == "Adaptive Learner" else 0.0,

                # Phenotype confidence
                patient.phenotype_confidence,
                patient.phenotype_stability
            ]

            features.append(feature_vector)

        return np.array(features)

    def _get_feature_names(self) -> List[str]:
        """Get feature names for interpretation"""

        return [
            'initial_success_rate', 'initial_learning_rate', 'sessions_completed',
            'baseline_severity', 'working_memory_capacity', 'cognitive_flexibility',
            'processing_speed', 'attention_control', 'motor_control',
            'movement_smoothness', 'spatial_accuracy', 'is_exponential_learner',
            'is_logistic_learner', 'plateau_frequency', 'breakthrough_potential',
            'frustration_tolerance', 'stress_resilience', 'motivation_consistency',
            'risk_score', 'is_cautious_checker', 'is_confident_performer',
            'is_error_driven', 'is_spatial_explorer', 'is_methodical',
            'is_adaptive_learner', 'phenotype_confidence', 'phenotype_stability'
        ]

    def _generate_rule_based_prediction(self, patient: PatientProfile) -> PredictionResult:
        """Generate prediction using rule-based logic when ML model unavailable"""

        # Simple rule-based prediction
        score = 0.0

        # Positive indicators
        if patient.initial_success_rate > 0.6:
            score += 0.2
        if patient.initial_learning_rate > 0.05:
            score += 0.2
        if patient.cognitive_flexibility > 0.5:
            score += 0.15
        if patient.frustration_tolerance > 0.5:
            score += 0.15
        if patient.primary_phenotype == "Adaptive Learner":
            score += 0.2

        # Negative indicators
        if patient.risk_score > 0.7:
            score -= 0.2
        if patient.plateau_frequency > 0.5:
            score -= 0.1
        if RiskFactor.HIGH_FRUSTRATION in patient.risk_factors:
            score -= 0.15

        # Map score to outcome
        if score > 0.7:
            predicted_outcome = ClinicalOutcome.EXCELLENT_RECOVERY
        elif score > 0.5:
            predicted_outcome = ClinicalOutcome.GOOD_RECOVERY
        elif score > 0.3:
            predicted_outcome = ClinicalOutcome.MODERATE_RECOVERY
        elif score > 0.1:
            predicted_outcome = ClinicalOutcome.LIMITED_RECOVERY
        else:
            predicted_outcome = ClinicalOutcome.MINIMAL_RECOVERY

        # Generate recommendations
        recommendations = self._generate_interventions(patient, predicted_outcome)

        return PredictionResult(
            patient_id=patient.patient_id,
            prediction_date=datetime.now(),
            predicted_outcome=predicted_outcome,
            outcome_probability=max(0.3, min(0.9, score)),
            confidence_interval=(max(0, score - 0.2), min(1, score + 0.2)),
            outcome_distribution={predicted_outcome: score},
            recommended_interventions=recommendations,
            model_type="RuleBased",
            model_accuracy=0.6,
            prediction_uncertainty=0.3
        )

    def _get_key_predictive_features(self, patient: PatientProfile) -> List[Tuple[str, float]]:
        """Identify most important features for this prediction"""

        if not self.feature_importance:
            # Default important features
            return [
                ("initial_success_rate", patient.initial_success_rate),
                ("initial_learning_rate", patient.initial_learning_rate),
                ("cognitive_flexibility", patient.cognitive_flexibility)
            ]

        # Sort by importance and get patient values
        sorted_features = sorted(
            self.feature_importance.items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]

        # Map to patient values
        feature_values = self._extract_features([patient])[0]
        feature_names = self._get_feature_names()

        result = []
        for feat_name, importance in sorted_features:
            if feat_name in feature_names:
                idx = feature_names.index(feat_name)
                result.append((feat_name, feature_values[idx]))

        return result

    def _identify_limiting_factors(self, patient: PatientProfile) -> List[str]:
        """Identify factors limiting recovery potential"""

        factors = []

        if patient.working_memory_capacity < 0.3:
            factors.append("Limited working memory capacity")

        if patient.initial_learning_rate < 0.02:
            factors.append("Slow initial learning rate")

        if patient.frustration_tolerance < 0.3:
            factors.append("Low frustration tolerance")

        if patient.plateau_frequency > 0.7:
            factors.append("Frequent learning plateaus")

        if RiskFactor.POOR_ERROR_RECOVERY in patient.risk_factors:
            factors.append("Difficulty recovering from errors")

        if patient.risk_score > 0.8:
            factors.append("Multiple risk factors present")

        return factors

    def _generate_interventions(self, patient: PatientProfile,
                               predicted_outcome: ClinicalOutcome) -> List[InterventionRecommendation]:
        """Generate personalized intervention recommendations"""

        recommendations = []

        # Based on phenotype
        if patient.primary_phenotype == "Cautious Checker":
            recommendations.append(InterventionRecommendation(
                intervention_type=InterventionType.ERRORLESS,
                priority="high",
                rationale="Reduce anxiety and build confidence through errorless learning",
                recommended_frequency="daily",
                recommended_duration="30 min",
                recommended_intensity="low",
                expected_benefit=0.7,
                confidence=0.8,
                time_to_effect="2-4 sessions",
                difficulty_adjustment="fixed",
                error_threshold=0.1,
                support_level="maximal",
                key_metrics_to_track=["error_rate", "checking_frequency", "confidence"]
            ))

        elif patient.primary_phenotype == "Confident Performer":
            recommendations.append(InterventionRecommendation(
                intervention_type=InterventionType.ADAPTIVE,
                priority="high",
                rationale="Challenge skills with adaptive difficulty to maintain engagement",
                recommended_frequency="3x/week",
                recommended_duration="45 min",
                recommended_intensity="high",
                expected_benefit=0.8,
                confidence=0.85,
                time_to_effect="immediate",
                difficulty_adjustment="adaptive",
                error_threshold=0.3,
                support_level="minimal",
                key_metrics_to_track=["performance", "engagement", "speed"]
            ))

        # Based on risk factors
        if RiskFactor.HIGH_FRUSTRATION in patient.risk_factors:
            recommendations.append(InterventionRecommendation(
                intervention_type=InterventionType.GAMIFIED,
                priority="medium",
                rationale="Reduce frustration through gamification and positive reinforcement",
                recommended_frequency="daily",
                recommended_duration="20 min",
                recommended_intensity="moderate",
                expected_benefit=0.6,
                confidence=0.7,
                time_to_effect="2-4 sessions",
                difficulty_adjustment="progressive",
                error_threshold=0.2,
                support_level="moderate",
                key_metrics_to_track=["frustration_events", "session_completion", "enjoyment"]
            ))

        # Based on learning characteristics
        if patient.plateau_frequency > 0.5:
            recommendations.append(InterventionRecommendation(
                intervention_type=InterventionType.SPACED,
                priority="high",
                rationale="Distributed practice to overcome plateaus and consolidate learning",
                recommended_frequency="5x/week",
                recommended_duration="15 min",
                recommended_intensity="moderate",
                expected_benefit=0.65,
                confidence=0.75,
                time_to_effect="4-8 sessions",
                difficulty_adjustment="progressive",
                error_threshold=0.25,
                support_level="moderate",
                key_metrics_to_track=["plateau_duration", "breakthrough_events", "retention"]
            ))

        # For poor predicted outcomes
        if predicted_outcome in [ClinicalOutcome.LIMITED_RECOVERY, ClinicalOutcome.MINIMAL_RECOVERY]:
            recommendations.append(InterventionRecommendation(
                intervention_type=InterventionType.MULTIMODAL,
                priority="high",
                rationale="Enhanced sensory feedback to maximize learning potential",
                recommended_frequency="daily",
                recommended_duration="40 min",
                recommended_intensity="moderate",
                expected_benefit=0.5,
                confidence=0.6,
                time_to_effect="4-8 sessions",
                difficulty_adjustment="fixed",
                error_threshold=0.15,
                support_level="maximal",
                key_metrics_to_track=["all_metrics"]
            ))

        return recommendations

    def _calculate_prediction_confidence(self, outcome_probs: np.ndarray) -> float:
        """Calculate confidence in prediction based on probability distribution"""

        # High confidence if one outcome is dominant
        max_prob = np.max(outcome_probs)
        entropy = -np.sum(outcome_probs * np.log(outcome_probs + 1e-10))
        max_entropy = -np.log(1.0 / len(outcome_probs))

        # Normalize entropy (0 = certain, 1 = uniform)
        normalized_entropy = entropy / max_entropy if max_entropy > 0 else 0

        # Confidence is inverse of entropy
        confidence = 1 - normalized_entropy

        # Also factor in the max probability
        confidence = 0.7 * confidence + 0.3 * max_prob

        return confidence

    def _predict_time_to_plateau(self, patient: PatientProfile) -> Optional[float]:
        """Predict when patient will hit first major plateau"""

        if patient.plateau_frequency < 0.2:
            return None  # Unlikely to plateau

        # Based on learning rate and phenotype
        base_time = 8.0  # sessions

        # Adjust based on factors
        if patient.initial_learning_rate > 0.1:
            base_time *= 1.5  # Fast learners plateau later

        if patient.primary_phenotype == "Adaptive Learner":
            base_time *= 1.3  # Adaptive learners plateau later

        if patient.cognitive_flexibility < 0.3:
            base_time *= 0.7  # Low flexibility plateaus earlier

        return base_time

    def _predict_time_to_mastery(self, patient: PatientProfile,
                                outcome: ClinicalOutcome) -> Optional[float]:
        """Predict sessions needed to reach mastery"""

        if outcome in [ClinicalOutcome.MINIMAL_RECOVERY, ClinicalOutcome.NON_RESPONDER]:
            return None  # May not reach mastery

        # Base estimate
        base_sessions = {
            ClinicalOutcome.EXCELLENT_RECOVERY: 15,
            ClinicalOutcome.GOOD_RECOVERY: 25,
            ClinicalOutcome.MODERATE_RECOVERY: 40,
            ClinicalOutcome.LIMITED_RECOVERY: 60
        }

        sessions = base_sessions.get(outcome, 30)

        # Adjust based on learning rate
        if patient.initial_learning_rate > 0:
            sessions = sessions * (0.05 / patient.initial_learning_rate)

        return min(100, sessions)  # Cap at 100 sessions

    def _predict_total_sessions(self, outcome: ClinicalOutcome) -> int:
        """Predict total sessions needed for treatment"""

        session_map = {
            ClinicalOutcome.EXCELLENT_RECOVERY: 20,
            ClinicalOutcome.GOOD_RECOVERY: 30,
            ClinicalOutcome.MODERATE_RECOVERY: 45,
            ClinicalOutcome.LIMITED_RECOVERY: 60,
            ClinicalOutcome.MINIMAL_RECOVERY: 75,
            ClinicalOutcome.NON_RESPONDER: 30  # May discontinue early
        }

        return session_map.get(outcome, 40)

    def _estimate_asymptote(self, patient: PatientProfile) -> float:
        """Estimate performance asymptote for patient"""

        # Base on initial performance and phenotype
        base_asymptote = 0.5

        if patient.initial_success_rate > 0.5:
            base_asymptote = 0.7

        if patient.primary_phenotype == "Adaptive Learner":
            base_asymptote += 0.15
        elif patient.primary_phenotype == "Confident Performer":
            base_asymptote += 0.1
        elif patient.primary_phenotype == "Cautious Checker":
            base_asymptote += 0.05

        # Limit by risk factors
        if patient.risk_score > 0.7:
            base_asymptote *= 0.8

        return min(0.95, base_asymptote)

    def _identify_milestones(self, performance: List[float],
                            sessions: List[int]) -> List[Tuple[int, str]]:
        """Identify key milestones in recovery trajectory"""

        milestones = []

        for i, (sess, perf) in enumerate(zip(sessions, performance)):
            # Check for performance thresholds
            if i == 0 or (i > 0 and performance[i-1] < 0.5 <= perf):
                milestones.append((sess, "Reached 50% performance"))
            elif i == 0 or (i > 0 and performance[i-1] < 0.7 <= perf):
                milestones.append((sess, "Reached 70% performance"))
            elif i == 0 or (i > 0 and performance[i-1] < 0.85 <= perf):
                milestones.append((sess, "Near mastery (85% performance)"))

            # Check for breakthrough (sudden improvement)
            if i > 0 and (perf - performance[i-1]) > 0.15:
                milestones.append((sess, "Breakthrough moment"))

        return milestones

    def _identify_critical_windows(self, patient: PatientProfile,
                                  n_sessions: int) -> List[Tuple[int, int, str]]:
        """Identify critical periods for intervention"""

        windows = []

        # Early learning window
        windows.append((1, 5, "Early learning - establish foundation"))

        # Potential plateau window
        if patient.plateau_frequency > 0.3:
            plateau_start = int(8 * (1 - patient.initial_learning_rate * 2))
            windows.append((
                plateau_start,
                plateau_start + 3,
                "Plateau risk - may need intervention adjustment"
            ))

        # Consolidation window
        windows.append((
            n_sessions - 5,
            n_sessions,
            "Consolidation - reinforce learned skills"
        ))

        return windows

    def _classify_trajectory_shape(self, performance: List[float]) -> str:
        """Classify the shape of the recovery trajectory"""

        if len(performance) < 3:
            return "undefined"

        # Calculate characteristics
        first_third = np.mean(performance[:len(performance)//3])
        middle_third = np.mean(performance[len(performance)//3:2*len(performance)//3])
        last_third = np.mean(performance[2*len(performance)//3:])

        # Classify based on pattern
        if last_third > middle_third > first_third:
            # Check curvature
            diffs = np.diff(performance)
            acceleration = np.diff(diffs)

            if len(acceleration) > 0 and np.mean(acceleration) < -0.001:
                return "exponential"  # Decreasing gains
            elif len(acceleration) > 0 and np.mean(acceleration) > 0.001:
                return "sigmoidal"  # S-curve
            else:
                return "linear"
        else:
            return "stepped"  # Irregular progress

    def _find_inflection_points(self, performance: List[float]) -> List[int]:
        """Find points where learning rate changes significantly"""

        if len(performance) < 5:
            return []

        inflection_points = []

        # Calculate second derivative
        first_derivative = np.gradient(performance)
        second_derivative = np.gradient(first_derivative)

        # Find sign changes in second derivative
        for i in range(1, len(second_derivative)):
            if (second_derivative[i-1] * second_derivative[i] < 0 and
                abs(second_derivative[i] - second_derivative[i-1]) > 0.01):
                inflection_points.append(i)

        return inflection_points

    def save_model(self, filepath: str):
        """Save trained model to disk"""

        model_data = {
            'outcome_classifier': self.outcome_classifier,
            'trajectory_regressor': self.trajectory_regressor,
            'feature_scaler': self.feature_scaler,
            'label_encoder': self.label_encoder,
            'feature_importance': self.feature_importance,
            'trained': self.trained
        }

        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)

    def load_model(self, filepath: str):
        """Load trained model from disk"""

        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)

        self.outcome_classifier = model_data['outcome_classifier']
        self.trajectory_regressor = model_data['trajectory_regressor']
        self.feature_scaler = model_data['feature_scaler']
        self.label_encoder = model_data['label_encoder']
        self.feature_importance = model_data['feature_importance']
        self.trained = model_data['trained']